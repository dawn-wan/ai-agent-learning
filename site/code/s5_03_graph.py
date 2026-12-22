"""5-3 课：用 LangGraph 画一张退款流程图。不需要 API Key。"""
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

ORDERS = {"A1": {"paid": 30.0, "days": 2}, "A2": {"paid": 300.0, "days": 3}, "A3": {"paid": 50.0, "days": 40}}


class State(TypedDict):
    """所有节点共享的数据。没有特别说明的字段，新值覆盖旧值。"""
    order_id: str
    amount: float
    decision: str
    log: Annotated[list[str], operator.add]  # 指定了合并方式：追加，而不是覆盖


# 节点就是普通函数：收到完整的状态，只返回要修改的部分
def load(state: State) -> dict:
    order = ORDERS.get(state["order_id"])
    return {"amount": order["paid"] if order else 0, "log": [f"查到订单：{order}"]}


def auto_refund(state: State) -> dict:
    return {"decision": "已自动退款", "log": [f"退款 {state['amount']} 元"]}


def to_human(state: State) -> dict:
    return {"decision": "转人工审核", "log": ["金额较大，需要人工审核"]}


def reject(state: State) -> dict:
    return {"decision": "不符合退款条件", "log": ["订单不存在或超过 30 天"]}


def choose(state: State) -> str:
    """条件边：返回下一个节点的名字。"""
    order = ORDERS.get(state["order_id"])
    if not order or order["days"] > 30:
        return "reject"
    return "auto_refund" if state["amount"] <= 50 else "to_human"


def build():
    g = StateGraph(State)
    for node in (load, auto_refund, to_human, reject):
        g.add_node(node.__name__, node)
    g.add_edge(START, "load")
    g.add_conditional_edges("load", choose, ["auto_refund", "to_human", "reject"])
    for node in ("auto_refund", "to_human", "reject"):
        g.add_edge(node, END)
    return g.compile()


if __name__ == "__main__":
    graph = build()
    print("流程图（粘贴到 https://mermaid.live 查看）：")
    print(graph.get_graph().draw_mermaid())
    for order_id in ["A1", "A2", "A3", "B9"]:
        result = graph.invoke({"order_id": order_id, "log": []})
        print(f"{order_id}：{result['decision']}  {result['log']}")
    print("\n逐步查看每个节点改了什么：")
    for step in graph.stream({"order_id": "A2", "log": []}, stream_mode="updates"):
        print("  ", step)
