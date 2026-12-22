"""4-2 课练习的参考答案。"""
import math


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.hypot(*a) * math.hypot(*b))


def top_k(query: list[float], items: dict[str, list[float]], k: int) -> list[tuple[str, float]]:
    scored = [(name, cosine(query, v)) for name, v in items.items()]
    return sorted(scored, key=lambda x: -x[1])[:k]


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    assert abs(cosine([1, 0], [2, 0]) - 1) < 1e-9, "方向相同，和长度无关"
    assert abs(cosine([1, 0], [0, 3])) < 1e-9, "互相垂直"
    assert abs(cosine([1, 1], [-1, -1]) + 1) < 1e-9, "方向相反"
    assert abs(cosine([1, 2, 3], [4, 5, 6]) - 0.974631846) < 1e-6
    print("第 1 题通过")

    items = {"猫": [0.9, 0.1], "狗": [0.8, 0.3], "汽车": [0.1, 0.9]}
    assert [name for name, _ in top_k([1, 0], items, 2)] == ["猫", "狗"]
    assert [name for name, _ in top_k([0, 1], items, 1)] == ["汽车"]
    assert len(top_k([0, 1], items, 10)) == 3
    print("第 2 题通过")
