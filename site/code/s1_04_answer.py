"""1-4 课练习的参考答案：能中途打断的流式聊天。"""
from openai import APIError

from s1_03_chat import SYSTEM, recent
from s1_04_stream import stream_chat


def main():
    history = []
    while True:
        try:
            text = input("\n你：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text == "/quit":
            break

        history.append({"role": "user", "content": text})
        parts, note = [], ""
        print("\n助手：", end="")
        try:
            for piece in stream_chat([SYSTEM] + recent(history), {}):
                parts.append(piece)
                print(piece, end="", flush=True)
        except KeyboardInterrupt:
            note = "（回答被用户打断）"
        except APIError as e:
            note = "（回答因网络问题中断）"
            print(f"\n出错：{e}", end="")
        print(note)

        if parts:  # 已经说出口的部分要记进历史，否则下一句“继续”它会接不上
            history.append({"role": "assistant", "content": "".join(parts) + note})
        else:
            history.pop()


if __name__ == "__main__":
    main()
