"""3-4 课：关掉再打开，还能接着聊。运行：python site/code/s3_04_chat.py 会话名"""
import sys

from compaction import Compactor
from mini_agent import Agent, print_event
from s2_03_agent import query_order, query_stock
from session_store import SessionStore, missing_results

session_id = sys.argv[1] if len(sys.argv) > 1 else "默认"
store = SessionStore()
history = store.load(session_id)
for m in missing_results(history):
    store.append(session_id, len(history), m)
    history.append(m)
print(f"会话“{session_id}”，已有 {len(history)} 条消息。输入 /quit 退出")

compactor = Compactor()  # 放在循环外面，写好的摘要才能一直复用
while True:
    try:
        text = input("\n你：").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if text == "/quit":
        break
    if text:
        agent = Agent("你是电商客服助手，查到事实后再回答。", [query_order, query_stock], prepare=compactor,
                      on_event=print_event, on_message=store.writer(session_id, len(history)))
        history = agent.run(text, history).messages
