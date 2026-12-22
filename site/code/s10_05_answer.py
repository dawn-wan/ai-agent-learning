"""10-5 课现场编码的参考答案。运行：python site/code/s10_05_answer.py"""
import json

import s10_05_exercise as exercise


def run_agent(client, model, question, tools, schemas, max_steps=5):
    messages = [{"role": "user", "content": question}]
    for _ in range(max_steps):
        reply = client.chat.completions.create(model=model, messages=messages, tools=schemas).choices[0].message
        messages.append(reply.model_dump(exclude_none=True))
        if not reply.tool_calls:
            return reply.content
        for call in reply.tool_calls:
            func = tools.get(call.function.name)
            try:
                result = func(**json.loads(call.function.arguments)) if func else f"错误：没有工具 {call.function.name}"
            except Exception as e:  # 参数错误和工具内部的异常都交给模型处理
                result = f"错误：{type(e).__name__}：{e}"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False, default=str)})
    return "没有完成"


if __name__ == "__main__":
    exercise.run_agent = run_agent
    exercise.check()
