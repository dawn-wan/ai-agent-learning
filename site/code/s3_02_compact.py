"""3-2 课：比较压缩前后发送的 token。不需要 API Key。"""
from compaction import Compactor, clear_old_results
from fake_llm import FakeLLM
from mini_agent import Agent, Limits
from s2_08_log_agent import SYSTEM, list_code, read_code, read_log, search_logs
from tokens import of_messages

TOOLS = [search_logs, read_log, list_code, read_code]


def run(prepare):
    script = [[("read_log", {"line": n, "around": 30})] for n in range(40, 400, 40)] + ["查完了"]
    llm = FakeLLM(*script)
    result = Agent(SYSTEM, TOOLS, client=llm, model="fake", prepare=prepare,
                   limits=Limits(steps=20)).run("把日志通读一遍，列出所有报错")
    return [of_messages(r["messages"]) for r in llm.requests], result


fake_summary = lambda text: f"（示例摘要）目标：列出所有报错。已读到 {text.count('[调用工具]')} 段日志。"
compactor = Compactor(trigger=3900, keep=2000, summarize=fake_summary)
for name, prepare in [
    ("不处理", lambda m: m),
    ("只清理旧的工具结果", clear_old_results),
    ("清理不够时写摘要", compactor),
]:
    sizes, result = run(prepare)
    print(f"{name}\n  每步发送 {sizes}\n  合计 {sum(sizes)}，完整历史仍有 {len(result.messages)} 条")
print(f"写了 {compactor.times} 次摘要")
