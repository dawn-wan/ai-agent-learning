"""1-3 课：证明模型没有记忆，再用“把历史传回去”解决。"""
from llm import MODEL, client


def ask(messages):
    response = client.chat.completions.create(model=MODEL, messages=messages)
    return response.choices[0].message.content


print("【两次独立的请求】")
ask([{"role": "user", "content": "我叫小林，我对花生过敏。"}])
print(ask([{"role": "user", "content": "我叫什么？对什么过敏？"}]))

print("\n【把前面的对话一起传过去】")
history = [{"role": "user", "content": "我叫小林，我对花生过敏。"}]
history.append({"role": "assistant", "content": ask(history)})
history.append({"role": "user", "content": "我叫什么？对什么过敏？"})
print(ask(history))
