"""把同步的 Agent 接到异步的网页接口上：边运行边推送事件，用户离开就停止。"""
import asyncio
import threading
from typing import AsyncIterator, Callable

from mini_agent import Agent


class Cancelled(Exception):
    """用户取消了请求。"""


async def run_streaming(make_agent: Callable[..., Agent], question: str, history: list[dict] = ()) -> AsyncIterator[tuple[str, dict]]:
    """依次产出（事件名, 数据）。make_agent 会收到 on_event 参数。

    调用方提前结束（例如用户关闭了网页）时，会在下一个事件处停止 Agent，不再继续花钱。
    """
    loop, queue, stop = asyncio.get_running_loop(), asyncio.Queue(), threading.Event()

    def push(kind: str, data: dict) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, (kind, data))  # 从工作线程安全地交给事件循环

    def on_event(kind: str, text: str) -> None:
        if stop.is_set():
            raise Cancelled
        if kind == "行动":  # 只告诉用户在做什么，不推送工具的参数和原始结果
            push("step", {"tool": text.split("(", 1)[0]})

    def work() -> None:
        try:
            r = make_agent(on_event=on_event).run(question, history)
            push("answer", {"text": r.text, "reason": r.reason, "tokens": r.input_tokens + r.output_tokens})
        except Cancelled:
            pass
        except Exception as e:
            print(f"Agent 出错：{type(e).__name__}: {e}")  # 详细原因写进服务端日志
            push("error", {"message": "服务出错了，请稍后再试"})  # 不把内部细节发给用户
        finally:
            push("end", {})

    threading.Thread(target=work, daemon=True).start()
    try:
        while True:
            kind, data = await queue.get()
            if kind == "end":
                return
            yield kind, data
    finally:
        stop.set()
