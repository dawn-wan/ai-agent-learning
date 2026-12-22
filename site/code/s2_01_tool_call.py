"""2-1 课：不用任何封装，完整走一遍工具调用。"""
import json

from llm import EXTRA, MODEL, client


def get_stock(sku: str) -> dict:
    """真正干活的函数。真实项目里它会去查数据库。"""
    stock = {"KB-87": 0, "MS-02": 35}
    return {"sku": sku, "available": stock.get(sku)}


# 给模型看的“说明书”：有哪些工具、什么时候用、参数是什么
TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_stock",
        "description": "查询一个商品当前的可用库存。available 为 null 表示商品不存在。",
        "parameters": {
            "type": "object",
            "properties": {"sku": {"type": "string", "description": "商品编码，例如 KB-87"}},
            "required": ["sku"],
        },
    },
}]

messages = [{"role": "user", "content": "鼠标 MS-02 还有货吗？"}]

# 第一次请求：模型决定要不要用工具
reply = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, **EXTRA).choices[0]
print("第一次的结束原因：", reply.finish_reason)
if not reply.message.tool_calls:
    raise SystemExit(f"模型没有调用工具，直接回答了：{reply.message.content}")

# 模型的这条消息要整条存回历史，不能只存文字：里面有 tool_calls，有的厂商还带着必须传回的思考内容
messages.append(reply.message.model_dump(exclude_none=True))

for call in reply.message.tool_calls:
    print(f"模型想调用 {call.function.name}，参数（一段 JSON 文本）：{call.function.arguments}")
    result = get_stock(**json.loads(call.function.arguments))  # 执行的是我们自己的代码
    messages.append({
        "role": "tool",
        "tool_call_id": call.id,  # 说明这是对哪一次调用的回应
        "content": json.dumps(result, ensure_ascii=False),
    })

# 第二次请求：模型看到结果，组织成人话
reply = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, **EXTRA).choices[0]
print("最终回答：", reply.message.content)

print("\n完整的消息列表：")
for m in messages:
    print(json.dumps(m, ensure_ascii=False)[:300])
