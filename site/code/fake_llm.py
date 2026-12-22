"""假的大模型：按剧本回复。用来测试 Agent 的逻辑，不花钱、结果固定。"""
import copy
import json
from types import SimpleNamespace

from openai.types.chat import ChatCompletion


class FakeLLM:
    """剧本的每一项对应一次请求：字符串是最终回答；列表是要调用的工具，如 [("add", {"a": 1})]。"""

    def __init__(self, *script):
        self.script = list(script)
        self.requests = []  # 记下收到的每个请求，方便断言
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(copy.deepcopy(request))
        step = self.script.pop(0)
        message = {"role": "assistant", "content": step if isinstance(step, str) else None}
        if not isinstance(step, str):
            message["tool_calls"] = [
                {"id": f"call_{len(self.requests)}_{i}", "type": "function",
                 "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}
                for i, (name, args) in enumerate(step)]
        return ChatCompletion.model_validate({
            "id": "fake", "object": "chat.completion", "created": 0, "model": "fake",
            "choices": [{"index": 0, "message": message,
                         "finish_reason": "stop" if isinstance(step, str) else "tool_calls"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}})
