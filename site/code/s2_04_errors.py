"""2-4 课：四种错误，各自的处理方式。不需要 API Key。"""
import time

from toolkit import FatalError, ToolError, execute, tool


@tool
def get_exchange_rate(currency: str) -> float:
    """查询一种货币兑换人民币的汇率。currency 是三位大写代码，例如 USD。"""
    rates = {"USD": 7.0, "EUR": 8.0}  # 虚构的数字
    if currency not in rates:
        raise ToolError(f"不支持 {currency}。支持的货币：{'、'.join(rates)}")  # 说清楚能用什么
    return rates[currency]


@tool
def slow_report(days: int) -> str:
    """生成最近若干天的报表。"""
    time.sleep(days)
    return f"{days} 天的报表"


@tool
def buggy(x: int) -> float:
    """一个有 bug 的工具。"""
    return 1 / x


@tool
def charge(amount: float) -> str:
    """扣款。"""
    raise FatalError("支付密钥已失效")


tools = {t.name: t for t in (get_exchange_rate, slow_report, buggy, charge)}
for title, name, args, timeout in [
    ("参数不是 JSON", "get_exchange_rate", "{currency: USD}", 5),
    ("参数类型不对", "slow_report", '{"days": "很多"}', 5),
    ("业务错误，附带出路", "get_exchange_rate", '{"currency": "美元"}', 5),
    ("超时", "slow_report", '{"days": 2}', 0.5),
    ("工具自身的 bug", "buggy", '{"x": 0}', 5),
    ("编造了不存在的工具", "get_weather", "{}", 5),
]:
    print(f"{title}：\n  {execute(tools, name, args, timeout)}")

print("致命错误：")
try:
    execute(tools, "charge", '{"amount": 1}')
except FatalError as e:
    print(f"  Agent 立刻终止：{e}")
