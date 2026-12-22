"""3-4 课：崩溃后恢复，以及并发写入。不需要 API Key。"""
import tempfile
from pathlib import Path

from fake_llm import FakeLLM
from mini_agent import Agent
from session_store import Conflict, SessionStore, missing_results
from toolkit import FatalError, tool

crashed = False


@tool
def query_order(order_id: str) -> str:
    """查询订单。"""
    global crashed
    if not crashed:
        crashed = True
        raise FatalError("模拟：执行到一半，程序崩溃了")
    return "待出库"


def agent(llm, store, sid, start):
    return Agent("你是助手", [query_order], client=llm, model="fake", on_message=store.writer(sid, start))


with tempfile.TemporaryDirectory() as folder:
    path = str(Path(folder) / "demo.db")
    store = SessionStore(path)
    call = [("query_order", {"order_id": "A1"})]

    print("第一次运行：")
    try:
        agent(FakeLLM(call), store, "s1", 0).run("A1 到哪了？")
    except FatalError as e:
        print("  ", e)

    print("重新启动，从数据库恢复：")
    history = store.load("s1")
    print("   已保存：", [m["role"] for m in history])
    for m in missing_results(history):  # 先补齐缺失的结果，否则接口会报 400
        store.append("s1", len(history), m)
        history.append(m)
    result = agent(FakeLLM(call, "A1 待出库"), store, "s1", len(history)).run("（程序刚才中断了，请继续）", history)
    print("   回答：", result.text)
    print("   数据库里的消息：", [m["role"] for m in store.load("s1")])

    print("两个请求同时写同一个会话：")
    other = SessionStore(path)
    n = len(store.load("s1"))
    store.append("s1", n, {"role": "user", "content": "来自手机"})
    try:
        other.append("s1", n, {"role": "user", "content": "来自电脑"})
    except Conflict as e:
        print("   第二个被拒绝：", e)
    store.db.close()
    other.db.close()
