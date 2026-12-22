"""7-3 课：先考一考评委，再相信它的分数。

python site/code/s7_03_calibrate.py --rules   只测关键词规则，不需要 API Key
python site/code/s7_03_calibrate.py           再测模型评委，共 50 次调用
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from stats import kappa

QA = Path(__file__).parent / "data/qa"


def report(name: str, truth: list[bool], guess: list[bool], records: list[dict]) -> None:
    caught = sum(not t and not g for t, g in zip(truth, guess))
    bad, flagged = truth.count(False), guess.count(False)
    print(f"\n【{name}】一致 {sum(t == g for t, g in zip(truth, guess))}/{len(truth)}，kappa {kappa(truth, guess):.2f}")
    print(f"  {bad} 个错误回答里抓到 {caught} 个；它判错的 {flagged} 个里，有 {flagged - caught} 个是冤枉的")
    for t, g, r in zip(truth, guess, records):
        if t != g:
            print(f"  {'漏掉' if g else '冤枉'}：{r['question']} → {r['answer']}")


if __name__ == "__main__":
    records = json.loads((QA / "records.json").read_text(encoding="utf-8"))
    labels = json.loads((QA / "records_labels.json").read_text(encoding="utf-8"))
    truth = [labels[str(r["id"])]["correct"] for r in records]

    must = {c["q"]: c["must"] for c in json.loads((QA / "questions.json").read_text(encoding="utf-8"))}
    rules = [all(any(w.lower() in r["answer"].lower() for w in g) for g in must[r["question"]]) for r in records]
    report("关键词规则", truth, rules, records)

    if "--rules" not in sys.argv:
        from judge import judge
        with ThreadPoolExecutor(4) as pool:
            verdicts = list(pool.map(lambda r: judge(r["question"], r["reference"], r["answer"]), records))
        report("模型评委", truth, [v.correct for v in verdicts], records)
