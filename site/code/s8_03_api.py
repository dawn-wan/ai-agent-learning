"""8-3 课：把 Agent 变成网页接口。

启动：uvicorn s8_03_api:app --app-dir site/code
文档：http://127.0.0.1:8000/docs
"""
import hashlib
import hmac
import json
import os
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field

from mini_agent import Agent, Limits
from s2_03_agent import query_order, query_stock
from sse_agent import run_streaming

app = FastAPI(title="客服 Agent")
bearer = HTTPBearer(auto_error=False)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)  # 限制长度，否则一个请求就能花掉很多钱


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def users() -> dict[str, str]:
    """APP_TOKENS 形如 {"令牌的哈希": "用户名"}。只保存哈希，配置泄露时别人也拿不到令牌。"""
    return json.loads(os.getenv("APP_TOKENS", "{}"))


def current_user(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    """相当于 Spring Security 的过滤器：验证身份，把用户交给接口方法。"""
    if credentials:
        given = token_hash(credentials.credentials)
        for known, name in users().items():
            if hmac.compare_digest(given, known):
                return name
    raise HTTPException(401, "请先登录", headers={"WWW-Authenticate": "Bearer"})


CurrentUser = Annotated[str, Depends(current_user)]


def make_agent(on_event) -> Agent:
    return Agent("你是电商客服，查到事实后再回答，不超过 100 字。", [query_order, query_stock],
                 on_event=on_event, limits=Limits(steps=6, seconds=60))


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}  # 不调用模型，否则健康检查也要花钱


@app.post("/chat", response_class=EventSourceResponse)
async def chat(request: ChatRequest, user: CurrentUser):
    async for kind, data in run_streaming(make_agent, request.question):
        yield ServerSentEvent(event=kind, data=data)


if __name__ == "__main__":
    import secrets
    token = secrets.token_urlsafe(24)
    print("新令牌（只显示这一次）：", token)
    print("启动服务之前，先设置环境变量：")
    print(f"""$env:APP_TOKENS = '{json.dumps({token_hash(token): "me"})}'""")
