"""更快、更便宜：缓存、大小模型搭配、备用服务。"""
import hashlib
import json
import re
import time
from collections import OrderedDict
from typing import Callable

from openai import APIConnectionError, APITimeoutError, InternalServerError, RateLimitError

UNAVAILABLE = (APIConnectionError, APITimeoutError, InternalServerError, RateLimitError)


class AnswerCache:
    """同样的问题直接返回上次的答案。scope 里必须包含所有会影响答案的因素。"""

    def __init__(self, seconds: float = 3600, size: int = 1000, clock=time.monotonic):
        self.seconds, self.size, self.clock = seconds, size, clock
        self.items: OrderedDict[str, tuple[float, object]] = OrderedDict()
        self.hits = self.misses = 0

    @staticmethod
    def key(question: str, scope: dict) -> str:
        text = re.sub(r"[\s，。？！?!,.]+", "", question).lower()  # 忽略空格和标点的差别
        return hashlib.sha256(json.dumps([text, scope], sort_keys=True).encode()).hexdigest()

    def get(self, question: str, scope: dict):
        k = self.key(question, scope)
        item = self.items.get(k)
        if item and self.clock() - item[0] < self.seconds:
            self.items.move_to_end(k)
            self.hits += 1
            return item[1]
        self.misses += 1
        return None

    def put(self, question: str, scope: dict, value) -> None:
        self.items[self.key(question, scope)] = (self.clock(), value)
        while len(self.items) > self.size:
            self.items.popitem(last=False)  # 淘汰最久没用的


def cascade(attempts: list[Callable[[], object]], good_enough: Callable[[object], bool]):
    """从便宜的开始试，结果不合格再换贵的。返回（结果, 用到了第几个）。"""
    for i, attempt in enumerate(attempts):
        result = attempt()
        if good_enough(result) or i == len(attempts) - 1:
            return result, i


class Fallback:
    """主服务不可用时换备用的。连续失败几次后，暂时不再尝试，免得每个用户都白等一次超时。"""

    def __init__(self, providers: list[tuple[str, Callable]], failures: int = 3, rest: float = 30, clock=time.monotonic):
        self.providers, self.failures, self.rest, self.clock = providers, failures, rest, clock
        self.count = {name: 0 for name, _ in providers}
        self.closed_until = {name: 0.0 for name, _ in providers}

    def call(self, *args, **kwargs):
        last: Exception | None = None
        for name, func in self.providers:
            if self.clock() < self.closed_until[name]:
                continue
            try:
                result = func(*args, **kwargs)
                self.count[name] = 0
                return result
            except UNAVAILABLE as e:  # 只有“服务不可用”才换。参数错误换一家也一样会错
                last = e
                self.count[name] += 1
                if self.count[name] >= self.failures:
                    self.closed_until[name] = self.clock() + self.rest
        raise last or RuntimeError("所有模型服务都在暂停中，请稍后再试")
