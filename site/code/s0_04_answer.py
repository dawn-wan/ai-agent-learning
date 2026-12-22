"""0-4 课练习的参考答案。"""
import json

TOOLS = {}


def tool(func):
    TOOLS[func.__name__] = func
    return func


def run_tool(name: str, raw_args: str) -> str:
    if name not in TOOLS:
        return f"没有这个工具：{name}，可用的有：{list(TOOLS)}"
    try:
        args = json.loads(raw_args)
    except json.JSONDecodeError as e:
        return f"参数不是合法的 JSON：{e.msg}"
    try:
        return str(TOOLS[name](**args))
    except TypeError as e:  # 少传、多传参数时 Python 抛 TypeError
        return f"参数不对：{e}"
    except Exception as e:
        return f"工具执行失败：{e}"


def chunks(text: str, size: int):
    for i in range(0, len(text), size):
        yield text[i:i + size]


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    @tool
    def add(a: int, b: int) -> int:
        return a + b

    assert TOOLS["add"] is add
    print("第 1 题通过")

    assert run_tool("add", '{"a": 1, "b": 2}') == "3"
    assert "没有这个工具" in run_tool("sub", "{}")
    assert "参数" in run_tool("add", "{a: 1}")
    assert "参数" in run_tool("add", '{"a": 1}')
    print("第 2 题通过")

    assert list(chunks("abcdefg", 3)) == ["abc", "def", "g"]
    assert iter(chunks("ab", 1)) is not None and not isinstance(chunks("ab", 1), (list, tuple, str))
    print("第 3 题通过")
