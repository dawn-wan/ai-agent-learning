"""4-5 课练习：召回率和结果融合。把 ... 换成你的代码，运行本文件检查。"""


def recall_at_k(found: list[str], relevant: set[str], k: int) -> float:
    """第 1 题：全部正确答案里，有多大比例出现在前 k 条结果中。"""
    ...


def fuse(rankings: list[list[str]], k: int = 60) -> list[str]:
    """第 2 题：倒数排名融合。每个名次贡献 1/(k+名次) 分，名次从 1 开始，按总分从高到低排列。"""
    ...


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
