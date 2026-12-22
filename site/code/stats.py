"""评测常用的统计：一致性、置信区间、两个版本的差距是否可信。"""
import math


def kappa(a: list[bool], b: list[bool]) -> float:
    """Cohen's kappa：去掉“碰巧一致”之后，两个人的意见有多一致。1 是完全一致，0 相当于乱猜。"""
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if chance == 1 else (agree - chance) / (1 - chance)


def wilson(good: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """通过率的 95% 置信区间（Wilson 方法，题目少的时候也可靠）。"""
    if n == 0:
        return 0.0, 1.0
    p = good / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, center - half), min(1.0, center + half)


def sign_test(a: list[bool], b: list[bool]) -> float:
    """两个版本做同一批题。只看结果不同的题，如果两者一样好，出现这种差距的概率有多大（p 值）。"""
    wins = sum(y and not x for x, y in zip(a, b))
    losses = sum(x and not y for x, y in zip(a, b))
    n = wins + losses
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(max(wins, losses), n + 1)) / 2 ** n
    return min(1.0, 2 * tail)
