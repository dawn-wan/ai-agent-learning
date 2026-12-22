"""6-3 课：让自己的 Agent 使用 MCP 服务里的工具。

python site/code/s6_03_agent.py "daily-report 为什么失败？先把它暂停"
"""
import sys
from pathlib import Path

from hybrid import BM25
from mcp_tools import McpConnection, local_server
from mini_agent import Agent, print_event
from toolkit import Tool

SERVER = str(Path(__file__).parent / "s6_02_server.py")


def ask_user(tool: Tool, raw_args: str) -> tuple[bool, str]:
    answer = input(f"  【需要确认】{tool.name} {raw_args}\n  同意请输入 y：")
    return answer.strip().lower() == "y", "用户不同意"


def pick_tools(tools: list[Tool], question: str, k: int = 8, always: set[str] = frozenset()) -> list[Tool]:
    """工具太多时，只把和问题最相关的几个交给模型。always 里的工具一定保留。"""
    if len(tools) <= k:
        return tools
    scores = BM25([f"{t.name.replace('_', ' ')} {t.description}" for t in tools]).scores(question)
    ranked = sorted(range(len(tools)), key=lambda i: (tools[i].name not in always, -scores[i]))
    return [tools[i] for i in sorted(ranked[:k])]  # 保持原来的顺序


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "daily-report 为什么失败？怎么改？"
    # 服务是我们自己写的，所以相信它的“只读”声明。第三方服务请保持 trusted=False
    with McpConnection(local_server(SERVER), prefix="bluebird_", trusted=True) as bluebird:
        tools = bluebird.tools()
        print("发现的工具：", "、".join(f"{t.name}（{'只读' if t.risk == 'read' else '要审批'}）" for t in tools))
        agent = Agent("你是定时任务平台的助手。先查清事实再回答，结论要注明依据。",
                      pick_tools(tools, question), approve=ask_user, on_event=print_event)
        print(agent.run(question).text)
