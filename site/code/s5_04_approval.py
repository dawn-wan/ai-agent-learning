"""5-4 课：流程停下来等人审批，程序重启后继续。不需要 API Key。

python site/code/s5_04_approval.py start A2     发起退款，流程会停在审批处，程序退出
python site/code/s5_04_approval.py list A2      查看状态和历史
python site/code/s5_04_approval.py yes A2       同意（或 no），从停下的地方继续
"""
import operator
import sqlite3
import sys
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

PAID = {"A1": 30.0, "A2": 300.0}


class State(TypedDict):
    order_id: str
    amount: float
    approved: bool
    log: Annotated[list[str], operator.add]


def load(state: State) -> dict:
    print("  [执行] 查询订单")
    return {"amount": PAID[state["order_id"]], "log": ["已查询订单"]}


def approve(state: State) -> dict:
    # 恢复时，这个节点会从头重新执行一遍，所以 interrupt 之前不能有副作用
    answer = interrupt({"问题": "是否同意退款？", "订单": state["order_id"], "金额": state["amount"]})
    return {"approved": answer["ok"], "log": [f"{answer['by']} {'同意' if answer['ok'] else '拒绝'}"]}


def refund(state: State) -> dict:
    print(f"  [执行] 退款 {state['amount']} 元")  # 真实项目里，这里要用流程编号做幂等
    return {"log": ["已退款"]}


def build(saver):
    g = StateGraph(State)
    g.add_node("load", load)
    g.add_node("approve", approve)
    g.add_node("refund", refund)
    g.add_edge(START, "load")
    g.add_edge("load", "approve")
    g.add_conditional_edges("approve", lambda s: "refund" if s["approved"] else END, ["refund", END])
    g.add_edge("refund", END)
    return g.compile(checkpointer=saver)


def main(action: str, order_id: str, path: str = "approval.db") -> None:
    conn = sqlite3.connect(path, check_same_thread=False)
    try:
        graph = build(SqliteSaver(conn))
        config = {"configurable": {"thread_id": f"refund-{order_id}"}}  # 相当于流程实例编号
        state = graph.get_state(config)
        if action == "start":
            if state.values:
                raise SystemExit("这个订单已经发起过了")
            result = graph.invoke({"order_id": order_id, "log": []}, config)
            print("流程暂停，等待审批：", result["__interrupt__"][0].value)
        elif action in ("yes", "no"):
            if not state.next:
                raise SystemExit("没有等待审批的流程")  # 防止重复审批
            result = graph.invoke(Command(resume={"ok": action == "yes", "by": "张经理"}), config)
            print("流程结束：", result["log"])
        else:
            print("下一步：", state.next or "已结束", "\n历史（从新到旧）：")
            for s in graph.get_state_history(config):
                print(f"  第 {s.metadata['step']} 步，之后要执行 {s.next}，日志 {s.values.get('log')}")
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("start", "yes", "no", "list") or sys.argv[2] not in PAID:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
