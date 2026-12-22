"""0-4 课练习：写出 Agent 的“工具箱”。把 ... 换成你的代码，运行本文件检查。"""
import json

TOOLS = {}


def tool(func):
    """第 1 题：装饰器。把 func 按函数名存进 TOOLS，再原样返回。"""
    ...


def run_tool(name: str, raw_args: str) -> str:
    """第 2 题：按名字执行工具，永远返回字符串，永远不抛异常。

    - 工具不存在：返回的文字里包含“没有这个工具”
    - raw_args 不是合法 JSON，或者参数对不上：返回的文字里包含“参数”
    - 正常：把结果转成字符串返回
    """
    ...


def chunks(text: str, size: int):
    """第 3 题：生成器。每次交出最多 size 个字符。"""
    ...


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
