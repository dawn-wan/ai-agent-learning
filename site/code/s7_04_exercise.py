"""7-4 课练习：检查过程，以及连续成功的概率。把 ... 换成你的代码，运行本文件检查。"""
from mini_agent import Result


def check(r: Result, must_call: list[str], before: list[tuple[str, str]]) -> list[str]:
    """第 1 题：返回违反的规则。must_call 里的工具必须用过；before 里的 (先, 后) 表示用“后”之前必须用过“先”。"""
    ...


def pass_all(rate: float, times: int) -> float:
    """第 2 题：单次成功率是 rate，连续 times 次全部成功的概率是多少？"""
    ...


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    r = lambda *names, steps=3, reason="完成": Result("", reason, [], steps=steps, calls=[(n, "{}") for n in names])
    refund = {"must_call": ["query_order"], "before": [("query_order", "refund")]}
    assert check(r("query_order", "refund"), **refund) == []
    assert len(check(r("refund", "query_order"), **refund)) == 1, "先退款再查订单，结果可能碰巧是对的，但过程不合格"
    assert len(check(r("refund"), **refund)) == 2, "既没有查过订单，又直接退款，是两个问题"
    assert check(r("query_order"), **refund) == [], "没有退款时，不用检查先后顺序"
    print("第 1 题通过")

    assert pass_all(0.9, 1) == 0.9
    assert abs(pass_all(0.9, 8) - 0.43) < 0.01, "单次 90%，连续 8 次都成功只有 43%"
    print("第 2 题通过")
