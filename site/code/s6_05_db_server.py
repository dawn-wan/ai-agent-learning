"""6-5 课项目参考实现：把数据库开放给 Agent 的 MCP 服务。

先生成数据库：python site/code/s6_05_make_db.py
再接入客户端：python site/code/s6_05_db_server.py
环境变量：SHOP_DB 数据库文件，SHOP_USER 使用者（写进审计日志）
"""
import os
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from sql_guard import SqlRejected
from sql_tools import Database, to_table

READ_ONLY = ToolAnnotations(readOnlyHint=True)
db = Database(os.getenv("SHOP_DB", "shop.db"))
user = os.getenv("SHOP_USER", "unknown")  # 由启动服务的人设置，模型无法修改
mcp = MCPServer("shop-db", instructions="查询商城的销售数据（只读）。写 SQL 之前，先看 describe_database。")


@mcp.tool(annotations=READ_ONLY)
def describe_database() -> str:
    """查看有哪些表和列，以及销售额、退款率等指标的统计口径。"""
    metrics = (Path(__file__).parent / "data/shopdb/metrics.md").read_text(encoding="utf-8")
    return f"{db.schema()}\n\n{metrics}"


@mcp.tool(annotations=READ_ONLY)
def run_query(sql: Annotated[str, Field(max_length=4000, description="一条 SQLite 的 SELECT 语句")]) -> str:
    """执行一条只读查询，最多返回 100 行。计算和汇总请写在 SQL 里，不要取回明细再心算。"""
    try:
        return to_table(db.query(sql, user))
    except SqlRejected as e:
        raise ToolError(str(e)) from e


if __name__ == "__main__":
    mcp.run()
