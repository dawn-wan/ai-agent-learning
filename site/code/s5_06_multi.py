"""5-6 课：主 Agent 把活派给子 Agent。每个子 Agent 有自己的上下文，只交回结论。"""
import sys
from typing import Annotated

from pydantic import Field

from hybrid import Retriever, load_chunks
from mini_agent import Agent, Limits, Result
from s2_08_log_agent import list_code, read_code, read_log, search_logs
from s4_07_agentic import search_tools
from toolkit import Tool, tool

SPECIALISTS = {
    "log": ("日志专家：在商城的应用日志里查找事实",
            "你负责在日志里查找事实。只报告看到的内容和行号，不要猜原因。", [search_logs, read_log]),
    "code": ("代码专家：阅读商城的 Java 源代码，解释行为",
             "你负责阅读代码。指出类名、方法和行号，说明代码实际的行为。", [list_code, read_code]),
    "docs": ("文档专家：查询青鸟定时任务平台的产品文档",
             "你负责查询产品文档，并注明文件名。", None),
}


def delegate_tool(results: list[tuple[str, Result]], verbose: bool = True, **agent_options) -> Tool:
    @tool
    def delegate(
        who: Annotated[str, Field(description="；".join(f"{k} = {v[0]}" for k, v in SPECIALISTS.items()))],
        task: Annotated[str, Field(min_length=10, description="完整的任务说明。对方看不到你们的对话，要写清背景、已知线索、要回答什么")],
    ) -> str:
        """把一个独立的子任务交给专家，拿回结论。"""
        if who not in SPECIALISTS:
            return f"没有这位专家，可选：{'、'.join(SPECIALISTS)}"
        _, system, tools = SPECIALISTS[who]
        sub = Agent(system + "\n最后用不超过 200 字报告结论和依据；没查到就直说。",
                    tools or search_tools(Retriever(load_chunks(), embed=None)), limits=Limits(steps=8), **agent_options)
        r = sub.run(task)  # 全新的上下文：只有任务说明，没有主 Agent 的历史
        results.append((who, r))
        if verbose:
            print(f"  [{who}] {task[:60]}…\n      → {r.text[:100]}（{r.steps} 步，{r.input_tokens + r.output_tokens} token）")
        return r.text
    return delegate


SYSTEM = """你是值班负责人，负责查清故障并给出结论。你自己不能查资料，只能派给专家。
互不依赖的任务一次派出去；后一个任务依赖前一个的结果时，把已知线索写进任务说明。
专家的结论互相矛盾时，要追问，不要自己挑一个。最后给出原因、证据和建议。"""

if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "报表任务今天失败了好几次，分别是什么原因？"
    results: list[tuple[str, Result]] = []
    r = Agent(SYSTEM, [delegate_tool(results)], limits=Limits(steps=8, tool_timeout=180, seconds=600)).run(question)
    print(f"\n{r.text}")
    main_tokens = r.input_tokens + r.output_tokens
    sub_tokens = sum(s.input_tokens + s.output_tokens for _, s in results)
    print(f"\n主 Agent {main_tokens} token，{len(results)} 个子任务共 {sub_tokens} token，合计 {main_tokens + sub_tokens}")
