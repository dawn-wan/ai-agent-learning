"""1-6 课：用厂商自带的结构化输出。不是每家、每个模型都支持，报 400 就用 jsonout.py。"""
from typing import Literal

from openai import BadRequestError
from pydantic import BaseModel, ConfigDict

from llm import MODEL, client


class Mood(BaseModel):
    model_config = ConfigDict(extra="forbid")  # 严格模式要求 additionalProperties 为 false
    mood: Literal["满意", "一般", "不满"]
    reason: str


try:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "判断用户情绪，用 JSON 输出 mood 和 reason。"},
            {"role": "user", "content": "东西不错，就是快递慢了点"},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "mood", "strict": True, "schema": Mood.model_json_schema()},
        },
    )
except BadRequestError as e:
    raise SystemExit(f"{MODEL} 不支持这种写法：{e}")

# 就算用了严格模式也要校验：被截断或被拒绝时，内容仍可能不完整
print(Mood.model_validate_json(response.choices[0].message.content))
