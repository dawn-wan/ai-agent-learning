"""4-5 课练习的参考答案。"""


def recall_at_k(found: list[str], relevant: set[str], k: int) -> float:
    return len(relevant & set(found[:k])) / len(relevant)


def fuse(rankings: list[list[str]], k: int = 60) -> list[str]:
    score: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            score[item] = score.get(item, 0) + 1 / (k + rank)
    return sorted(score, key=lambda x: -score[x])


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    assert abs(recall_at_k(["a", "b", "c"], {"b", "x"}, 3) - 0.5) < 1e-9
    assert recall_at_k(["a", "b", "c"], {"c"}, 2) == 0
    assert recall_at_k(["a"], {"a"}, 5) == 1
    print("第 1 题通过")

    assert fuse([["a", "b", "c"], ["b", "d"]])[0] == "b", "两边都靠前的应该排第一"
    assert set(fuse([["a", "b"], ["c"]])) == {"a", "b", "c"}, "只在一边出现的也要保留"
    assert fuse([["a", "b"], []]) == ["a", "b"]
    print("第 2 题通过")
