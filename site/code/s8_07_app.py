"""8-7 课项目参考实现：可以上线的文档问答服务。

启动：uvicorn s8_07_app:app --app-dir site/code，然后打开 http://127.0.0.1:8000
环境变量：APP_TOKENS（见 8-3 课）、DAILY_TOKENS_PER_USER、DAILY_TOKENS_TOTAL、APP_DB
"""
import asyncio
import os
import sqlite3
import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.sse import EventSourceResponse, ServerSentEvent
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from citations import answer_with_sources
from fast import AnswerCache
from hybrid import Retriever, load_chunks
from job_queue import RateLimiter
from redact import redact
from s8_03_api import CurrentUser

VERSION = os.getenv("APP_VERSION", "dev")  # 每次发布都不同，用来对比新旧版本的效果
PER_USER = int(os.getenv("DAILY_TOKENS_PER_USER", "50000"))
TOTAL = int(os.getenv("DAILY_TOKENS_TOTAL", "500000"))

REQUESTS = Counter("qa_requests_total", "提问次数", ["result", "version"])  # answered refused limited error cached
TOKENS = Counter("qa_tokens_total", "消耗的 token", ["kind"])
LATENCY = Histogram("qa_seconds", "回答用时", buckets=(1, 2, 5, 10, 20, 40, 80))
FEEDBACK = Counter("qa_feedback_total", "用户评价", ["vote", "version"])
# 注意：不要把用户名放进指标的标签，用户一多，监控系统会被撑爆


class Store:
    """用量和问答记录。"""

    def __init__(self, path: str):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS usage (day TEXT, user TEXT, tokens INTEGER, PRIMARY KEY (day, user));
            CREATE TABLE IF NOT EXISTS answers (id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, user TEXT,
                version TEXT, question TEXT, answer TEXT, sources TEXT, vote TEXT);""")

    def used(self, user: str | None = None) -> int:
        sql, args = "SELECT coalesce(sum(tokens), 0) FROM usage WHERE day = ?", [time.strftime("%Y-%m-%d")]
        if user:
            sql, args = sql + " AND user = ?", [*args, user]
        with self.lock:
            return self.db.execute(sql, args).fetchone()[0]

    def spend(self, user: str, tokens: int) -> None:
        with self.lock:
            self.db.execute("INSERT INTO usage VALUES (?, ?, ?) ON CONFLICT DO UPDATE SET tokens = tokens + excluded.tokens",
                            (time.strftime("%Y-%m-%d"), user, tokens))

    def save(self, user: str, question: str, answer: str, sources: list[str]) -> int:
        with self.lock:
            return self.db.execute("INSERT INTO answers (user, version, question, answer, sources) VALUES (?,?,?,?,?)",
                                   (user, VERSION, redact(question), redact(answer), "\n".join(sources))).lastrowid

    def vote(self, user: str, id: int, vote: str) -> bool:
        with self.lock:  # 只能评价自己的回答，而且只能评一次
            return self.db.execute("UPDATE answers SET vote = ? WHERE id = ? AND user = ? AND vote IS NULL",
                                   (vote, id, user)).rowcount == 1


app = FastAPI(title="文档问答", version=VERSION)
store = Store(os.getenv("APP_DB", "app.db"))
retriever = Retriever(load_chunks(), embed=None)
docs_version = str(hash(tuple(c.text for c in retriever.chunks)))
cache = AnswerCache()
limiter = RateLimiter(rate=1 / 6, burst=5)  # 每人平均每分钟 10 次
slots = asyncio.Semaphore(8)  # 同时最多 8 个请求在调用模型


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Vote(BaseModel):
    id: int
    vote: Literal["up", "down"]


@app.get("/")
def page() -> FileResponse:
    return FileResponse(Path(__file__).parent / "web/qa.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": VERSION, "chunks": len(retriever.chunks)}


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)  # 反向代理要禁止从公网访问这个地址


@app.post("/ask", response_class=EventSourceResponse)
async def ask(request: Ask, user: CurrentUser):
    def result(text: str, sources: list[str], refused: bool, kind: str) -> ServerSentEvent:
        REQUESTS.labels(kind, VERSION).inc()
        id = store.save(user, request.question, text, sources)
        return ServerSentEvent(event="answer", data={"id": id, "text": text, "sources": sources, "refused": refused})

    if not limiter.allow(user):
        REQUESTS.labels("limited", VERSION).inc()
        yield ServerSentEvent(event="error", data={"message": "问得太快了，请稍等一会儿"})
        return
    scope = {"docs": docs_version, "visibility": "public", "version": VERSION}
    if hit := cache.get(request.question, scope):
        yield result(hit.text, hit.sources, hit.refused, "cached")
        return
    if store.used(user) >= PER_USER or store.used() >= TOTAL:
        REQUESTS.labels("limited", VERSION).inc()
        yield ServerSentEvent(event="error", data={"message": "今天的用量已经用完，请明天再来"})
        return

    def record(u) -> None:  # 每次调用后立刻记账，即使后面出错，花掉的也算数
        store.spend(user, u.total_tokens)
        TOKENS.labels("input").inc(u.prompt_tokens)
        TOKENS.labels("output").inc(u.completion_tokens)

    start = time.monotonic()
    try:
        yield ServerSentEvent(event="step", data={"text": "正在查资料"})
        found = retriever.search(request.question, k=4)
        async with slots:
            yield ServerSentEvent(event="step", data={"text": "正在阅读并核对出处"})
            answer = await asyncio.to_thread(answer_with_sources, request.question, found, record)
        LATENCY.observe(time.monotonic() - start)
        cache.put(request.question, scope, answer)
        yield result(answer.text, answer.sources, answer.refused, "refused" if answer.refused else "answered")
    except Exception as e:
        REQUESTS.labels("error", VERSION).inc()
        print(f"出错：{type(e).__name__}: {redact(str(e))[:300]}")
        yield ServerSentEvent(event="error", data={"message": "服务出错了，请稍后再试"})


@app.post("/feedback")
def feedback(body: Vote, user: CurrentUser) -> dict:
    if not store.vote(user, body.id, body.vote):
        raise HTTPException(404, "没有这条回答，或者已经评价过了")
    FEEDBACK.labels(body.vote, VERSION).inc()
    return {"ok": True}
