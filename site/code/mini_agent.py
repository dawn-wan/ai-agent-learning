"""迷你 Agent 框架：把 2-1 到 2-6 课的内容合在一起。后面的课程都基于它。"""
import json
import time
from dataclasses import dataclass, field
from typing import Callable

from toolkit import Tool, execute

FINISH = "（系统提示：{reason}，这次回答不能再使用工具了，下一个问题不受影响。请根据已有信息直接回答，并说明哪些还没有查清。）"
REPEATED = "错误：你已经用同样的参数调用过多次，结果不会变。请换个办法。"


@dataclass
class Limits:
    steps: int = 12
    tokens: int = 200_000
    seconds: float = 180
    same_call: int = 3
    tool_timeout: float = 30


@dataclass
class Result:
    text: str
    reason: str  # "完成"，或者触发了哪个上限
    messages: list[dict]
    steps: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    calls: list[tuple[str, str]] = field(default_factory=list)  # 实际发起过的工具调用


def deny_all(tool: Tool, raw_args: str) -> tuple[bool, str]:
    return False, "没有配置审批人"  # 默认拒绝：忘了配置时，宁可做不成也不要误操作


def print_event(kind: str, text: str) -> None:
    """默认的事件处理：打印轨迹。"""
    print(f"  {kind}：{text[:160]}")


class Agent:
    def __init__(self, system: str, tools: list[Tool] = (), *, client=None, model=None, extra=None,
                 limits: Limits | None = None, approve: Callable = deny_all,
                 on_event: Callable[[str, str], None] = lambda kind, text: None,
                 on_message: Callable[[dict], None] = lambda message: None,
                 prepare: Callable[[list[dict]], list[dict]] = lambda messages: messages):
        if client is None:  # 用到时才导入，这样测试时不需要 .env
            import llm
            client, model, extra = llm.client, model or llm.MODEL, llm.EXTRA if extra is None else extra
        self.system, self.client, self.model, self.extra = system, client, model, extra or {}
        self.tools = {t.name: t for t in tools}
        self.limits = limits or Limits()
        self.approve, self.on_event, self.on_message, self.prepare = approve, on_event, on_message, prepare

    def run(self, question: str, history: list[dict] = ()) -> Result:
        """history 是之前的消息（不含 system）。返回的 messages 可以作为下一次的 history。"""
        messages = [*history]

        def add(message: dict) -> None:
            messages.append(message)
            self.on_message(message)  # 每多一条就通知一次，第 3 阶段用它随时保存进度

        add({"role": "user", "content": question})
        r = Result("", "完成", messages)
        deadline = time.monotonic() + self.limits.seconds
        seen: dict[tuple[str, str], int] = {}
        while True:
            over = self._over(r, deadline)
            if over:
                add({"role": "user", "content": FINISH.format(reason=over)})
            message = self._ask(messages, r)
            if over or not message.tool_calls:
                r.text = message.content or ""
                r.reason = over or "完成"
                # 只存文字：收尾时模型若仍要求调用工具，留下没有结果的调用会让下一次请求报错
                last = message.model_dump(exclude_none=True)
                last.pop("tool_calls", None)
                last["content"] = r.text or "（没有得出结论）"
                add(last)
                self.on_event("回答", r.text)
                return r
            add(message.model_dump(exclude_none=True))
            for call in message.tool_calls:
                name, raw = call.function.name, call.function.arguments
                self.on_event("行动", f"{name}({raw})")
                result = self._act(name, raw, seen)
                r.calls.append((name, raw))
                self.on_event("观察", result)
                add({"role": "tool", "tool_call_id": call.id, "content": result})

    def _over(self, r: Result, deadline: float) -> str:
        if r.steps >= self.limits.steps:
            return f"已经走了 {r.steps} 步"
        if r.input_tokens + r.output_tokens >= self.limits.tokens:
            return "token 预算用完"
        if time.monotonic() >= deadline:
            return "时间用完"
        return ""

    def _ask(self, messages: list[dict], r: Result):
        params = {"tools": [t.schema() for t in self.tools.values()]} if self.tools else {}
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": self.system}, *self.prepare(messages)],
            **params, **self.extra)
        r.steps += 1
        r.input_tokens += response.usage.prompt_tokens
        r.output_tokens += response.usage.completion_tokens
        return response.choices[0].message

    def _act(self, name: str, raw: str, seen: dict) -> str:
        try:
            key = (name, json.dumps(json.loads(raw), sort_keys=True))
        except json.JSONDecodeError:
            key = (name, raw)
        seen[key] = seen.get(key, 0) + 1
        if seen[key] >= self.limits.same_call:
            return REPEATED
        t = self.tools.get(name)
        if t and t.risk != "read":
            ok, why = self.approve(t, raw)
            if not ok:
                return f"操作被拒绝，没有执行。理由：{why}"
        return execute(self.tools, name, raw, self.limits.tool_timeout)
