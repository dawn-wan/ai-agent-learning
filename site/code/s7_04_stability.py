"""7-4 课：同一道题跑多次，看结果和过程是否稳定。

python site/code/s7_04_stability.py 3      前 3 道考题，每题跑 5 次
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from s2_08_log_agent import SHOP, make_agent, passed
from stats import wilson
from trajectory import Expect, check_process, repeated_calls

RUNS = 5
EXPECT = Expect(must_call=["search_logs", "read_code"], before=[("search_logs", "read_code")], max_steps=10)

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    cases = json.loads((SHOP / "cases.json").read_text(encoding="utf-8"))[:count]
    total = both = 0
    for case in cases:
        with ThreadPoolExecutor(RUNS) as pool:
            results = list(pool.map(lambda _: make_agent(verbose=False).run(case["question"]), range(RUNS)))
        right = [passed(r.text, case["must"]) for r in results]
        problems = [check_process(r, EXPECT) for r in results]
        good = sum(ok and not p for ok, p in zip(right, problems))
        total, both = total + RUNS, both + good
        print(f"\n{case['question']}\n  结果正确 {sum(right)}/{RUNS}，过程合格 {sum(not p for p in problems)}/{RUNS}，两者都满足 {good}/{RUNS}")
        print(f"  步数 {[r.steps for r in results]}，重复调用 {[repeated_calls(r) for r in results]}")
        for p in sorted({x for ps in problems for x in ps}):
            print(f"  过程问题：{p}")
    low, high = wilson(both, total)
    print(f"\n合计 {both}/{total} = {both / total:.0%}，真实水平大概率在 {low:.0%} 到 {high:.0%} 之间")
