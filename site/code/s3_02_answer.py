"""3-2 课练习的参考答案。"""


def cut_point(messages: list[dict], keep: int) -> int:
    cut = max(0, len(messages) - keep)
    while cut < len(messages) and messages[cut]["role"] == "tool":
        cut += 1
    return cut


def is_valid(messages: list[dict]) -> bool:
    waiting = set()
    for m in messages:
        if m["role"] == "tool":
            if m["tool_call_id"] not in waiting:
                return False
            waiting.remove(m["tool_call_id"])
            continue
        if waiting:  # 结果还没到齐，就出现了别的消息
            return False
        waiting = {c["id"] for c in m.get("tool_calls") or []}
    return not waiting


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    def user(t): return {"role": "user", "content": t}
    def call(*ids): return {"role": "assistant", "tool_calls": [{"id": i} for i in ids]}
    def result(i): return {"role": "tool", "tool_call_id": i, "content": "x"}

    h = [user("问"), call("a", "b"), result("a"), result("b"), call("c"), result("c"),
         {"role": "assistant", "content": "答"}]
    assert cut_point(h, 7) == 0
    assert cut_point(h, 100) == 0
    assert cut_point(h, 3) == 4
    assert cut_point(h, 2) == 6, "从结果 c 开始会丢掉它的调用，要继续往后"
    assert cut_point(h, 4) == 4, "result b 不能单独留下"
    assert cut_point(h, 1) == 6
    print("第 1 题通过")

    assert is_valid(h)
    assert not is_valid(h[2:]), "开头的结果没有对应的调用"
    assert not is_valid(h[:3]), "调用 b 没有结果"
    assert is_valid(h[4:])
    print("第 2 题通过")
