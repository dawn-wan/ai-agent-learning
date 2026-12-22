"""5-5 课：用 LangChain 的 create_agent 重做 2-3 课的客服，对照自己写的框架。"""
import json
import os

from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver

import llm  # 读取 .env
from s2_03_agent import ORDERS, STOCK


@tool
def query_order(order_id: str) -> str:
    """查询一个订单的状态、付款情况和商品。订单号形如 A1024。"""
    return json.dumps(ORDERS.get(order_id) or {"error": "订单不存在，请和用户核对订单号"}, ensure_ascii=False)


@tool
def query_stock(sku: str) -> str:
    """查询商品的可用库存和预计到货时间。"""
    return json.dumps(STOCK.get(sku) or {"error": "商品不存在"}, ensure_ascii=False)


model = ChatOpenAI(model=llm.MODEL, base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"], **llm.EXTRA)
agent = create_agent(
    model, [query_order, query_stock],
    system_prompt="你是电商客服助手，查到事实后再回答。",
    checkpointer=InMemorySaver(),  # 自动保存会话，相当于 3-4 课的 SessionStore
)

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "s1"}, "recursion_limit": 20}  # 相当于最大步数
    for question in ["A1024 为什么还没发货？", "那什么时候能到货？"]:
        print(f"\n用户：{question}")
        for step in agent.stream({"messages": [("user", question)]}, config, stream_mode="updates"):
            for node, update in step.items():
                for m in update.get("messages", []):
                    print(f"  [{node}] {m.content or [c['name'] + str(c['args']) for c in m.tool_calls]}")
