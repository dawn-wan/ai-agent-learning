"""1-3 课练习：管理对话历史。把 ... 换成你的代码，运行本文件检查。"""


def undo(history: list[dict]) -> None:
    """第 1 题：撤销最近一轮（最后一条 user 以及它后面的所有消息），直接修改传入的列表。"""
    ...


def trim_by_chars(history: list[dict], limit: int) -> list[dict]:
    """第 2 题：从最新往前保留消息，总字数不超过 limit，返回新列表。

    - 返回的第一条必须是 user
    - 最后一条消息无论多长都要保留
    """
    ...


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    h = [
        {"role": "user", "content": "问1"}, {"role": "assistant", "content": "答1"},
        {"role": "user", "content": "问2"}, {"role": "assistant", "content": "答2"},
    ]
    undo(h)
    assert [m["content"] for m in h] == ["问1", "答1"]
    undo(h)
    assert h == []
    undo(h)  # 空历史也不能报错
    print("第 1 题通过")

    h = [{"role": "user", "content": "问" * 10}, {"role": "assistant", "content": "答" * 10},
         {"role": "user", "content": "问" * 5}, {"role": "assistant", "content": "答" * 5},
         {"role": "user", "content": "新问题"}]
    assert trim_by_chars(h, 100) == h
    assert trim_by_chars(h, 13) == h[2:]
    assert trim_by_chars(h, 10) == h[4:]  # 剩下的必须从 user 开头
    assert trim_by_chars(h, 1) == h[4:]   # 再小也要保留最后一问
    print("第 2 题通过")
