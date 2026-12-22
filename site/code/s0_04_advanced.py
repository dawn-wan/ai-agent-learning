"""0-4 课：Agent 代码里最常见的 Python 写法。不需要 API Key。"""
import asyncio
import functools
import json
import time
from dataclasses import asdict, dataclass, field

# ---------- 1. 类型标注和 dataclass ----------


@dataclass
class Message:
    """≈ Lombok 的 @Data：自动生成构造方法、equals、toString。"""
    role: str
    content: str
    tags: list[str] = field(default_factory=list)  # 可变默认值必须这样写


msg = Message(role="user", content="你好")
print(msg)
print(json.dumps(asdict(msg), ensure_ascii=False))  # 不加 ensure_ascii=False，中文会变成 \uXXXX

# ---------- 2. 异常和 with ----------


def parse_args(raw: str) -> dict:
    """模型返回的参数是一段 JSON 文本，随时可能不合法。"""
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        return {"error": f"参数不是合法的 JSON：{e.msg}"}


print(parse_args('{"city": "上海"}'), parse_args("{city: 上海}"))

# with ≈ try-with-resources，离开代码块时自动关闭文件
with open(__file__, encoding="utf-8") as f:
    print("本文件第一行：", f.readline().strip())

# ---------- 3. 装饰器 ----------

TOOLS = {}


def tool(func):
    """把函数登记到 TOOLS，≈ Spring 扫描到 @Component 后放进容器。"""
    TOOLS[func.__name__] = func
    return func


@tool
def get_weather(city: str) -> str:
    """查询城市天气"""
    return f"{city}：晴，26 度"


# 模型说“我要调用 get_weather，参数是……”，代码就能按名字找到并执行
print(TOOLS["get_weather"](**{"city": "上海"}))  # ** 把字典展开成命名参数


def timed(func):
    """包一层，加上计时，≈ AOP 的环绕通知。"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__} 用时 {time.perf_counter() - start:.2f} 秒")
        return result
    return wrapper


# ---------- 4. 生成器 ----------


def fake_stream(text: str):
    """yield 一次交出一个值，然后暂停，等对方来要下一个。流式输出就是这样。"""
    for ch in text:
        time.sleep(0.02)
        yield ch


@timed
def show_stream():
    for piece in fake_stream("我是一个字一个字出来的"):
        print(piece, end="", flush=True)
    print()


show_stream()

# ---------- 5. async / await ----------


async def call_tool(name: str, seconds: float) -> str:
    await asyncio.sleep(seconds)  # 模拟等待网络，等待期间可以去做别的事
    return f"{name} 完成"


async def main():
    start = time.perf_counter()
    # gather ≈ CompletableFuture.allOf：三个一起跑，总时间约等于最慢的那个
    results = await asyncio.gather(
        call_tool("查订单", 0.3), call_tool("查库存", 0.2), call_tool("查物流", 0.1)
    )
    print(results, f"共 {time.perf_counter() - start:.1f} 秒")


asyncio.run(main())
