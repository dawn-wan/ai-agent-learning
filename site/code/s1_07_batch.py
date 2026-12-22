"""1-7 课：并发处理一批任务，限制同时进行的数量，单条失败不影响其他。"""
import asyncio
import os
import time

from openai import APIError, AsyncOpenAI

from ledger import Ledger
from llm import MODEL

client = AsyncOpenAI(
    base_url=os.environ["LLM_BASE_URL"],
    api_key=os.environ["LLM_API_KEY"],
    timeout=60,      # 默认是 10 分钟，对这种小任务太久
    max_retries=3,   # 默认 2 次。SDK 内部已经做了退避重试，不用自己写
)
TEXTS = [f"第 {i} 条评论：{t}" for i, t in enumerate(
    ["很好用", "太慢了", "一般般", "客服很耐心", "再也不买了", "性价比高", "包装破了", "会回购"], 1)]


async def classify(text: str, gate: asyncio.Semaphore, ledger: Ledger) -> str:
    async with gate:  # ≈ Java 的 Semaphore，拿不到名额就在这里等
        response = await client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": f"判断情绪，只回答 正面、负面 或 中性。\n{text}"}],
        )
    ledger.record("情绪分类", response.usage)
    return response.choices[0].message.content.strip()


async def main():
    ledger, gate = Ledger(), asyncio.Semaphore(4)
    start = time.perf_counter()
    results = await asyncio.gather(
        *(classify(t, gate, ledger) for t in TEXTS), return_exceptions=True
    )
    for text, result in zip(TEXTS, results):
        if isinstance(result, APIError):
            print(f"✗ {text}：{type(result).__name__}")
        elif isinstance(result, BaseException):
            raise result  # 不是接口错误，说明代码有 bug，不能悄悄吞掉
        else:
            print(f"✓ {text}：{result}")
    print(f"用时 {time.perf_counter() - start:.1f} 秒，{ledger}")


asyncio.run(main())
