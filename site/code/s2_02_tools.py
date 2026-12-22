"""2-2 课：用 @tool 定义工具，看看模型会收到什么。不需要 API Key。"""
import json
from typing import Annotated, Literal

from pydantic import Field

from toolkit import ToolError, execute, tool

ORDERS = [
    {"id": f"A{1000 + i}", "customer": "小林" if i % 2 else "小陈",
     "status": ["待付款", "待出库", "已发货"][i % 3], "amount": 100 + i} for i in range(30)
]


@tool
def search_orders(
    customer: Annotated[str, Field(description="客户姓名，需要完整匹配")],
    status: Annotated[Literal["待付款", "待出库", "已发货"] | None, Field(description="不填表示所有状态")] = None,
    limit: Annotated[int, Field(ge=1, le=20, description="最多返回几条")] = 5,
) -> dict:
    """按客户查找订单，结果按订单号从新到旧排列。

    只返回摘要。不知道客户姓名时，先向用户询问，不要猜。
    """
    found = [o for o in reversed(ORDERS) if o["customer"] == customer and status in (None, o["status"])]
    if not found:
        raise ToolError(f"没有找到 {customer} 的订单，请和用户核对姓名全称")
    # 告诉模型总数，它才知道结果是不是全的
    return {"total": len(found), "orders": found[:limit]}


if __name__ == "__main__":
    print("模型看到的说明书：")
    print(json.dumps(search_orders.schema(), ensure_ascii=False, indent=2))

    tools = {search_orders.name: search_orders}
    print("\n正常调用：")
    print(execute(tools, "search_orders", '{"customer": "小林", "status": "待出库", "limit": 2}'))
    print("\n模型传错参数时，它会看到：")
    print(execute(tools, "search_orders", '{"customer": "小林", "status": "已取消"}'))
    print(execute(tools, "search_orders", '{"limit": 100}'))
    print(execute(tools, "search_orders", '{"customer": "小王"}'))
