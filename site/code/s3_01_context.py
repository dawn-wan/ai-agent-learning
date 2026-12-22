"""3-1 课：上下文里到底装了什么。用假模型跑一次日志排查，不需要 API Key。"""
import json

from fake_llm import FakeLLM
from s2_08_log_agent import SYSTEM, list_code, read_code, read_log, search_logs
from mini_agent import Agent
from tokens import estimate, of_message

llm = FakeLLM(
    [("search_logs", {"keyword": "失败", "limit": 50})],
    [("search_logs", {"keyword": "INFO", "limit": 50})],  # 一次没什么用的搜索
    [("read_log", {"line": 73, "around": 30})],
    [("read_code", {"file": "PaymentClient.java"})],
    "原因：READ_TIMEOUT_MS 只有 500 毫秒，而渠道需要 1 到 3 秒。",
)
tools = [search_logs, read_log, list_code, read_code]
agent = Agent(SYSTEM, tools, client=llm, model="fake")
result = agent.run("预支付接口大量超时，是什么问题？")

parts = {
    "系统提示词": estimate(SYSTEM),
    "工具说明书": estimate(json.dumps([t.schema() for t in tools], ensure_ascii=False)),
}
for m in result.messages:
    label = {"user": "用户问题", "assistant": "模型输出", "tool": "工具结果"}[m["role"]]
    parts[label] = parts.get(label, 0) + of_message(m)

total = sum(parts.values())
print(f"最后共约 {total} token：")
for label, n in sorted(parts.items(), key=lambda x: -x[1]):
    print(f"  {label:　<6} {n:>6}  {'█' * round(n / total * 40)} {n / total:.0%}")

fixed = parts["系统提示词"] + parts["工具说明书"]
sent = [fixed + sum(of_message(m) for m in req["messages"][1:]) for req in llm.requests]
print("\n每一步发送的 token：", sent, " 合计：", sum(sent))
