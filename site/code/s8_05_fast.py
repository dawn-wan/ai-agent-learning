"""8-5 课：先测量，再优化。用 10 道题比较三种做法的费用和用时。

需要在 .env 里设置 LLM_SMALL_MODEL（便宜的模型）。运行：python site/code/s8_05_fast.py
"""
import json
import os
import time
from collections import Counter
from pathlib import Path

import llm
from citations import answer_with_sources
from fast import AnswerCache, cascade
from hybrid import Retriever, load_chunks
from s4_08_qa import contains_all

SMALL = os.getenv("LLM_SMALL_MODEL", llm.MODEL)


def measure(name: str, cases: list[dict], answer) -> None:
    used, seconds, good = Counter(), [], 0
    for case in cases:
        start = time.monotonic()
        result = answer(case["q"], lambda model: lambda u: used.update({f"{model} 输入": u.prompt_tokens, f"{model} 输出": u.completion_tokens}))
        seconds.append(time.monotonic() - start)
        good += not result.refused and contains_all(result.text, case["must"])
    seconds.sort()
    print(f"\n{name}：答对 {good}/{len(cases)}，用时中位数 {seconds[len(seconds) // 2]:.1f} 秒，最慢 {seconds[-1]:.1f} 秒\n  {dict(used)}")


if __name__ == "__main__":
    cases = [c for c in json.loads((Path(__file__).parent / "data/qa/questions.json").read_text(encoding="utf-8")) if c["doc"]][::4][:10]
    retriever = Retriever(load_chunks(), embed=None)
    cache = AnswerCache()

    def ask(q, usage, model):
        return answer_with_sources(q, retriever.search(q, k=4), on_usage=usage(model), model=model)

    def small_first(q, usage):
        # 小模型答不上来，或者引文核对不通过，再交给大模型
        result, _ = cascade([lambda: ask(q, usage, SMALL), lambda: ask(q, usage, llm.MODEL)],
                            good_enough=lambda r: not r.refused and not r.problems)
        return result

    def cached(q, usage):
        hit = cache.get(q, {"docs": "v1", "visibility": "public"})
        if hit is None:
            hit = small_first(q, usage)
            cache.put(q, {"docs": "v1", "visibility": "public"}, hit)
        return hit

    measure("只用大模型", cases, lambda q, usage: ask(q, usage, llm.MODEL))
    measure("小模型优先", cases, small_first)
    measure("加上缓存，每题问两遍", cases + cases, cached)
