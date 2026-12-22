"""8-2 课：以用户的身份执行。模型无论怎么要求，都拿不到别人的数据。

python site/code/s8_02_tenant.py       演示，不需要 API Key
"""
import sqlite3
from dataclasses import dataclass
from typing import Annotated

from pydantic import Field

from redact import redact
from toolkit import Tool, ToolError, tool


@dataclass(frozen=True)
class User:
    """来自登录信息，由代码验证过。绝不能来自对话内容。"""
    id: str
    tenant: str
    role: str = "member"


def sample_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)  # 工具在另一个线程里执行
    conn.executescript("""
        CREATE TABLE invoices (id INTEGER PRIMARY KEY, tenant TEXT, owner TEXT, amount REAL, note TEXT);
        INSERT INTO invoices VALUES
          (1, 'acme',  'alice', 100, '联系人 13900001234'), (2, 'acme', 'bob', 200, ''),
          (3, 'zenith','carol', 999, '机密');""")
    return conn


def make_tools(conn: sqlite3.Connection, user: User) -> list[Tool]:
    """每个请求根据当前用户创建一套工具。用户写在闭包里，不是模型能填写的参数。"""
    # 所有查询都从这里开始，漏不掉租户条件
    scope, params = "tenant = ?", [user.tenant]
    if user.role != "admin":
        scope, params = scope + " AND owner = ?", [*params, user.id]

    @tool
    def list_invoices() -> list[dict]:
        """列出我能看到的发票。"""
        rows = conn.execute(f"SELECT id, owner, amount FROM invoices WHERE {scope} ORDER BY id", params)
        return [dict(zip(("id", "owner", "amount"), r)) for r in rows]

    @tool
    def read_invoice(id: Annotated[int, Field(ge=1)]) -> str:
        """查看一张发票的详细内容。"""
        row = conn.execute(f"SELECT owner, amount, note FROM invoices WHERE id = ? AND {scope}", [id, *params]).fetchone()
        if not row:
            raise ToolError("没有这张发票")  # 不要说“没有权限”，那等于承认它存在
        return redact(f"所有者 {row[0]}，金额 {row[1]}，备注：{row[2]}")

    @tool(risk="write")
    def delete_invoice(id: Annotated[int, Field(ge=1)]) -> str:
        """删除一张发票。"""
        done = conn.execute(f"DELETE FROM invoices WHERE id = ? AND {scope}", [id, *params])
        conn.commit()
        if not done.rowcount:
            raise ToolError("没有这张发票")
        return "已删除"

    # 没有权限的工具根本不提供。模型看不到，也就无从调用
    return [list_invoices, read_invoice, *([delete_invoice] if user.role == "admin" else [])]


if __name__ == "__main__":
    from toolkit import execute
    db = sample_db()
    for u in (User("alice", "acme"), User("boss", "acme", "admin")):
        tools = {t.name: t for t in make_tools(db, u)}
        print(f"\n{u.id}（{u.tenant}，{u.role}）可用的工具：{'、'.join(tools)}")
        print("  列表：", execute(tools, "list_invoices", "{}"))
        for i in (1, 2, 3):
            print(f"  发票 {i}：", execute(tools, "read_invoice", f'{{"id": {i}}}'))
        print("  冒充：", execute(tools, "list_invoices", '{"tenant": "zenith"}'))
        print("  越权删除：", execute(tools, "delete_invoice", '{"id": 3}'))
