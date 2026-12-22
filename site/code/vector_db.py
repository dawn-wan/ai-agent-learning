"""用 PostgreSQL + pgvector 保存和检索文档块。"""
import hashlib
import os
from typing import Callable

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector

from chunking import Chunk

DEFAULT_DSN = "postgresql://postgres:learn@localhost:5433/postgres"


def connect(dsn: str | None = None) -> psycopg.Connection:
    try:
        conn = psycopg.connect(dsn or os.getenv("PG_DSN") or DEFAULT_DSN, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as e:
        raise SystemExit(f"连不上数据库。先确认 Docker 已启动，再运行 docker start agent-pg\n{e}")
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)  # 让 psycopg 认识 vector 类型
    return conn


def create_table(conn: psycopg.Connection, dim: int) -> None:
    """dim 是向量的长度，由向量模型决定，建表后不能混用。"""
    conn.execute(f"""CREATE TABLE IF NOT EXISTS chunk (
        id         bigserial PRIMARY KEY,
        doc        text NOT NULL,
        hash       text NOT NULL,
        heading    text NOT NULL,
        content    text NOT NULL,
        visibility text NOT NULL,
        embedding  vector({int(dim)}) NOT NULL,
        UNIQUE (doc, hash))""")
    conn.execute("CREATE INDEX IF NOT EXISTS chunk_embedding ON chunk USING hnsw (embedding vector_cosine_ops)")
    actual = conn.execute(
        "SELECT atttypmod FROM pg_attribute WHERE attrelid = 'chunk'::regclass AND attname = 'embedding'").fetchone()[0]
    if actual != dim:
        raise SystemExit(f"表里的向量长度是 {actual}，当前模型是 {dim}。换了模型就要重建：加上 --rebuild 再运行")


def sync(conn: psycopg.Connection, chunks: list[Chunk], model: str,
         embed: Callable[[list[str]], list[list[float]]]) -> tuple[int, int, int]:
    """让数据库和 chunks 保持一致，只为新内容计算向量。返回（新增, 删除, 未变）。

    chunks 必须是全部文档的完整结果，不在里面的旧数据会被删除。
    """
    # 哈希里包含模型名：换了模型，旧向量就全部作废
    wanted = {(c.doc, hashlib.sha256(f"{model}\n{c.visibility}\n{c.text}".encode()).hexdigest()): c for c in chunks}
    if not wanted:
        raise ValueError("没有任何文档块，已停止，以免清空数据库")
    exists = conn.execute("SELECT to_regclass('chunk')").fetchone()[0]
    current = set(conn.execute("SELECT doc, hash FROM chunk").fetchall()) if exists else set()

    new = [k for k in wanted if k not in current]
    old = [k for k in current if k not in wanted]
    vectors = embed([wanted[k].text for k in new]) if new else []  # 先算完，再动数据库
    if new:
        create_table(conn, len(vectors[0]))
    with conn.transaction(), conn.cursor() as cur:  # 增删在一个事务里，搜索的人看不到中间状态
        cur.executemany("DELETE FROM chunk WHERE doc = %s AND hash = %s", old)
        cur.executemany(
            "INSERT INTO chunk (doc, hash, heading, content, visibility, embedding) VALUES (%s, %s, %s, %s, %s, %s)",
            [(doc, h, wanted[doc, h].heading, wanted[doc, h].content, wanted[doc, h].visibility, Vector(v))
             for (doc, h), v in zip(new, vectors, strict=True)])
    return len(new), len(old), len(wanted) - len(new)


SEARCH = """
    SELECT doc, heading, content, 1 - (embedding <=> %(q)s) AS score
    FROM chunk
    WHERE visibility = ANY(%(allowed)s)
    ORDER BY embedding <=> %(q)s
    LIMIT %(k)s"""


def search(conn: psycopg.Connection, vector: list[float], allowed: list[str], k: int = 4) -> list[dict]:
    """allowed 必须来自登录用户的权限，不能由模型或用户填写。"""
    rows = conn.execute(SEARCH, {"q": Vector(vector), "allowed": allowed, "k": k}).fetchall()
    return [dict(zip(("doc", "heading", "content", "score"), r)) for r in rows]
