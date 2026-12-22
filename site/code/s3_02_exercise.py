"""3-2 课练习：安全地切割历史。把 ... 换成你的代码，运行本文件检查。"""


def cut_point(messages: list[dict], keep: int) -> int:
    """第 1 题：最多保留最后 keep 条，返回从哪个下标开始保留。

    保留部分的第一条不能是 tool，否则它对应的调用就丢了。遇到这种情况就再往后切。
    """
    ...


def is_valid(messages: list[dict]) -> bool:
    """第 2 题：检查历史是否合法。每个工具调用都有结果，每个结果前面都有对应的调用。"""
    ...


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    def user(t): return {"role": "user", "content": t}
    def call(*ids): return {"role": "assistant", "tool_calls": [{"id": i} for i in ids]}
    def result(i): return {"role": "tool", "tool_call_id": i, "content": "x"}

    h = [user("问"), call("a", "b"), result("a"), result("b"), call("c"), result("c"),
         {"role": "assistant", "content": "答"}]
    assert cut_point(h, 7) == 0
    assert cut_point(h, 100) == 0
    assert cut_point(h, 3) == 4
    assert cut_point(h, 2) == 6, "从结果 c 开始会丢掉它的调用，要继续往后"
    assert cut_point(h, 4) == 4, "result b 不能单独留下"
    assert cut_point(h, 1) == 6
    print("第 1 题通过")

    assert is_valid(h)
    assert not is_valid(h[2:]), "开头的结果没有对应的调用"
    assert not is_valid(h[:3]), "调用 b 没有结果"
    assert is_valid(h[4:])
    print("第 2 题通过")
