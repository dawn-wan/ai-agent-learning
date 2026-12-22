"""1-3 课：命令行聊天程序。输入 /clear 清空历史，/quit 退出。"""
from openai import APIError

from llm import MODEL, client

SYSTEM = {"role": "system", "content": "你是一位友好的 Java 技术顾问，回答简短。"}
MAX_MESSAGES = 20  # 最多带上最近 20 条，防止历史无限增长


def recent(history):
    """取最近的消息，并保证第一条是用户说的。"""
    part = history[-MAX_MESSAGES:]
    while part and part[0]["role"] != "user":
        part = part[1:]
    return part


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
        if text == "/clear":
            history.clear()
            print("（历史已清空）")
            continue

        history.append({"role": "user", "content": text})
        try:
            response = client.chat.completions.create(
                model=MODEL, messages=[SYSTEM] + recent(history)
            )
        except APIError as e:
            history.pop()  # 这一问没有得到回答，从历史里拿掉，避免出现两条连续的 user
            print(f"（调用失败：{e}）")
            continue

        answer = response.choices[0].message.content
        history.append({"role": "assistant", "content": answer})
        print(f"\n助手：{answer}")
        print(f"（本次输入 {response.usage.prompt_tokens} token，历史共 {len(history)} 条）")


if __name__ == "__main__":
    main()
