"""8-5 课：缓存、级联和备用服务的测试。运行：python site/code/s8_05_test.py"""
import unittest

import httpx
from openai import APIConnectionError

from fast import AnswerCache, Fallback, cascade

DOWN = APIConnectionError(request=httpx.Request("POST", "http://x"))


class FastTest(unittest.TestCase):
    def test_cache_scope(self):
        now = [0.0]
        c = AnswerCache(seconds=10, size=2, clock=lambda: now[0])
        c.put("怎么重试？", {"docs": 1, "visibility": "public"}, "答案")
        self.assertEqual(c.get(" 怎么重试 ", {"docs": 1, "visibility": "public"}), "答案")
        self.assertIsNone(c.get("怎么重试？", {"docs": 2, "visibility": "public"}), "文档更新后，旧答案必须失效")
        self.assertIsNone(c.get("怎么重试？", {"docs": 1, "visibility": "internal"}), "权限不同，不能共用")
        now[0] = 11
        self.assertIsNone(c.get("怎么重试？", {"docs": 1, "visibility": "public"}))

    def test_cascade_stops_early(self):
        calls = []
        run = lambda x: lambda: calls.append(x) or x
        self.assertEqual(cascade([run("小"), run("大")], lambda r: True), ("小", 0))
        self.assertEqual(cascade([run("小"), run("大")], lambda r: r == "大"), ("大", 1))
        self.assertEqual(calls, ["小", "小", "大"])

    def test_fallback_and_rest(self):
        now, tried = [0.0], []

        def main():
            tried.append("主")
            raise DOWN
        f = Fallback([("主", main), ("备", lambda: "备用的回答")], failures=2, rest=30, clock=lambda: now[0])
        self.assertEqual([f.call() for _ in range(4)], ["备用的回答"] * 4)
        self.assertEqual(len(tried), 2, "连续失败 2 次后，应该直接使用备用服务")
        now[0] = 31
        f.call()
        self.assertEqual(len(tried), 3, "休息时间过后，再试一次主服务")

    def test_bad_request_is_not_retried(self):
        def bad():
            raise ValueError("参数错误")
        with self.assertRaises(ValueError):
            Fallback([("主", bad), ("备", lambda: "x")]).call()


if __name__ == "__main__":
    unittest.main()
