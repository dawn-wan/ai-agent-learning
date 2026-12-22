"""5-1 课：同一个任务，用工作流和 Agent 各做一遍。"""
import time
from typing import Literal

from pydantic import BaseModel

from jsonout import ask_json
from mini_agent import Agent, print_event
from s2_03_agent import ORDERS, STOCK, query_order, query_stock

QUESTIONS = ["A1024 怎么还不发货", "A1025 到哪了", "你们周末上班吗"]


class Intent(BaseModel):
    kind: Literal["查订单", "其他"]
    order_id: str | None


def workflow(text: str, on_usage) -> str:
    """步骤由代码决定，模型只负责理解意图这一步。"""
    intent = ask_json("判断用户的意图，提取订单号，没有就填 null。", text, Intent, on_usage=on_usage)
    order = ORDERS.get(intent.order_id or "")
    if intent.kind == "其他":
        return "转人工客服"
    if not order:
        return "没有找到这个订单，请核对订单号"
    if order["status"] == "已发货":
        return f"已发货，运单号 {order['tracking']}"
    stock = STOCK[order["sku"]]
    return "正在出库" if stock["available"] >= order["qty"] else f"缺货，预计 {stock['next_arrival']} 到货"


if __name__ == "__main__":
    for q in QUESTIONS:
        print(f"\n用户：{q}")
        used, start = [], time.monotonic()
        text = workflow(q, used.append)
        print(f"  工作流（{len(used)} 次调用，{sum(u.total_tokens for u in used)} token，{time.monotonic() - start:.1f} 秒）：{text}")

        start = time.monotonic()
        r = Agent("你是电商客服，查到事实后再回答，不超过 50 字。", [query_order, query_stock], on_event=lambda k, t: None).run(q)
        print(f"  Agent（{r.steps} 次调用，{r.input_tokens + r.output_tokens} token，{time.monotonic() - start:.1f} 秒）：{r.text}")
