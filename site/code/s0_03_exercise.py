"""0-3 课练习：处理对话历史。把 ... 换成你的代码，运行本文件检查。"""


def last_user_message(messages):
    """第 1 题：返回最后一条 role 为 user 的 content，没有就返回 None。"""
    ...


def count_roles(messages):
    """第 2 题：统计每种 role 出现的次数，返回字典。"""
    ...


def keep_recent(messages, n):
    """第 3 题：保留开头的 system 消息，再加上其余消息中最近的 n 条。"""
    ...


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
