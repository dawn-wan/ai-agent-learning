"""2-6 课：会改变外部世界的操作，先问人。"""
import json
import time
from pathlib import Path

from llm import EXTRA, MODEL, client
from toolkit import ToolError, execute, tool

ORDERS = {"A1024": {"status": "待出库", "paid": 239.0, "refunded": 0.0}}
AUTO_LIMIT = 50  # 不超过这个金额的退款可以自动通过


@tool
def query_order(order_id: str) -> dict:
    """查询订单的状态、实付金额和已退金额。"""
    if order_id not in ORDERS:
        raise ToolError("订单不存在")
    return ORDERS[order_id]


@tool(risk="write")
def refund(order_id: str, amount: float, reason: str) -> str:
    """给订单退款。金额不能超过可退金额，执行后无法撤销。"""
    order = ORDERS.get(order_id)
    if not order:
        raise ToolError("订单不存在")
    # 规则在代码里再检查一遍，不能指望模型遵守
    if not 0 < amount <= order["paid"] - order["refunded"]:
        raise ToolError(f"可退金额为 {order['paid'] - order['refunded']}")
    order["refunded"] += amount
    return f"已退款 {amount} 元"


def audit(event: str, **detail) -> None:
    line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **detail}
    with Path("audit.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def approve(name: str, raw_args: str) -> tuple[bool, str]:
    """返回（是否同意，理由）。"""
    try:
        amount = float(json.loads(raw_args).get("amount", "inf"))
    except (ValueError, TypeError, AttributeError):
        amount = float("inf")  # 看不懂的参数一律当作高风险
    if name == "refund" and 0 < amount <= AUTO_LIMIT:
        return True, "小额自动通过"
    print(f"\n  需要确认：{name}\n  参数：{raw_args}")
    answer = input("  输入 y 同意，或者直接写拒绝的理由：").strip()
    return (True, "人工同意") if answer.lower() == "y" else (False, answer or "未说明理由")


def run(question: str, tools: list, max_steps: int = 8) -> str:
    by_name = {t.name: t for t in tools}
    schemas = [t.schema() for t in tools]
    messages = [
        {"role": "system", "content": "你是售后助手。先查清楚再操作。操作被拒绝时，不要换个方式绕过，向用户说明情况。"},
        {"role": "user", "content": question},
    ]
    for _ in range(max_steps):
        message = client.chat.completions.create(
            model=MODEL, messages=messages, tools=schemas, **EXTRA).choices[0].message
        messages.append(message.model_dump(exclude_none=True))
        if not message.tool_calls:
            return message.content or ""
        for call in message.tool_calls:
            name, raw = call.function.name, call.function.arguments
            t = by_name.get(name)
            if t and t.risk != "read":
                ok, why = approve(name, raw)
                audit("审批", tool=name, args=raw, ok=ok, why=why)
                if ok:
                    result = execute(by_name, name, raw)
                    audit("执行", tool=name, args=raw, result=result)
                else:
                    result = f"操作被人工拒绝，没有执行。理由：{why}"
            else:
                result = execute(by_name, name, raw)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "（步数用完）"


if __name__ == "__main__":
    print("助手：", run("订单 A1024 的客户说有瑕疵，请给他退 100 元", [query_order, refund]))
    print("最终订单：", ORDERS["A1024"])
