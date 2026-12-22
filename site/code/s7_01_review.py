"""7-1 课：亲手看 50 条问答记录，给每条打标签。不需要 API Key。

python site/code/s7_01_review.py            逐条查看并打标签，随时可以输入 q 退出，下次接着来
python site/code/s7_01_review.py --summary  统计你发现的问题类型
python site/code/s7_01_review.py --answer   和参考标签对比
"""
import json
import sys
from collections import Counter
from pathlib import Path

QA = Path(__file__).parent / "data/qa"
MINE = Path("my_labels.json")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def review(records: list[dict], mine: dict) -> None:
    for r in records:
        if str(r["id"]) in mine:
            continue
        print(f"\n[{r['id']}/{len(records)}] 问：{r['question']}\n  回答：{r['answer']}\n  参考：{r['reference']}")
        text = input("  正确直接按回车；有问题就用几个字描述（q 退出）：").strip()
        if text == "q":
            return
        mine[str(r["id"])] = {"correct": not text, "problem": text}
        MINE.write_text(json.dumps(mine, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    records = json.loads((QA / "records.json").read_text(encoding="utf-8"))
    mine = load(MINE)
    if "--summary" in sys.argv:
        bad = [v["problem"] for v in mine.values() if not v["correct"]]
        print(f"看了 {len(mine)} 条，有问题的 {len(bad)} 条")
        for problem, n in Counter(bad).most_common():
            print(f"  {n:>3}  {problem}")
    elif "--answer" in sys.argv:
        truth = load(QA / "records_labels.json")
        diff = [r for r in records if str(r["id"]) in mine and mine[str(r["id"])]["correct"] != truth[str(r["id"])]["correct"]]
        print(f"和参考标签不一致的有 {len(diff)} 条（不一定是你错了，想想分歧在哪里）")
        for r in diff:
            t = truth[str(r["id"])]
            print(f"  [{r['id']}] {r['question']}\n      回答：{r['answer']}\n      参考标签：{'正确' if t['correct'] else t['problem']}")
        print("\n参考标签里的问题类型：", dict(Counter(t["problem"] for t in truth.values() if not t["correct"])))
    else:
        review(records, mine)
