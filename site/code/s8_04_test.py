"""8-4 课：队列和限流的测试。运行：python site/code/s8_04_test.py"""
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from job_queue import JobQueue, RateLimiter


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = str(Path(self.folder.name) / "q.db")
        self.queues = []
        self.q = self.open()

    def open(self, **options):
        q = JobQueue(self.path, **options)
        self.queues.append(q)
        return q

    def tearDown(self):
        for q in self.queues:
            q.db.close()
        self.folder.cleanup()

    def test_same_key_is_one_job(self):
        self.assertEqual(self.q.submit({"a": 1}, "k"), self.q.submit({"a": 1}, "k"))
        self.assertIsNotNone(self.q.claim("w1"))
        self.assertIsNone(self.q.claim("w2"))

    def test_many_workers_never_share_a_job(self):
        for i in range(30):
            self.q.submit({"i": i}, f"k{i}")
        workers = [self.open() for _ in range(6)]

        def work(q):
            got = []
            while job := q.claim(f"w{id(q)}"):
                got.append(job["payload"]["i"])
            return got
        with ThreadPoolExecutor(6) as pool:
            done = [i for part in pool.map(work, workers) for i in part]
        self.assertEqual(sorted(done), list(range(30)))

    def test_crashed_worker_is_replaced(self):
        q = self.open(lease=0.1)
        id = q.submit({}, "k")
        q.claim("死掉的")
        self.assertIsNone(q.claim("新的"), "租约没到期，不能抢")
        time.sleep(0.15)
        self.assertEqual(q.claim("新的")["attempts"], 2)
        self.assertFalse(q.finish(id, "死掉的", "过期的结果"), "旧的执行者醒来后，不能覆盖结果")
        self.assertTrue(q.finish(id, "新的", "ok"))

    def test_retry_then_fail(self):
        q = self.open(max_attempts=1)
        id = q.submit({}, "k")
        q.claim("w")
        q.fail(id, "w", "出错")
        self.assertEqual(q.get(id)["status"], "failed")
        id2 = self.q.submit({}, "k2")
        self.q.claim("w")
        self.q.fail(id2, "w", "超时")
        self.assertEqual(self.q.get(id2)["status"], "waiting")
        self.assertIsNone(self.q.claim("w"), "要等一会儿才能重试")

    def test_cancel_reaches_worker(self):
        id = self.q.submit({}, "k")
        self.q.claim("w")
        self.assertTrue(self.q.heartbeat(id, "w", "第一步"))
        self.q.cancel(id)
        self.assertFalse(self.q.heartbeat(id, "w", "第二步"))

    def test_sweep_marks_dead_jobs(self):
        q = self.open(lease=0.05, max_attempts=1)
        id = q.submit({}, "k")
        q.claim("w")
        time.sleep(0.1)
        self.assertIsNone(q.claim("w2"))
        q.sweep()
        self.assertEqual(q.get(id)["status"], "failed")

    def test_rate_limiter(self):
        now = [0.0]
        limiter = RateLimiter(rate=1, burst=2, clock=lambda: now[0])
        self.assertEqual([limiter.allow("a") for _ in range(3)], [True, True, False])
        self.assertTrue(limiter.allow("b"), "每个人单独计算")
        now[0] = 1.0
        self.assertEqual([limiter.allow("a"), limiter.allow("a")], [True, False])


if __name__ == "__main__":
    unittest.main()
