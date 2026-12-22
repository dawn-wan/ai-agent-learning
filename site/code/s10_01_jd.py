"""10-1 课：把收集到的岗位要求变成一张统计表。

把每个岗位的“要求”部分存成 practice/jd/公司1.txt 这样的文件，然后运行：
python site/code/s10_01_jd.py practice/jd
"""
import sys
from collections import defaultdict
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from jsonout import ask_json

SKILLS = ["Python", "Java", "提示词与上下文", "工具调用与 Agent", "RAG 与检索", "Agent 框架", "MCP", "评测", "可观测性",
          "部署与运维", "安全与权限", "模型微调", "机器学习基础", "前端", "业务理解与沟通"]


class Requirement(BaseModel):
    skill: Literal[tuple(SKILLS)]
    must: bool  # 必须，还是加分项
    quote: str  # 原文，用来核对


class Job(BaseModel):
    requirements: list[Requirement]


def analyze(text: str) -> list[Requirement]:
    job = ask_json("从岗位要求里提取技能。quote 必须逐字摘自原文。没有提到的技能不要写。“优先”“加分”算 must=false。",
                   f"<岗位>\n{text}\n</岗位>", Job)
    flat = "".join(text.split())
    return [r for r in job.requirements if r.quote and "".join(r.quote.split()) in flat]  # 去掉编造的


def table(jobs: list[list[Requirement]]) -> str:
    must, plus = defaultdict(set), defaultdict(set)
    for i, job in enumerate(jobs):
        for r in job:
            (must if r.must else plus)[r.skill].add(i)
    order = sorted(SKILLS, key=lambda s: (-len(must[s]), -len(plus[s])))
    lines = ["| 技能 | 必须 | 加分 | 我的证据（自己填） |", "|---|---|---|---|"]
    return "\n".join(lines + [f"| {s} | {len(must[s])}/{len(jobs)} | {len(plus[s] - must[s])}/{len(jobs)} | |"
                              for s in order if must[s] or plus[s]])


if __name__ == "__main__":
    files = sorted(Path(sys.argv[1]).glob("*.txt")) if len(sys.argv) > 1 else []
    if not files:
        raise SystemExit("用法：python site/code/s10_01_jd.py 存放岗位要求的目录")
    print(table([analyze(f.read_text(encoding="utf-8")) for f in files]))
