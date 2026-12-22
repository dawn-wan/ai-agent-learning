"""粗略估算 token 数。准确的数字以接口返回的 usage 为准，这里只用来提前做判断。"""
import json


def estimate(text: str) -> int:
    """经验值：一个汉字约 1 个 token（偏保守），其他字符约 4 个合 1 个 token。"""
    wide = sum(1 for ch in text if ord(ch) > 0x2E80)
    return wide + (len(text) - wide + 3) // 4


def of_message(m: dict) -> int:
    calls = json.dumps(m["tool_calls"], ensure_ascii=False) if m.get("tool_calls") else ""
    return 4 + estimate(m.get("content") or "") + estimate(calls)


def of_messages(messages: list[dict]) -> int:
    return sum(map(of_message, messages))
