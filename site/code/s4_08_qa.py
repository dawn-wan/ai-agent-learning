"""4-8 课项目参考实现：技术文档问答。

python site/code/s4_08_qa.py "怎么避免重复处理？"
python site/code/s4_08_qa.py --eval                      跑完整的 50 题
python site/code/s4_08_qa.py --docs 文件夹 "你的问题"      换成你自己的 Markdown 文档
加上 --vector 使用混合检索（需要 EMBED_*）
"""
import argparse
import json
from pathlib import Path

from citations import answer_with_sources
from hybrid import DOCS, Retriever, load_chunks
from ledger import Ledger

QUESTIONS = Path(__file__).parent / "data/qa/questions.json"


def contains_all(text: str, must: list[list[str]]) -> bool:
    return all(any(w.lower() in text.lower() for w in group) for group in must)


def evaluate(retriever: Retriever, cases: list[dict], ledger: Ledger) -> dict:
    """检索和回答分开打分，才知道该改哪一边。"""
    n = {"检索正确": 0, "回答正确": 0, "资料找到却答错": 0, "没有答案时拒绝": 0, "不该拒绝却拒绝": 0, "引文有误": 0}
    answerable = sum(c["doc"] is not None for c in cases)
    for case in cases:
        found = retriever.search(case["q"], k=4)
        result = answer_with_sources(case["q"], found, on_usage=lambda u: ledger.record("qa", u))
        n["引文有误"] += bool(result.problems)
        if case["doc"] is None:
            n["没有答案时拒绝"] += result.refused
            if not result.refused:
                print(f"✗ 编造：{case['q']}\n    {result.text[:120]}")
            continue
        hit = case["doc"] in [c.doc for c in found]
        ok = not result.refused and contains_all(result.text, case["must"])
        n["检索正确"] += hit
        n["回答正确"] += ok
        n["不该拒绝却拒绝"] += result.refused
        n["资料找到却答错"] += hit and not ok
        if not ok:
            print(f"✗ {'资料没找到' if not hit else '找到了但答错'}：{case['q']}\n    {result.text[:120]}")
    totals = {"没有答案时拒绝": len(cases) - answerable, "引文有误": len(cases)}
    print()
    for name, value in n.items():
        total = totals.get(name, answerable)
        print(f"{name}：{value}/{total}（{value / max(1, total):.0%}）")
    print(ledger)
    return n


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("question", nargs="?")
    p.add_argument("--eval", action="store_true")
    p.add_argument("--docs", type=Path, default=DOCS)
    p.add_argument("--vector", action="store_true")
    args = p.parse_args()
    chunks = load_chunks(args.docs)
    if args.docs != DOCS:  # 你自己的文档没有标注 visibility，这里统一当作公开
        for c in chunks:
            c.visibility = "public"
    retriever = Retriever(chunks) if args.vector else Retriever(chunks, embed=None)
    if args.eval:
        evaluate(retriever, json.loads(QUESTIONS.read_text(encoding="utf-8")), Ledger())
    elif args.question:
        result = answer_with_sources(args.question, retriever.search(args.question, k=4))
        print(result.text, *[f"  [{i}] {s}" for i, s in enumerate(result.sources, 1)], sep="\n")
    else:
        p.print_help()
