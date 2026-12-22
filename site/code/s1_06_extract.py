"""1-6 课：从一段随意的文字里提取结构化数据。"""
from typing import Literal

from pydantic import BaseModel, Field

from jsonout import ask_json


class Ticket(BaseModel):
    category: Literal["支付", "订单", "物流", "技术故障", "其他"]
    order_id: str | None = Field(description="订单号，原文没有就填 null，不要编造")
    urgent: bool = Field(description="用户是否明确表示着急")
    summary: str = Field(max_length=40, description="一句话概括，不超过 40 个字")


TEXTS = [
    "急！！订单 A1024 扣了两次钱，今天必须给我退回来",
    "你好，想问下你们支持开专票吗",
]
for text in TEXTS:
    ticket = ask_json("从用户留言中提取工单信息。", text, Ticket)
    # ticket 是真正的对象：有类型、能补全，拿到的值一定合法
    print(ticket.category, ticket.order_id, ticket.urgent, ticket.summary, sep=" | ")
