"""8-4 课：后台执行长任务。

提交：python site/code/s8_04_worker.py submit "预支付接口大量超时，是什么问题？"
执行：python site/code/s8_04_worker.py work          可以在多个终端里同时运行
查看：python site/code/s8_04_worker.py status 任务编号
"""
import os
import sys
import time

from job_queue import JobQueue


class Lost(Exception):
    """任务已经被取消，或者被别人接手。"""


def handle(queue: JobQueue, job: dict, worker: str) -> None:
    from openai import APIConnectionError, APITimeoutError, InternalServerError, RateLimitError

    from s2_08_log_agent import make_agent

    def on_event(kind: str, text: str) -> None:
        if not queue.heartbeat(job["id"], worker, f"{kind} {text[:80]}"):  # 每一步都续租，并检查是否被取消
            raise Lost
        print(f"  {kind}：{text[:80]}")

    agent = make_agent()
    agent.on_event = on_event
    try:
        queue.finish(job["id"], worker, agent.run(job["payload"]["question"]).text)
    except Lost:
        print("  任务已取消或被接手，停止")
    except (APIConnectionError, APITimeoutError, InternalServerError, RateLimitError) as e:
        queue.fail(job["id"], worker, f"模型服务暂时不可用：{type(e).__name__}")  # 等一会儿可能就好了
    except Exception as e:
        queue.fail(job["id"], worker, f"{type(e).__name__}: {e}", retry=False)  # 代码或参数的错误，重试没有意义


if __name__ == "__main__":
    command, *args = sys.argv[1:] or [""]
    q = JobQueue(lease=120)  # 要比单独一次模型调用的最长时间更长
    if command == "submit" and args:
        print("任务编号：", q.submit({"question": args[0]}, key=args[0]))  # 示例用问题本身当幂等键
    elif command == "status" and args:
        print(q.get(args[0]) or "没有这个任务")
    elif command == "work":
        me = f"worker-{os.getpid()}"
        print(f"{me} 开始工作，按 Ctrl+C 退出")
        while True:
            q.sweep()
            job = q.claim(me)
            if job:
                print(f"领取 {job['id'][:8]}（第 {job['attempts']} 次）")
                handle(q, job, me)
            else:
                time.sleep(1)
    else:
        raise SystemExit(__doc__)
