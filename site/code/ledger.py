"""账本：每次调用记一行，随时知道钱花在哪里。"""
import json
import os
import time
from pathlib import Path

import llm  # noqa: F401  导入时会读取 .env

PRICE_IN = float(os.getenv("LLM_PRICE_IN") or 0)  # 每一百万 token 的价格
PRICE_OUT = float(os.getenv("LLM_PRICE_OUT") or 0)


class Ledger:
    def __init__(self, path: str = "usage.jsonl"):
        self.path = Path(path)
        self.calls = self.input = self.output = 0

    @property
    def cost(self) -> float:
        return (self.input * PRICE_IN + self.output * PRICE_OUT) / 1_000_000

    def record(self, label: str, usage) -> None:
        self.calls += 1
        self.input += usage.prompt_tokens
        self.output += usage.completion_tokens
        line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "label": label, "model": llm.MODEL,
                "input": usage.prompt_tokens, "output": usage.completion_tokens}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    def __str__(self) -> str:
        money = f"，约 {self.cost:.4f}" if PRICE_IN or PRICE_OUT else "（未配置单价）"
        return f"调用 {self.calls} 次，输入 {self.input}，输出 {self.output} token{money}"
