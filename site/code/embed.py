"""把文字变成向量。配置在 .env 的 EMBED_* 里，和聊天模型分开。"""
import os
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
EMBED_MODEL = os.getenv("EMBED_MODEL", "")
BATCH = 10  # 有的厂商一次最多接受 10 条


@cache
def _client() -> OpenAI:
    missing = [k for k in ("EMBED_BASE_URL", "EMBED_API_KEY", "EMBED_MODEL") if not os.getenv(k)]
    if missing:
        raise SystemExit(f"请先在 .env 里填写 {'、'.join(missing)}，参考 .env.example 末尾的说明")
    return OpenAI(base_url=os.environ["EMBED_BASE_URL"], api_key=os.environ["EMBED_API_KEY"], timeout=60)


def embed(texts: list[str]) -> list[list[float]]:
    """返回的顺序和传入的顺序一致。"""
    vectors = []
    for i in range(0, len(texts), BATCH):
        response = _client().embeddings.create(model=EMBED_MODEL, input=texts[i:i + BATCH])
        vectors += [d.embedding for d in sorted(response.data, key=lambda d: d.index)]
    return vectors
