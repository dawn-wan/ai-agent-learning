"""0-3 课练习的参考答案。"""


def last_user_message(messages):
    for m in reversed(messages):
        if m["role"] == "user":
            return m["content"]
    return None


def count_roles(messages):
    counts = {}
    for m in messages:
        counts[m["role"]] = counts.get(m["role"], 0) + 1
    return counts


def keep_recent(messages, n):
    system = [m for m in messages if m["role"] == "system"]
    others = [m for m in messages if m["role"] != "system"]
    # n 为 0 时 others[-0:] 等于 others[0:]，会取到全部，所以要单独处理
    return system + (others[-n:] if n > 0 else [])


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    history = [
        {"role": "system", "content": "你是助手"},
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好，有什么可以帮你"},
        {"role": "user", "content": "今天几号"},
    ]
    assert last_user_message(history) == "今天几号"
    assert last_user_message([]) is None
    print("第 1 题通过")

    assert count_roles(history) == {"system": 1, "user": 2, "assistant": 1}
    print("第 2 题通过")

    assert [m["content"] for m in keep_recent(history, 2)] == ["你是助手", "你好，有什么可以帮你", "今天几号"]
    assert keep_recent(history, 10) == history
    assert keep_recent(history, 0) == history[:1]
    assert len(history) == 4, "不要改动传进来的列表"
    print("第 3 题通过")
