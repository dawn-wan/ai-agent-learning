"""7-4 课练习的参考答案。"""
from mini_agent import Result


def check(r: Result, must_call: list[str], before: list[tuple[str, str]]) -> list[str]:
    names = [name for name, _ in r.calls]
    problems = [f"没有使用 {n}" for n in must_call if n not in names]
    for first, then in before:
        if then in names and first not in names[:names.index(then)]:
            problems.append(f"使用 {then} 之前没有先用 {first}")
    return problems


def pass_all(rate: float, times: int) -> float:
    return rate ** times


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
