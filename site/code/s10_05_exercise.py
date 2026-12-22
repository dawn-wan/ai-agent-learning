"""10-5 课现场编码：25 分钟内写出 run_agent，不看以前的代码。运行本文件自动检查。"""
import json

from fake_llm import FakeLLM


def run_agent(client, model: str, question: str, tools: dict, schemas: list, max_steps: int = 5) -> str:
    """tools 是 {工具名: Python 函数}，schemas 是发给模型的工具说明。

    要求：
    1. 模型不再要求调用工具时，返回它的文字
    2. 一次可能要求调用多个工具，每个都要有对应的结果
    3. 工具不存在、参数不是合法 JSON、工具抛出异常时，都不能崩溃，要把错误告诉模型
    4. 超过 max_steps 次请求后，返回 "没有完成"
    """
    raise NotImplementedError("在这里写")


def check() -> None:
    def add(a, b):
        return a + b

    llm = FakeLLM([("add", {"a": 1, "b": 2}), ("add", {"a": 3, "b": 4})], "结果是 3 和 7")
    assert run_agent(llm, "m", "算一下", {"add": add}, []) == "结果是 3 和 7", "应该返回最后的文字"
    history = llm.requests[1]["messages"]
    results = [m for m in history if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in results] == ["call_1_0", "call_1_1"], "每个工具调用都要有对应编号的结果"
    assert ["3" in results[0]["content"], "7" in results[1]["content"]] == [True, True], "结果内容不对"
    assert history[-3]["role"] == "assistant", "工具结果之前，要先放入模型要求调用工具的那条消息"
    json.dumps(history)  # 消息必须能转成 JSON

    llm = FakeLLM([("nope", {}), ("add", "{坏的"), ("add", {"a": 1})], "好")
    assert run_agent(llm, "m", "x", {"add": add}, []) == "好", "出错之后应该继续"
    assert sum(m["role"] == "tool" for m in llm.requests[1]["messages"]) == 3, "出错的调用也要有结果"

    llm = FakeLLM(*[[("add", {"a": 1, "b": 1})]] * 9)
    assert run_agent(llm, "m", "x", {"add": add}, [], max_steps=3) == "没有完成", "应该有步数上限"
    assert len(llm.requests) == 3, "请求次数不能超过 max_steps"
    print("全部通过")


if __name__ == "__main__":
    check()
