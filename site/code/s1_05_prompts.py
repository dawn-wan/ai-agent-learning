"""1-5 课：同一个任务，比较两版提示词的正确率。"""
from llm import MODEL, client

# 工单内容和正确分类。真实项目里这份数据来自人工标注
CASES = [
    ("付款时一直转圈，扣了钱但订单还是未支付", "支付"),
    ("我想把收货地址改到公司", "订单"),
    ("App 一打开就闪退，重装也没用", "技术故障"),
    ("你们周末上班吗", "其他"),
    ("申请退款三天了还没到账", "支付"),
    ("快递显示签收了，可我没收到", "物流"),
    ("包裹在中转站停了五天", "物流"),
    ("登录时收不到验证码", "技术故障"),
    ("买错尺码了，想取消刚下的订单", "订单"),
    ("你们的客服态度真好，点个赞", "其他"),
]

PROMPT_V1 = "给工单分类。"

PROMPT_V2 = """你负责给电商客服工单分类，结果会被程序读取，用来分配处理小组。

分类只有五种：
- 支付：付款、扣款、退款到账
- 订单：下单、修改、取消订单
- 物流：运输、派送、签收
- 技术故障：App 或网站无法正常使用，包括登录
- 其他：不属于以上任何一种

规则：
- 只输出分类名称，不要标点，不要解释。
- 同时涉及多种时，选用户最着急解决的那一种。

示例：
工单：优惠券用不了，页面报错
技术故障
工单：退货寄回去了，钱什么时候退
支付"""


def accuracy(prompt: str) -> float:
    right = 0
    for text, expected in CASES:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"工单：{text}"},
            ],
        )
        answer = (response.choices[0].message.content or "").strip()
        ok = answer == expected
        right += ok
        if not ok:
            print(f"  ✗ {text}\n    期望 {expected}，得到 {answer[:40]!r}")
    return right / len(CASES)


if __name__ == "__main__":
    for name, prompt in [("第一版", PROMPT_V1), ("第二版", PROMPT_V2)]:
        print(f"\n{name}")
        print(f"  正确率 {accuracy(prompt):.0%}")
