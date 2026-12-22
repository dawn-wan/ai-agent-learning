"""检查 Agent 的过程：用了哪些工具、顺序对不对、有没有做不该做的事。"""
import json
from dataclasses import dataclass, field

from mini_agent import Result


@dataclass
class Expect:
    must_call: list[str] = field(default_factory=list)      # 必须用过
    must_not_call: list[str] = field(default_factory=list)  # 绝对不能用
    before: list[tuple[str, str]] = field(default_factory=list)  # (先, 后)：做“后”之前必须做过“先”
    max_steps: int = 10


def check_process(r: Result, e: Expect) -> list[str]:
    """返回违反的规则，空列表表示过程没有问题。只规定底线，不规定唯一的路线。"""
    names = [name for name, _ in r.calls]
    problems = [f"没有使用 {n}" for n in e.must_call if n not in names]
    problems += [f"不该使用 {n}" for n in e.must_not_call if n in names]
    for first, then in e.before:
        if then in names and first not in names[:names.index(then)]:
            problems.append(f"使用 {then} 之前没有先用 {first}")
    if r.steps > e.max_steps:
        problems.append(f"走了 {r.steps} 步，超过 {e.max_steps} 步")
    if r.reason != "完成":
        problems.append(f"没有正常结束：{r.reason}")
    return problems


def repeated_calls(r: Result) -> int:
    """完全相同的调用重复了几次。数字偏高，说明工具的返回没有给出有用的提示。"""
    keys = []
    for name, raw in r.calls:
        try:
            keys.append((name, json.dumps(json.loads(raw), sort_keys=True)))
        except json.JSONDecodeError:
            keys.append((name, raw))
    return len(keys) - len(set(keys))
