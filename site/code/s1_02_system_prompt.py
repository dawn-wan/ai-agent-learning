"""1-2 课：同一个问题，换三种 system 提示词，看回答差多少。"""
from llm import MODEL, client

QUESTION = "线上接口突然变慢了，怎么办？"
ROLES = {
    "不设定": None,
    "值班专家": "你是资深后端值班工程师。只给出前三步排查动作，每步一行，不解释。",
    "先问清楚": "你是技术支持。信息不足时不要猜，先反问用户最关键的两个问题。",
}

for name, system in ROLES.items():
    messages = [{"role": "user", "content": QUESTION}]
    if system:
        messages.insert(0, {"role": "system", "content": system})
    response = client.chat.completions.create(model=MODEL, messages=messages)
    print(f"\n===== {name} =====")
    print(response.choices[0].message.content)
