"""1-2 课：第一次调用大模型，并看清返回了什么。"""
from llm import MODEL, client

response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "你是一位有耐心的老师，回答不超过 80 个字。"},
        {"role": "user", "content": "用一个生活里的例子解释什么是接口。"},
    ],
)

choice = response.choices[0]
print("回答：", choice.message.content)
print("结束原因：", choice.finish_reason)

usage = response.usage
print(f"输入 {usage.prompt_tokens} token，输出 {usage.completion_tokens} token")

# 填你所用模型的官网价格，单位是“每一百万 token 多少钱”。下面只是示例数字
PRICE_IN, PRICE_OUT = 0.10, 0.50
cost = (usage.prompt_tokens * PRICE_IN + usage.completion_tokens * PRICE_OUT) / 1_000_000
print(f"这次花费约 {cost:.6f}，同样的请求调用一万次约 {cost * 10_000:.2f}")
