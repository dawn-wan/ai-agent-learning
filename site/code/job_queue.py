"""用 SQLite 实现的任务队列：不丢任务、不重复提交、崩溃后能恢复。"""
import json
import sqlite3
import time
import uuid


class JobQueue:
    def __init__(self, path: str = "jobs.db", lease: float = 60, max_attempts: int = 3):
        self.lease, self.max_attempts = lease, max_attempts
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, key TEXT UNIQUE, payload TEXT, status TEXT DEFAULT 'waiting', progress TEXT DEFAULT '',
            result TEXT, attempts INTEGER DEFAULT 0, run_after REAL DEFAULT 0, lease_until REAL DEFAULT 0, worker TEXT)""")

    def submit(self, payload: dict, key: str) -> str:
        """key 是幂等键：同一个 key 无论提交多少次，都只有一个任务。"""
        self.db.execute("INSERT INTO jobs (id, key, payload) VALUES (?, ?, ?) ON CONFLICT(key) DO NOTHING",
                        (uuid.uuid4().hex, key, json.dumps(payload, ensure_ascii=False)))
        return self.db.execute("SELECT id FROM jobs WHERE key = ?", (key,)).fetchone()[0]

    def claim(self, worker: str) -> dict | None:
        """领取一个任务。领到之后有一段租约，到期还没完成，就视为执行者已经崩溃，别人可以接手。"""
        now = time.time()
        row = self.db.execute("""
            UPDATE jobs SET status = 'running', worker = ?, lease_until = ?, attempts = attempts + 1
            WHERE id = (SELECT id FROM jobs WHERE attempts < ? AND
                          ((status = 'waiting' AND run_after <= ?) OR (status = 'running' AND lease_until < ?))
                        ORDER BY run_after, rowid LIMIT 1)
            RETURNING id, payload, attempts""", (worker, now + self.lease, self.max_attempts, now, now)).fetchone()
        return {"id": row[0], "payload": json.loads(row[1]), "attempts": row[2]} if row else None

    def heartbeat(self, id: str, worker: str, progress: str) -> bool:
        """续租，同时更新进度。返回 False 说明任务已经被别人接手，或者被取消，应该马上停止。"""
        return self.db.execute(
            "UPDATE jobs SET lease_until = ?, progress = ? WHERE id = ? AND worker = ? AND status = 'running'",
            (time.time() + self.lease, progress, id, worker)).rowcount == 1

    def finish(self, id: str, worker: str, result: str) -> bool:
        return self.db.execute(
            "UPDATE jobs SET status = 'done', result = ? WHERE id = ? AND worker = ? AND status = 'running'",
            (result, id, worker)).rowcount == 1

    def fail(self, id: str, worker: str, error: str, retry: bool = True) -> None:
        """失败后等一会儿再试，间隔依次翻倍。次数用完，或者重试也没用，就标记为失败。"""
        self.db.execute("""
            UPDATE jobs SET result = ?, run_after = ? + 2 * (1 << attempts),
                            status = CASE WHEN ? AND attempts < ? THEN 'waiting' ELSE 'failed' END
            WHERE id = ? AND worker = ? AND status = 'running'""",
                        (error, time.time(), retry, self.max_attempts, id, worker))

    def cancel(self, id: str) -> bool:
        return self.db.execute("UPDATE jobs SET status = 'cancelled' WHERE id = ? AND status IN ('waiting', 'running')",
                               (id,)).rowcount == 1

    def sweep(self) -> int:
        """次数已经用完、租约也过期的任务，不会再有人领取，要明确标记为失败。"""
        return self.db.execute("""UPDATE jobs SET status = 'failed', result = '多次执行都没有完成'
            WHERE status = 'running' AND lease_until < ? AND attempts >= ?""", (time.time(), self.max_attempts)).rowcount

    def get(self, id: str) -> dict | None:
        row = self.db.execute("SELECT id, status, progress, result, attempts FROM jobs WHERE id = ?", (id,)).fetchone()
        return dict(zip(("id", "status", "progress", "result", "attempts"), row)) if row else None


class RateLimiter:
    """令牌桶：每秒补充 rate 个，最多攒 burst 个。只在单个进程内有效，多台机器要放到 Redis 里。"""

    def __init__(self, rate: float, burst: int, clock=time.monotonic):
        self.rate, self.burst, self.clock = rate, burst, clock
        self.buckets: dict[str, tuple[float, float]] = {}

    def allow(self, user: str) -> bool:
        now = self.clock()
        tokens, last = self.buckets.get(user, (self.burst, now))
        tokens = min(self.burst, tokens + (now - last) * self.rate)
        ok = tokens >= 1
        self.buckets[user] = (tokens - 1 if ok else tokens, now)
        return ok
