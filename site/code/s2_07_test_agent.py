"""2-7 课：用假模型测试 Agent。运行：python site/code/s2_07_test_agent.py"""
import unittest

from fake_llm import FakeLLM
from mini_agent import Agent, Limits
from toolkit import FatalError, tool

deleted = []


@tool
def add(a: int, b: int) -> int:
    """两数相加。"""
    return a + b


@tool(risk="write")
def delete(item: str) -> str:
    """删除一项。"""
    deleted.append(item)
    return "已删除"


@tool
def broken() -> str:
    """密钥失效的工具。"""
    raise FatalError("密钥失效")


def agent(llm, **kw):
    return Agent("你是助手", [add, delete, broken], client=llm, model="fake", **kw)


class AgentTest(unittest.TestCase):
    def setUp(self):
        deleted.clear()

    def test_tool_result_goes_back_to_model(self):
        llm = FakeLLM([("add", {"a": 1, "b": 2})], "等于 3")
        r = agent(llm).run("1+2")
        self.assertEqual((r.text, r.reason, r.steps), ("等于 3", "完成", 2))
        self.assertEqual(llm.requests[1]["messages"][-1]["content"], "3")

    def test_every_parallel_call_gets_a_result(self):
        llm = FakeLLM([("add", {"a": 1, "b": 1}), ("nope", {}), ("add", "{坏的")], "好")
        r = agent(llm).run("x")
        calls = next(m["tool_calls"] for m in r.messages if m.get("tool_calls"))
        results = [m for m in r.messages if m["role"] == "tool"]
        self.assertEqual([c["id"] for c in calls], [m["tool_call_id"] for m in results])
        self.assertIn("没有名为 nope", results[1]["content"])
        self.assertIn("参数不符合要求", results[2]["content"])

    def test_stops_at_max_steps(self):
        script = [[("add", {"a": i, "b": 0})] for i in range(3)]
        r = agent(FakeLLM(*script, "只查到一部分"), limits=Limits(steps=3)).run("x")
        self.assertEqual((r.text, r.reason), ("只查到一部分", "已经走了 3 步"))

    def test_leaves_no_dangling_call_when_forced_to_finish(self):
        one = [("add", {"a": 1, "b": 0})]
        r = agent(FakeLLM(one, one), limits=Limits(steps=1)).run("x")
        self.assertNotIn("tool_calls", r.messages[-1])

    def test_repeated_call_is_blocked(self):
        same = [("add", {"a": 1, "b": 1})]
        r = agent(FakeLLM(same, same, same, "放弃")).run("x")
        self.assertIn("同样的参数", [m for m in r.messages if m["role"] == "tool"][-1]["content"])

    def test_write_is_denied_by_default(self):
        r = agent(FakeLLM([("delete", {"item": "x"})], "没删成")).run("删除 x")
        self.assertEqual(deleted, [])
        self.assertIn("被拒绝", r.messages[-2]["content"])

    def test_write_runs_after_approval(self):
        agent(FakeLLM([("delete", {"item": "x"})], "好了"), approve=lambda t, a: (True, "")).run("删除 x")
        self.assertEqual(deleted, ["x"])

    def test_fatal_error_stops_agent(self):
        with self.assertRaises(FatalError):
            agent(FakeLLM([("broken", {})])).run("x")

    def test_history_is_not_modified(self):
        history = [{"role": "user", "content": "旧"}, {"role": "assistant", "content": "旧答"}]
        r = agent(FakeLLM("新答")).run("新", history)
        self.assertEqual(len(history), 2)
        self.assertEqual(len(r.messages), 4)


if __name__ == "__main__":
    unittest.main()
