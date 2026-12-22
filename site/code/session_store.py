"""把会话保存到 SQLite：每条消息一行，只追加，不修改。"""
import json
import sqlite3
import time


class Conflict(Exception):
    """有别的请求同时写了这个会话。"""


class SessionStore:
    def __init__(self, path: str = "sessions.db"):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("""CREATE TABLE IF NOT EXISTS message (
            session_id TEXT NOT NULL,
            seq        INTEGER NOT NULL,
            body       TEXT NOT NULL,
            created_at REAL NOT NULL,
            PRIMARY KEY (session_id, seq))""")

    def load(self, session_id: str) -> list[dict]:
        rows = self.db.execute("SELECT body FROM message WHERE session_id = ? ORDER BY seq", (session_id,))
        return [json.loads(body) for (body,) in rows]

    def append(self, session_id: str, position: int, message: dict) -> None:
        """写入第 position 条。位置已经被占，说明有人抢先写了，相当于乐观锁。"""
        try:
            with self.db:  # 自动提交，出错时自动回滚
                self.db.execute("INSERT INTO message VALUES (?, ?, ?, ?)",
                                (session_id, position, json.dumps(message, ensure_ascii=False), time.time()))
        except sqlite3.IntegrityError as e:
            raise Conflict(f"会话 {session_id} 正在被另一个请求使用") from e

    def writer(self, session_id: str, start: int):
        """返回一个函数，可以直接当作 Agent 的 on_message。"""
        position = start

        def write(message: dict) -> None:
            nonlocal position
            self.append(session_id, position, message)
            position += 1
        return write


def missing_results(messages: list[dict]) -> list[dict]:
    """程序在执行工具时崩溃，会留下没有结果的调用。返回需要补上的消息。"""
    waiting: dict[str, str] = {}
    for m in messages:
        for c in m.get("tool_calls") or []:
            waiting[c["id"]] = c["function"]["name"]
        if m["role"] == "tool":
            waiting.pop(m["tool_call_id"], None)
    return [{"role": "tool", "tool_call_id": i,
             "content": f"程序在执行 {name} 时中断，结果未知。如果它会修改数据，请先查询当前状态，不要直接重试。"}
            for i, name in waiting.items()]
