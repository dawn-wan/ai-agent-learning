"""2-5 课练习：循环的保险丝。把 ... 换成你的代码，运行本文件检查。"""


class LoopGuard:
    def __init__(self, max_steps: int, max_tokens: int):
        self.max_steps, self.max_tokens = max_steps, max_tokens
        self.steps = self.tokens = 0
        self.seen = {}

    def add_step(self, tokens: int) -> None:
        """记录走了一步，用掉 tokens。"""
        ...

    def check(self) -> str | None:
        """第 1、2 题：还能继续就返回 None；否则返回原因，文字里包含“步”或“token”。"""
        ...

    def is_repeat(self, name: str, raw_args: str) -> bool:
        """第 3 题：同一个工具、同样的参数，第 3 次出现时返回 True。

        注意 {"a":1,"b":2} 和 {"b":2,"a":1} 是同样的参数。
        """
        ...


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
