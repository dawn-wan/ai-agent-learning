"""8-7 课：上线前的检查，使用假的回答函数。运行：python site/code/s8_07_test.py"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

folder = tempfile.TemporaryDirectory()
os.environ.update(APP_DB=str(Path(folder.name) / "app.db"), DAILY_TOKENS_PER_USER="250")

from fastapi.testclient import TestClient  # noqa: E402

import s8_07_app as service  # noqa: E402
from citations import Cited  # noqa: E402
from s8_03_api import token_hash  # noqa: E402

os.environ["APP_TOKENS"] = json.dumps({token_hash("a"): "alice", token_hash("b"): "bob"})
client = TestClient(service.app)


def answer(question, chunks, on_usage):
    on_usage(SimpleNamespace(prompt_tokens=90, completion_tokens=10, total_tokens=100))
    if "出错" in question:
        raise RuntimeError("内部地址 10.0.0.1")
    return Cited(text="默认重试 3 次[1]", refused=False, sources=["retry.md"], problems=[])


def ask(question, token="a"):
    r = client.post("/ask", json={"question": question}, headers={"Authorization": f"Bearer {token}"})
    fields = [line.split(":", 1) for line in r.text.splitlines() if line.startswith(("event", "data"))]
    events = [(fields[i][1].strip(), json.loads(fields[i + 1][1])) for i in range(0, len(fields), 2)]
    return r.status_code, events


class AppTest(unittest.TestCase):
    def setUp(self):
        service.answer_with_sources = answer
        service.store.db.execute("DELETE FROM usage")
        service.limiter.buckets.clear()
        service.cache.items.clear()

    @classmethod
    def tearDownClass(cls):
        service.store.db.close()
        folder.cleanup()

    def test_answer_and_feedback(self):
        _, events = ask("重试几次？")
        self.assertEqual([e for e, _ in events], ["step", "step", "answer"])
        body = {"id": events[-1][1]["id"], "vote": "up"}
        self.assertEqual(client.post("/feedback", json=body, headers={"Authorization": "Bearer b"}).status_code, 404, "不能评价别人的")
        self.assertEqual(client.post("/feedback", json=body, headers={"Authorization": "Bearer a"}).status_code, 200)
        self.assertEqual(client.post("/feedback", json=body, headers={"Authorization": "Bearer a"}).status_code, 404, "不能重复评价")

    def test_requires_login(self):
        self.assertEqual(client.post("/ask", json={"question": "重试"}).status_code, 401)

    def test_cache_is_free(self):
        ask("重试几次？")
        ask("重试几次")
        self.assertEqual(service.store.used("alice"), 100)

    def test_daily_budget(self):
        results = [ask(f"问题{i}")[1][-1][0] for i in range(4)]
        self.assertEqual(results, ["answer", "answer", "answer", "error"], "超过 250 之后应该停止")
        self.assertEqual(ask("问题9", "b")[1][-1][0], "answer", "不影响其他人")

    def test_rate_limit(self):
        for _ in range(5):
            ask("重试几次？")
        self.assertIn("太快", ask("重试几次？")[1][-1][1]["message"])

    def test_error_is_hidden_but_charged(self):
        _, events = ask("出错")
        self.assertNotIn("10.0.0.1", str(events))
        self.assertEqual(service.store.used("alice"), 100)

    def test_metrics(self):
        ask("重试几次？")
        text = client.get("/metrics").text
        self.assertIn('qa_requests_total{result="answered"', text)
        self.assertNotIn("alice", text)

    def test_personal_data_not_stored(self):
        ask("我的手机 13900001234 收不到告警")
        self.assertNotIn("13900001234", str(service.store.db.execute("SELECT * FROM answers").fetchall()))


if __name__ == "__main__":
    unittest.main()
