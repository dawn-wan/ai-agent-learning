"""6-2 课：一个 MCP 服务，把“青鸟”平台的文档和任务开放给任何支持 MCP 的客户端。

python site/code/s6_02_server.py          本地方式（stdio），由客户端负责启动
python site/code/s6_02_server.py --http   网络方式，地址 http://127.0.0.1:3001/mcp
"""
import sys
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from hybrid import Retriever, load_chunks

DOCS = Path(__file__).parent / "data/docs"
JOBS = {
    "daily-report": {"schedule": "0 9 * * *", "status": "运行中", "last_run": "失败 BB-5002"},
    "sync-stock": {"schedule": "*/10 * * * *", "status": "运行中", "last_run": "成功"},
}

mcp = MCPServer("bluebird", instructions="青鸟定时任务平台。回答用法问题前，先用 search_docs 查文档。")
retriever = Retriever(load_chunks(), embed=None)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def search_docs(query: Annotated[str, Field(min_length=2, description="要查的内容，例如“重试 间隔”")]) -> str:
    """搜索青鸟平台的公开文档，返回最相关的几段原文。"""
    found = retriever.search(query, k=3)
    return "\n\n".join(f"【{c.doc} / {c.heading}】\n{c.content}" for c in found) or "没有找到，请换个说法"


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def list_jobs() -> list[dict]:
    """列出全部定时任务，以及最近一次运行的结果。"""
    return [{"name": name, **job} for name, job in JOBS.items()]


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True))
def pause_job(name: str) -> str:
    """暂停一个定时任务。暂停期间错过的触发不会补跑。"""
    if name not in JOBS:
        # 普通异常的内容不会告诉客户端，只有 ToolError 的文字会
        raise ToolError(f"没有任务 {name}，可选：{'、'.join(JOBS)}")
    JOBS[name]["status"] = "已暂停"
    return f"{name} 已暂停"


@mcp.resource("docs://{name}")
def read_doc(name: str) -> str:
    """一篇完整的文档。资源由用户或客户端选择，不由模型决定。"""
    allowed = {c.doc for c in retriever.chunks if c.visibility == "public"}
    if name not in allowed:  # 只允许公开文档，同时也挡住了 ../ 这类路径
        raise ResourceError("没有这篇文档")
    return (DOCS / name).read_text(encoding="utf-8")


@mcp.prompt()
def diagnose(job: str) -> str:
    """排查一个任务失败的原因。"""
    return f"请用 list_jobs 查看任务 {job} 最近的结果，再用 search_docs 查错误码，最后给出原因和修改建议。"


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http", host="127.0.0.1", port=3001)
    else:
        mcp.run()  # stdio 方式下，标准输出是通信通道，不能用 print 打印日志
