"""2-5 课：给循环装上保险丝，并且体面地收尾。"""
from llm import EXTRA, MODEL, client
from s2_05_answer import LoopGuard
from toolkit import execute, tool


@tool
def search_docs(keyword: str) -> str:
    """在内部文档里搜索关键词。"""
    return "没有找到相关内容"  # 故意永远搜不到，逼 Agent 陷入循环


FINISH = "（系统提示：{reason}，不能再使用工具了。请根据已有信息直接回答：查到了什么、没查到什么、建议用户下一步怎么做。）"


def run(question: str, tools: list, guard: LoopGuard) -> str:
    by_name = {t.name: t for t in tools}
    schemas = [t.schema() for t in tools]
    messages = [{"role": "user", "content": question}]
    while True:
        reason = guard.check()
        if reason:  # 触发上限：再给模型一次机会，用已有信息收尾
            messages.append({"role": "user", "content": FINISH.format(reason=reason)})
        response = client.chat.completions.create(model=MODEL, messages=messages, tools=schemas, **EXTRA)
        guard.add_step(response.usage.total_tokens)
        message = response.choices[0].message
        if reason or not message.tool_calls:
            return message.content or f"（{reason}，没有得出结论）"

        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            if guard.is_repeat(call.function.name, call.function.arguments):
                result = "错误：你已经用同样的参数调用过多次，结果不会变。请换个办法，或者告诉用户查不到。"
            else:
                result = execute(by_name, call.function.name, call.function.arguments)
            print(f"  [{guard.steps}] {call.function.name}({call.function.arguments}) → {result[:60]}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})


if __name__ == "__main__":
    print(run("在文档里找到报销打车费的上限，换不同的关键词多试几次", [search_docs], LoopGuard(max_steps=5, max_tokens=20_000)))
