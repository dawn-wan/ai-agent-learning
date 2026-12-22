"""把 MCP 服务里的工具，变成 toolkit 的 Tool，交给我们自己的 Agent 使用。"""
import asyncio
import sys
import threading
from dataclasses import dataclass, field

from mcp import Client, StdioServerParameters
from pydantic import BaseModel, ConfigDict

from toolkit import Tool, ToolError


class AnyArgs(BaseModel):
    """参数由 MCP 服务自己校验，这里原样放行。"""
    model_config = ConfigDict(extra="allow")


@dataclass
class McpTool(Tool):
    input_schema: dict = field(default_factory=dict)

    def schema(self) -> dict:
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": self.input_schema}}


class McpConnection:
    """MCP 的 SDK 是异步的，我们的 Agent 是同步的。用一个后台线程专门运行事件循环，两边就能对接。"""

    def __init__(self, server, prefix: str = "", allow: set[str] | None = None, trusted: bool = False):
        """server 可以是网址、StdioServerParameters，或者（测试时）一个 MCPServer 对象。
        allow 是允许使用的工具名单；trusted 表示是否相信服务自己声明的“只读”。"""
        self.server, self.prefix, self.allow, self.trusted = server, prefix, allow, trusted
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self) -> None:
        self.loop.run_forever()
        self.loop.close()

    def _run(self, coroutine, timeout: float = 30):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(timeout)

    def __enter__(self) -> "McpConnection":
        self._ready, self._stop = threading.Event(), asyncio.Event()
        self._error = None
        self._task = asyncio.run_coroutine_threadsafe(self._hold(), self.loop)
        self._ready.wait(30)
        if self._error or not self._ready.is_set():
            raise ConnectionError(f"连接 MCP 服务失败：{self._error or '超时'}")
        return self

    async def _hold(self) -> None:
        """连接的建立和关闭必须在同一个协程里完成。"""
        try:
            async with Client(self.server) as self.client:
                self._ready.set()
                await self._stop.wait()
        except Exception as e:
            self._error = e
            self._ready.set()

    def __exit__(self, *_) -> None:
        self.loop.call_soon_threadsafe(self._stop.set)
        self._task.result(10)
        self.loop.call_soon_threadsafe(self.loop.stop)

    def tools(self) -> list[Tool]:
        async def collect():
            found, cursor = [], None
            while True:  # 工具很多时会分页返回
                page = await self.client.list_tools(cursor=cursor)
                found += page.tools
                cursor = page.next_cursor
                if not cursor:
                    return found
        return [self._convert(t) for t in self._run(collect()) if self.allow is None or t.name in self.allow]

    def _convert(self, t) -> Tool:
        # 没有声明只读，或者服务不可信，一律当作写操作，需要审批
        read_only = self.trusted and bool(t.annotations and t.annotations.read_only_hint)

        def call(**args) -> str:
            result = self._run(self.client.call_tool(t.name, args), timeout=60)
            text = "\n".join(c.text if c.type == "text" else f"（{c.type} 内容，已省略）" for c in result.content)
            if result.is_error:
                raise ToolError(text)
            return text

        return McpTool(self.prefix + t.name, (t.description or t.name)[:1000], AnyArgs, call,
                       "read" if read_only else "write", t.input_schema)


def local_server(script: str, python: str | None = None) -> StdioServerParameters:
    return StdioServerParameters(command=python or sys.executable, args=[script])
