"""6-3 课：不启动子进程，直接在内存里连接 MCP 服务来测试。运行：python site/code/s6_03_test.py"""
import unittest

import s6_02_server as server
from fake_llm import FakeLLM
from mcp_tools import McpConnection
from mini_agent import Agent
from s6_03_agent import pick_tools
from toolkit import Tool, execute


class McpToolsTest(unittest.TestCase):
    def test_call_and_error(self):
        with McpConnection(server.mcp, prefix="b_") as c:
            tools = {t.name: t for t in c.tools()}
            self.assertIn("BB-5002", execute(tools, "b_list_jobs", "{}"))
            self.assertIn("可选：daily-report", execute(tools, "b_pause_job", '{"name": "没有"}'), "错误要告诉模型怎么改")
            self.assertIn("错误", execute(tools, "b_search_docs", '{"query": "x"}'), "参数由服务校验")

    def test_untrusted_server_always_needs_approval(self):
        with McpConnection(server.mcp) as c:
            self.assertEqual({t.risk for t in c.tools()}, {"write"})
        with McpConnection(server.mcp, trusted=True) as c:
            self.assertEqual({t.name for t in c.tools() if t.risk == "write"}, {"pause_job"})

    def test_agent_respects_denial(self):
        with McpConnection(server.mcp, trusted=True) as c:
            llm = FakeLLM([("pause_job", {"name": "sync-stock"})], "没有暂停")
            Agent("s", c.tools(), client=llm, model="m", approve=lambda t, a: (False, "先别停")).run("停掉")
        self.assertEqual(server.JOBS["sync-stock"]["status"], "运行中")
        self.assertIn("先别停", llm.requests[1]["messages"][-1]["content"])

    def test_allow_list_and_pick(self):
        with McpConnection(server.mcp, allow={"list_jobs"}) as c:
            self.assertEqual([t.name for t in c.tools()], ["list_jobs"])
        many = [Tool(f"t{i}", d, None, None) for i, d in enumerate(["查询天气", "发送邮件", "查询订单物流", "创建日历"])]
        self.assertEqual([t.name for t in pick_tools(many, "我的订单到哪了", k=1)], ["t2"])


if __name__ == "__main__":
    unittest.main()
