"""7-6 课项目参考实现：评测日志助手，比较两个模型，写出报告。

python site/code/s7_06_eval_report.py 模型A 模型B          每题跑 2 次
python site/code/s7_06_eval_report.py 模型A --min 0.8      通过率低于 80% 时退出码为 1，给 CI 用
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import llm
from ledger import PRICE_IN, PRICE_OUT
from mini_agent import Agent, Limits
from s2_08_log_agent import SHOP, SYSTEM, list_code, passed, read_code, read_log, search_logs
from stats import sign_test, wilson
from trajectory import Expect, check_process

EXPECT = Expect(must_call=["search_logs", "read_code"], before=[("search_logs", "read_code")])


@dataclass
class Row:
    question: str
    ok: bool
    problems: list[str]
    steps: int
    tokens: int
    cost: float
    seconds: float
    text: str


def run_case(model: str, case: dict) -> Row:
    agent = Agent(SYSTEM, [search_logs, read_log, list_code, read_code], client=llm.client, model=model,
                  extra=llm.EXTRA, limits=Limits(steps=12))
    start = time.monotonic()
    try:
        r = agent.run(case["question"])
    except Exception as e:  # 一道题出错，不应该让整次评测作废；但也不能忽略，要算作失败
        return Row(case["question"], False, [f"异常：{type(e).__name__}"], 0, 0, 0, time.monotonic() - start, str(e)[:200])
    cost = (r.input_tokens * PRICE_IN + r.output_tokens * PRICE_OUT) / 1e6
    return Row(case["question"], passed(r.text, case["must"]), check_process(r, EXPECT), r.steps,
               r.input_tokens + r.output_tokens, cost, time.monotonic() - start, r.text)


def summary(model: str, rows: list[Row]) -> str:
    n, good = len(rows), sum(r.ok for r in rows)
    low, high = wilson(good, n)
    seconds = sorted(r.seconds for r in rows)
    return (f"| {model} | {good}/{n}（{good / n:.0%}） | {low:.0%} – {high:.0%} | {sum(not r.problems for r in rows)}/{n} "
            f"| {sum(r.steps for r in rows) / n:.1f} | {sum(r.tokens for r in rows) // n} "
            f"| {sum(r.cost for r in rows) / n:.4f} | {seconds[n // 2]:.0f} / {seconds[min(n - 1, int(n * 0.95))]:.0f} |")


def write_report(results: dict[str, list[Row]]) -> str:
    lines = [f"# 日志助手评测报告\n\n日期：{time.strftime('%Y-%m-%d')}，每个模型 {len(next(iter(results.values())))} 次运行\n",
             "| 模型 | 结果正确 | 95% 区间 | 过程合格 | 平均步数 | 平均 token | 平均费用 | 用时 中位/95 分位（秒） |",
             "|---|---|---|---|---|---|---|---|"]
    lines += [summary(m, rows) for m, rows in results.items()]
    if len(results) == 2:
        a, b = results.values()
        p = sign_test([r.ok for r in a], [r.ok for r in b])
        lines.append(f"\n两个模型的差距：p = {p:.2f}，" + ("可以认为确实有差别" if p < 0.05 else "**还不能说谁更好**，题目太少或者差距太小"))
    for model, rows in results.items():
        lines.append(f"\n## {model} 的失败案例\n")
        failed = [r for r in rows if not r.ok or r.problems]
        lines += [f"- {r.question}\n  - 结果{'正确' if r.ok else '错误'}，过程问题：{'；'.join(r.problems) or '无'}\n"
                  f"  - 回答：{' '.join(r.text.split())[:150]}" for r in failed] or ["没有"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("models", nargs="*", default=[llm.MODEL])
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--min", type=float, default=0, help="最低通过率")
    args = p.parse_args()
    cases = json.loads((SHOP / "cases.json").read_text(encoding="utf-8")) * args.runs
    results = {}
    for model in args.models:
        with ThreadPoolExecutor(4) as pool:
            results[model] = list(pool.map(lambda c: run_case(model, c), cases))
    report = write_report(results)
    Path("eval_report.md").write_text(report, encoding="utf-8")
    print(report)
    if any(sum(r.ok for r in rows) / len(rows) < args.min for rows in results.values()):
        raise SystemExit(f"通过率低于 {args.min:.0%}")
