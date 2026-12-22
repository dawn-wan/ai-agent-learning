"""3-1 课：把一句关键信息藏在大量无关内容里，看模型能不能找到。会消耗几万 token。"""
import random

from llm import MODEL, client

rng = random.Random(7)
FILLER = [f"第 {i} 条：{rng.choice('甲乙丙丁')}组在 {rng.randint(1, 12)} 月处理了 {rng.randint(10, 99)} 张工单。" for i in range(600)]
FACTS = ["仓库备用钥匙放在前台左边第二个抽屉。", "从下个月起，备用钥匙改由行政部小周保管。"]  # 两条信息要合起来看

for name, positions in {"没有干扰": None, "都在开头": (5, 6), "一头一尾": (5, 595), "都在中间": (300, 310)}.items():
    lines = [] if positions is None else FILLER[:]
    if positions is None:
        lines = FACTS
    else:
        for p, fact in zip(positions, FACTS):
            lines.insert(p, fact)
    response = client.chat.completions.create(model=MODEL, messages=[{
        "role": "user",
        "content": "<资料>\n" + "\n".join(lines) + "\n</资料>\n下个月要用仓库备用钥匙，应该找谁？一句话回答。"}])
    print(f"{name}（输入 {response.usage.prompt_tokens} token）：{response.choices[0].message.content}")
