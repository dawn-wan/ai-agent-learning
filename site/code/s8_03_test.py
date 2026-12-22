"""8-3 课：启动真实的服务来测试流式、鉴权和取消，但使用假模型。运行：python site/code/s8_03_test.py"""
import json
import os
import threading
import time
import unittest

import httpx
import uvicorn

import s8_03_api as api
from fake_llm import FakeLLM
from mini_agent import Agent

URL = "http://127.0.0.1:18031"
HEADERS = {"Authorization": "Bearer test-token"}
llm = None


class SlowLLM(FakeLLM):
    def _create(self, **request):
        time.sleep(0.3)
        return super()._create(**request)


def fake_agent(on_event):
    return Agent("s", [api.query_order], client=llm, model="m", on_event=on_event)


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["APP_TOKENS"] = json.dumps({api.token_hash("test-token"): "tester"})
        api.make_agent = fake_agent
        cls.server = uvicorn.Server(uvicorn.Config(api.app, port=18031, log_level="warning"))
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        while not cls.server.started:
            time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(5)

    def test_auth_and_limits(self):
        self.assertEqual(httpx.get(f"{URL}/health").status_code, 200)
        self.assertEqual(httpx.post(f"{URL}/chat", json={"question": "hi"}).status_code, 401)
        bad = httpx.post(f"{URL}/chat", json={"question": "hi"}, headers={"Authorization": "Bearer x"})
        self.assertEqual(bad.status_code, 401)
        self.assertEqual(httpx.post(f"{URL}/chat", json={"question": "长" * 3000}, headers=HEADERS).status_code, 422)

    def test_events_arrive_one_by_one(self):
        global llm
        llm = SlowLLM([("query_order", {"order_id": "A1024"})], "已查到")
        times, events = [], []
        with httpx.stream("POST", f"{URL}/chat", json={"question": "hi"}, headers=HEADERS) as r:
            self.assertIn("text/event-stream", r.headers["content-type"])
            for line in r.iter_lines():
                if line.startswith("event:"):
                    events.append(line.split(":", 1)[1].strip())
                    times.append(time.monotonic())
        self.assertEqual(events, ["step", "answer"])
        self.assertGreater(times[1] - times[0], 0.2, "应该边做边推送，而不是最后一起返回")

    def test_disconnect_stops_the_agent(self):
        global llm
        llm = SlowLLM(*[[("query_order", {"order_id": f"A{i}"})] for i in range(10)], "完")
        with httpx.stream("POST", f"{URL}/chat", json={"question": "hi"}, headers=HEADERS) as r:
            next(r.iter_lines())  # 收到第一个事件就断开
        time.sleep(1.5)
        used = len(llm.requests)
        time.sleep(0.8)
        self.assertEqual(len(llm.requests), used, "断开之后，不应该继续调用模型")
        self.assertLess(used, 6)

    def test_error_hides_details(self):
        global llm
        llm = FakeLLM()  # 没有剧本，一调用就会出错
        text = httpx.post(f"{URL}/chat", json={"question": "hi"}, headers=HEADERS).text
        data = next(line for line in text.splitlines() if line.startswith("data:"))
        self.assertIn("稍后再试", json.loads(data.removeprefix("data:"))["message"])
        self.assertNotIn("IndexError", text)


if __name__ == "__main__":
    unittest.main()
