"""10-2 课的测试，不需要模型。运行：python site/code/s10_02_test.py"""
import os
import tempfile
import unittest
from pathlib import Path

from fake_llm import FakeLLM
from s6_05_make_db import make
from s10_02_data_agent import DataAgent, ScopedDatabase, reported, same_result
from sql_guard import SqlRejected


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.back = os.getcwd()
        os.chdir(cls.folder.name)  # 审计日志写进临时目录
        make("shop.db")

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.back)
        cls.folder.cleanup()

    def rows(self, sql, city="云州"):
        return ScopedDatabase("shop.db", city).query(sql)["rows"]

    def test_only_own_city(self):
        self.assertEqual(self.rows("SELECT DISTINCT city FROM customers"), [["云州"]])
        for table in ("orders", "refunds", "order_items"):
            part, total = self.rows(f"SELECT count(*) FROM {table}")[0][0], self.rows(f"SELECT count(*) FROM {table}", None)[0][0]
            self.assertTrue(0 < part < total, table)

    def test_cannot_go_around(self):
        for sql in ("SELECT * FROM main.customers", "SELECT * FROM temp.customers", "SELECT phone FROM customers",
                    "SELECT sql FROM sqlite_master", "DROP VIEW customers"):
            with self.assertRaises(SqlRejected, msg=sql):
                self.rows(sql)

    def test_compare_results(self):
        self.assertTrue(same_result([["云州", 10.001], ["临江", 5]], [[5, "临江"], [10, "云州"]]))
        self.assertFalse(same_result([[1]], [[2]]))
        self.assertFalse(same_result([[1], [1]], [[1]]))

    def test_reported_number(self):
        self.assertTrue(reported("销售额是 308,314 元", [[308314.0]]))
        self.assertTrue(reported("退款率约 10.2%", [[0.1021]]))
        self.assertFalse(reported("销售额是 208,314 元", [[308314.0]]))

    def test_agent_keeps_last_query(self):
        llm = FakeLLM([("run_query", {"sql": "SELECT count(*) FROM products"})], [("run_query", {"sql": "SELECT * FROM users"})], "有 12 种商品")
        agent = DataAgent("shop.db", "admin", client=llm, model="m")
        self.assertIn("12", agent.ask("有几种商品").text)
        self.assertEqual(agent.last["rows"], [[12]])
        self.assertIn("不能访问表", llm.requests[2]["messages"][-1]["content"])
        self.assertIn("净销售额", llm.requests[0]["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
