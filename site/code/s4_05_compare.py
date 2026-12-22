"""4-5 课：用 43 道题，比较几种检索方式的召回率。

python site/code/s4_05_compare.py            只测关键词检索，不需要 API Key
python site/code/s4_05_compare.py --vector   加上向量和混合检索，需要配置 EMBED_*
python site/code/s4_05_compare.py --rerank   再加上重排，每道题多一次模型调用
"""
import json
import sys
from pathlib import Path

from hybrid import Retriever, default_rerank, load_chunks

QUESTIONS = Path(__file__).parent / "data/qa/questions.json"


def recall(retriever: Retriever, cases: list[dict], k: int, **options) -> tuple[float, float, list[str]]:
    """返回（前 k 条里有正确文档的比例, 平均倒数排名, 没找到的问题）。"""
    hit, reciprocal, missed = 0, 0.0, []
    for case in cases:
        docs = [c.doc for c in retriever.search(case["q"], k=k, **options)]
        if case["doc"] in docs:
            hit += 1
            reciprocal += 1 / (docs.index(case["doc"]) + 1)
        else:
            missed.append(case["q"])
    return hit / len(cases), reciprocal / len(cases), missed


if __name__ == "__main__":
    use_vector = "--vector" in sys.argv or "--rerank" in sys.argv
    cases = [c for c in json.loads(QUESTIONS.read_text(encoding="utf-8")) if c["doc"]]
    chunks = load_chunks()
    retriever = Retriever(chunks) if use_vector else Retriever(chunks, embed=None)
    plans = {"关键词 BM25": {"mode": "bm25"}}
    if use_vector:
        plans |= {"向量": {"mode": "vector"}, "混合": {"mode": "hybrid"}}
    if "--rerank" in sys.argv:
        plans["混合 + 重排"] = {"mode": "hybrid", "rerank": default_rerank()}

    print(f"{len(chunks)} 块，{len(cases)} 道题")
    for name, options in plans.items():
        rows = {k: recall(retriever, cases, k, **options) for k in (1, 3)}
        print(f"\n{name}：第 1 条就对 {rows[1][0]:.0%}，前 3 条里有 {rows[3][0]:.0%}，平均倒数排名 {rows[3][1]:.2f}")
        for q in rows[3][2][:5]:
            print(f"    没找到：{q}")
