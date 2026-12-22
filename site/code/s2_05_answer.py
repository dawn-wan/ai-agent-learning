"""2-5 课练习的参考答案。"""
import json


class LoopGuard:
    def __init__(self, max_steps: int, max_tokens: int):
        self.max_steps, self.max_tokens = max_steps, max_tokens
        self.steps = self.tokens = 0
        self.seen = {}

    def add_step(self, tokens: int) -> None:
        self.steps += 1
        self.tokens += tokens

    def check(self) -> str | None:
        if self.steps >= self.max_steps:
            return f"已经走了 {self.steps} 步"
        if self.tokens >= self.max_tokens:
            return f"已经用了 {self.tokens} token"
        return None

    def is_repeat(self, name: str, raw_args: str) -> bool:
        try:
            args = json.dumps(json.loads(raw_args), sort_keys=True)  # 统一键的顺序和空格
        except json.JSONDecodeError:
            args = raw_args
        key = (name, args)
        self.seen[key] = self.seen.get(key, 0) + 1
        return self.seen[key] >= 3


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    g = LoopGuard(max_steps=3, max_tokens=1000)
    assert g.check() is None
    g.add_step(tokens=100)
    g.add_step(tokens=100)
    assert g.check() is None
    g.add_step(tokens=100)
    assert "步" in g.check()
    print("第 1 题通过")

    g = LoopGuard(max_steps=100, max_tokens=1000)
    g.add_step(tokens=1200)
    assert "token" in g.check()
    print("第 2 题通过")

    g = LoopGuard(max_steps=100, max_tokens=1000)
    assert g.is_repeat("search", '{"a": 1, "b": 2}') is False
    assert g.is_repeat("search", '{"a": 1, "b": 3}') is False
    assert g.is_repeat("search", '{"b":2,"a":1}') is False  # 第 2 次，还可以容忍
    assert g.is_repeat("search", '{"a": 1, "b": 2}') is True   # 第 3 次，判定为重复
    print("第 3 题通过")
