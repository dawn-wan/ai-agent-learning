"""1-1 课：自己实现“按概率抽下一个词”。不需要 API Key。"""
import math
import random
from collections import Counter

# 模型给每个候选词打的分，分数越高越合适。真实模型的候选词有十几万个
SCORES = {"火锅": 3.2, "烧烤": 2.6, "面条": 2.0, "沙拉": 0.9, "键盘": -2.0}


def to_probs(scores: dict[str, float], temperature: float) -> dict[str, float]:
    """softmax：把任意分数变成加起来等于 1 的概率。"""
    exps = {word: math.exp(s / temperature) for word, s in scores.items()}
    total = sum(exps.values())
    return {word: e / total for word, e in exps.items()}


def pick(probs: dict[str, float]) -> str:
    """按概率抽一个词，概率大的更容易被抽中。"""
    return random.choices(list(probs), weights=list(probs.values()))[0]


for t in (0.2, 1.0, 3.0):
    probs = to_probs(SCORES, t)
    counts = Counter(pick(probs) for _ in range(1000))
    print(f"\n温度 {t}，抽 1000 次：")
    for word, p in probs.items():
        print(f"  {word}  概率 {p:6.1%}  抽中 {counts[word]} 次")
