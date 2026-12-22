"""1-2 课练习的参考答案：报错翻译器。

运行：python site/code/s1_02_answer.py "java.lang.NullPointerException at OrderService.java:42"
"""
import sys

from llm import MODEL, client

SYSTEM = """你是 Java 技术支持。用户会给你一段异常信息。
请用两句话以内说明最可能的原因，再另起一行给出一条修改建议。
如果信息不足以判断，直接说明还需要什么信息，不要猜。"""

if len(sys.argv) < 2:
    raise SystemExit('用法：python s1_02_answer.py "异常信息"')

response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": sys.argv[1]},
    ],
)
choice = response.choices[0]
print(choice.message.content)

if choice.finish_reason != "stop":
    print(f"警告：回答可能不完整（{choice.finish_reason}）")
print(f"输入 {response.usage.prompt_tokens} token，输出 {response.usage.completion_tokens} token")
