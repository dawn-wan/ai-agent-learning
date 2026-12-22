"""让任意一家模型返回可靠的结构化数据：说明格式、解析、校验、带着错误重试。"""
import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from llm import MODEL, client

T = TypeVar("T", bound=BaseModel)


class BadOutput(Exception):
    """重试之后仍然拿不到合格的结果。"""


def extract_json(text: str) -> str:
    """去掉模型爱加的 ```json 代码块，以及前后的客套话。"""
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced[1]
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if start != -1 and end > start else text


def ask_json(system: str, user: str, schema: type[T], retries: int = 2, on_usage=None, model: str | None = None) -> T:
    rules = (
        f"{system}\n\n只输出一个 JSON 对象，不要解释。必须符合这个 JSON Schema：\n"
        f"{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
    )
    messages = [{"role": "system", "content": rules}, {"role": "user", "content": user}]
    error = ""
    for _ in range(retries + 1):
        response = client.chat.completions.create(model=model or MODEL, messages=messages)
        if on_usage:
            on_usage(response.usage)
        choice = response.choices[0]
        text = choice.message.content or ""
        if choice.finish_reason == "length":
            raise BadOutput("输出被截断，请缩短输入或拆分任务")  # 原样重试多半还会截断
        try:
            return schema.model_validate_json(extract_json(text))
        except ValidationError as e:
            # 只告诉模型哪里错了，它通常能自己改对
            error = "; ".join(f"{'.'.join(map(str, d['loc'])) or '整体'}: {d['msg']}" for d in e.errors())
            messages += [
                {"role": "assistant", "content": text or "（空）"},
                {"role": "user", "content": f"结果不符合要求：{error}。请重新输出完整的 JSON。"},
            ]
    raise BadOutput(error)
