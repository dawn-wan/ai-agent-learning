"""1-3 课练习的参考答案。"""


def undo(history: list[dict]) -> None:
    while history:
        if history.pop()["role"] == "user":
            break


def trim_by_chars(history: list[dict], limit: int) -> list[dict]:
    kept, total = [], 0
    for m in reversed(history):
        total += len(m["content"])
        if kept and total > limit:
            break
        kept.append(m)
    kept.reverse()
    while len(kept) > 1 and kept[0]["role"] != "user":
        kept.pop(0)
    return kept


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
