"""2-3 课：完整的 Agent 循环，不到 40 行。"""
from datetime import date

from llm import EXTRA, MODEL, client
from toolkit import ToolError, execute, tool

ORDERS = {
    "A1024": {"status": "待出库", "paid": True, "sku": "KB-87", "qty": 2},
    "A1025": {"status": "已发货", "paid": True, "sku": "MS-02", "qty": 1, "tracking": "SF001"},
}
STOCK = {"KB-87": {"available": 0, "next_arrival": "本周四"}, "MS-02": {"available": 35}}


@tool
def query_order(order_id: str) -> dict:
    """查询一个订单的状态、付款情况和商品。订单号形如 A1024。"""
    if order_id not in ORDERS:
        raise ToolError(f"订单 {order_id} 不存在，请和用户核对订单号")
    return ORDERS[order_id]


@tool
def query_stock(sku: str) -> dict:
    """查询商品的可用库存和预计到货时间。"""
    if sku not in STOCK:
        raise ToolError(f"商品 {sku} 不存在")
    return STOCK[sku]


SYSTEM = f"""你是电商客服助手，今天是 {date.today()}。
通过工具查到事实后再回答，不要猜测。回答时直接说结论和原因，不要提到工具的名字。"""


def run_agent(question: str, tools: list, max_steps: int = 8) -> str:
    by_name = {t.name: t for t in tools}
    schemas = [t.schema() for t in tools]
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]

    for step in range(1, max_steps + 1):
        response = client.chat.completions.create(model=MODEL, messages=messages, tools=schemas, **EXTRA)
        message = response.choices[0].message
        messages.append(message.model_dump(exclude_none=True))

        if not message.tool_calls:  # 不再需要工具，说明有结论了
            return message.content or ""

        # 一次可能要求调用好几个工具，每一个都必须有对应的结果
        for call in message.tool_calls:
            result = execute(by_name, call.function.name, call.function.arguments)
            print(f"  [{step}] {call.function.name}({call.function.arguments})\n      → {result[:120]}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return f"（超过 {max_steps} 步还没有完成）"


if __name__ == "__main__":
    for q in ["订单 A1024 为什么还没发货？", "A1024 和 A1025 分别到哪一步了？", "订单 B99 怎么样了？"]:
        print(f"\n用户：{q}")
        print("助手：", run_agent(q, [query_order, query_stock]))
