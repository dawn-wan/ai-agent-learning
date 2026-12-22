"""7-2 课：检查评测集的质量，并划分成开发集和测试集。不需要 API Key。"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from hybrid import tokenize

QUESTIONS = Path(__file__).parent / "data/qa/questions.json"


def split_of(question: str, test_ratio: float = 0.4) -> str:
    """根据问题内容决定属于哪一份。以后增加题目，旧题的归属不会变。"""
    number = int(hashlib.sha256(question.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "test" if number < test_ratio else "dev"


def similar(a: str, b: str) -> float:
    x, y = set(tokenize(a)), set(tokenize(b))
    return len(x & y) / max(1, len(x | y))


def check(cases: list[dict]) -> list[str]:
    """返回需要处理的问题。"""
    problems = []
    for i, a in enumerate(cases):
        if a["doc"] and not a["must"]:
            problems.append(f"没有评分标准：{a['q']}")
        if a["doc"] and not all(any(w.lower() in a["answer"].lower() for w in g) for g in a["must"]):
            problems.append(f"参考答案自己都通不过评分：{a['q']}")  # 说明评分标准写错了
        for b in cases[i + 1:]:
            if similar(a["q"], b["q"]) > 0.5:
                where = "，而且分在了两份里" if split_of(a["q"]) != split_of(b["q"]) else ""
                problems.append(f"太相似{where}：{a['q']} / {b['q']}")
    return problems


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else QUESTIONS
    cases = json.loads(path.read_text(encoding="utf-8"))
    print(f"共 {len(cases)} 题")
    for name, n in Counter(c["doc"] or "（资料里没有答案）" for c in cases).most_common():
        print(f"  {n:>3}  {name}")
    print("划分：", dict(Counter(split_of(c["q"]) for c in cases)))
    for p in check(cases) or ["没有发现问题"]:
        print("  -", p)
