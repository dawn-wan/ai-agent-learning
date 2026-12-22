"""让模型安全地查询数据库：结构说明、只读查询、行数和时间限制、审计。"""
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from sql_guard import SqlRejected, check_sql

NOTES = {  # 数据库里看不出来的含义，要靠人写清楚
    "customers": "客户。is_test=1 是测试账号",
    "products": "商品。price 是现价，stock 是当前库存",
    "orders": "订单。status：paid 已付款，refunded 已全额退款，cancelled 已取消，pending 未付款。paid_at 是付款日期",
    "order_items": "订单明细。price 是成交单价",
    "refunds": "退款记录。一笔订单可能只退了一部分",
}
HIDDEN = {("customers", "phone")}  # 不允许读取的列


class Database:
    def __init__(self, path: str, audit: str = "sql_audit.jsonl", max_rows: int = 100, seconds: float = 3):
        self.uri = f"{Path(path).resolve().as_uri()}?mode=ro"  # 以只读方式打开，数据库自己就会拒绝写入
        self.audit, self.max_rows, self.seconds = audit, max_rows, seconds

    def prepare(self, conn: sqlite3.Connection) -> None:
        """子类可以在这里做准备，例如 10-2 课用视图限制能看到哪些行。"""

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.uri, uri=True)
        self.prepare(conn)
        deadline = time.monotonic() + self.seconds
        conn.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)  # 超时就中断查询

        def authorize(action, a, b, *_):
            if action == sqlite3.SQLITE_READ and (a.lower(), b.lower()) in HIDDEN:
                return sqlite3.SQLITE_DENY  # 不管 SQL 怎么写，都读不到这一列
            ok = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, 33)  # 33 是递归查询
            return sqlite3.SQLITE_OK if action in ok else sqlite3.SQLITE_DENY
        conn.set_authorizer(authorize)
        return conn

    def schema(self) -> str:
        conn = sqlite3.connect(self.uri, uri=True)
        try:
            lines = []
            for table, note in NOTES.items():
                columns = [f"{c[1]} {c[2]}" for c in conn.execute(f"PRAGMA table_info({table})") if (table, c[1]) not in HIDDEN]
                lines.append(f"{table}（{note}）\n  {', '.join(columns)}")
            return "\n".join(lines)
        finally:
            conn.close()

    def query(self, sql: str, user: str = "unknown") -> dict:
        """执行查询。无论成功还是被拒绝，都会写入审计日志。"""
        start, record = time.monotonic(), {"user": user, "sql": sql}
        try:
            safe = check_sql(sql, set(NOTES), self.max_rows)
            conn = self._connect()
            try:
                cursor = conn.execute(safe)
                rows = cursor.fetchall()
                columns = [d[0] for d in cursor.description]
            finally:
                conn.close()
            record |= {"ok": True, "rows": min(len(rows), self.max_rows)}
            return {"columns": columns, "rows": [list(r) for r in rows[:self.max_rows]], "truncated": len(rows) > self.max_rows}
        except (SqlRejected, sqlite3.Error) as e:
            message = {"interrupted": f"查询超过 {self.seconds:g} 秒，请缩小时间范围或减少关联"}.get(str(e), str(e))
            record |= {"ok": False, "error": message}
            raise SqlRejected(message) from e
        finally:
            record |= {"ms": round((time.monotonic() - start) * 1000), "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            with open(self.audit, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")


def to_table(result: dict) -> str:
    """用竖线分隔的表格，比 JSON 省一半左右的 token。"""
    lines = [" | ".join(result["columns"])] + [" | ".join("" if v is None else str(v) for v in r) for r in result["rows"]]
    if result["truncated"]:
        lines.append(f"（只显示前 {len(result['rows'])} 行，还有更多。需要总数或排名时，请在 SQL 里汇总）")
    return "\n".join(lines) if result["rows"] else "（没有符合条件的数据）"
