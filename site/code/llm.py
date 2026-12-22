"""所有课程共用的小工具：读取 .env，创建大模型客户端。

想换厂商时只改 .env，课程代码不用动。
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

# 从本文件所在目录开始逐级往上找 .env，所以放在项目根目录就能找到
load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value or "在这里填" in value:
        raise SystemExit(f"缺少配置 {name}，请检查项目根目录的 .env 文件（参考 .env.example）")
    return value


MODEL = _require("LLM_MODEL")
client = OpenAI(
    base_url=_require("LLM_BASE_URL"),
    api_key=_require("LLM_API_KEY"),
)

# 可选：每次请求都附带的厂商专用参数，写成 JSON 放在 .env 的 LLM_EXTRA 里，第 2-1 课会讲
EXTRA: dict = json.loads(os.getenv("LLM_EXTRA") or "{}")
