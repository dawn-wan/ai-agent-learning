"""7-5 课：追踪和脱敏的测试。运行：python site/code/s7_05_test.py"""
import unittest

from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import tracing
from fake_llm import FakeLLM
from redact import redact
from toolkit import tool

exporter = InMemorySpanExporter()
tracing.setup(exporter=exporter)


@tool
def find_user(name: str) -> str:
    """查询用户。"""
    return "手机 13900001234"


class TracingTest(unittest.TestCase):
    def run_agent(self):
        exporter.clear()
        llm = FakeLLM([("find_user", {"name": "a"})], "他的邮箱是 a@example.com")
        tracing.TracedAgent("s", [find_user], client=llm, model="m").run("找人")
        return {s.name: s for s in exporter.get_finished_spans()}, exporter.get_finished_spans()

    def test_structure(self):
        by_name, spans = self.run_agent()
        self.assertEqual([s.name for s in spans], ["chat m", "execute_tool find_user", "chat m", "invoke_agent"])
        self.assertEqual(len({s.context.trace_id for s in spans}), 1, "应该属于同一条链路")
        self.assertEqual(by_name["invoke_agent"].attributes["app.total_tokens"], 30)

    def test_content_is_off_by_default(self):
        _, spans = self.run_agent()
        self.assertNotIn("139", str([dict(s.attributes) for s in spans]))

    def test_content_is_redacted_when_on(self):
        tracing.RECORD_CONTENT = True
        try:
            by_name, _ = self.run_agent()
        finally:
            tracing.RECORD_CONTENT = False
        self.assertEqual(by_name["execute_tool find_user"].attributes["app.tool.result"], "手机 [手机号]")
        self.assertEqual(by_name["invoke_agent"].attributes["app.answer"], "他的邮箱是 [邮箱]")

    def test_redact(self):
        for text, expected in {
            "key sk-abcdefghijklmnop1234": "key [密钥]",
            "Authorization: Bearer abc.def.ghi123456": "Authorization: Bearer [令牌]",
            "密码：Abc123，谢谢": "密码：[密码]，谢谢",
            "身份证 11010119900101123X 手机 13912345678": "身份证 [身份证] 手机 [手机号]",
            "订单 20260301001，金额 13900 元": "订单 20260301001，金额 13900 元",  # 不能误伤
        }.items():
            self.assertEqual(redact(text), expected)


if __name__ == "__main__":
    unittest.main()
