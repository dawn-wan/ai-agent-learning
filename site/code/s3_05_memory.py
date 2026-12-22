"""3-5 课：三次互不相干的会话，靠长期记忆联系起来。"""
import tempfile
from pathlib import Path

from memory_store import MemoryStore, memory_tools
from mini_agent import Agent, print_event


def new_session(store: MemoryStore, user_id: str) -> Agent:
    system = "你是生活助手，回答简短。\n\n" + store.as_prompt(user_id)  # 开始时读一次
    return Agent(system, memory_tools(store, user_id), on_event=print_event)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        store = MemoryStore(str(Path(folder) / "memory.db"))
        for user, text in [
            ("小林", "我对花生过敏，平时吃素。这周我在杭州出差。今天天气不错。"),
            ("小林", "推荐一道晚饭，我现在能吃到的"),
            ("小林", "我不吃素了，帮我更新一下"),
            ("小陈", "你知道我有什么忌口吗？"),
        ]:
            print(f"\n【新会话】{user}：{text}")
            new_session(store, user).run(text)
            print(f"  记忆：{store.all(user)}")
        store.db.close()
