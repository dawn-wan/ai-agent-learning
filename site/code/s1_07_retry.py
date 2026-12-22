"""1-7 课：带退避的重试。这里用假的接口演示，不需要 API Key。"""
import random
import time


class ApiError(Exception):
    def __init__(self, status: int, retry_after: float | None = None):
        super().__init__(f"HTTP {status}")
        self.status, self.retry_after = status, retry_after


def should_retry(e: ApiError) -> bool:
    """限流、超时和服务端错误是暂时的；4xx 里其余的都是请求本身有问题，重试没有意义。"""
    return e.status in (408, 409, 429) or e.status >= 500


def backoff(attempt: int, base: float = 0.5, cap: float = 8.0) -> float:
    """第 0 次等 0～0.5 秒，之后每次上限翻倍。随机是为了避免所有客户端同时重试。"""
    return random.uniform(0, min(cap, base * 2 ** attempt))


def call_with_retry(func, max_attempts: int = 4):
    for attempt in range(max_attempts):
        try:
            return func()
        except ApiError as e:
            last = attempt == max_attempts - 1
            if last or not should_retry(e):
                raise
            wait = e.retry_after if e.retry_after is not None else backoff(attempt)
            print(f"  {e}，{wait:.2f} 秒后第 {attempt + 2} 次尝试")
            time.sleep(wait)


def fake_api(*results):
    """依次返回或抛出给定的结果。"""
    it = iter(results)

    def call():
        r = next(it)
        if isinstance(r, Exception):
            raise r
        return r
    return call


if __name__ == "__main__":
    print("先限流，再出错，然后成功：")
    print(" ", call_with_retry(fake_api(ApiError(429, retry_after=0.3), ApiError(503), "成功")))
    print("Key 错误，立刻失败：")
    try:
        call_with_retry(fake_api(ApiError(401), "不会走到这里"))
    except ApiError as e:
        print("  直接放弃：", e)
