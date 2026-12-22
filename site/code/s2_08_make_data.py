"""2-8 课：生成练习用的日志和考题。结果固定，已经生成好放在 data/shop，一般不用再运行。"""
import json
import random
from pathlib import Path

SHOP = Path(__file__).parent / "data/shop"


def at(file: str, method: str, code: str) -> str:
    """找到某行代码的行号，拼成一行堆栈。源码改了，行号会跟着变。"""
    lines = (SHOP / "src" / file).read_text(encoding="utf-8").splitlines()
    number = next(i for i, line in enumerate(lines, 1) if code in line)
    return f"    at shop.{file.removesuffix('.java')}.{method}({file}:{number})"


# (考题, 答案里必须出现的关键词（每组任选其一）, 日志级别和内容, 堆栈)
FAULTS = [
    ("用户用优惠券结算时报错，原因是什么？", [["null", "空"], ["CouponService"]],
     "ERROR", "结算失败 couponCode=SUMMER99 java.lang.NullPointerException",
     [at("CouponService.java", "apply", "coupon.getDiscount()")]),
    ("有订单平摊优惠时失败，为什么？", [["除不尽", "无限", "小数", "RoundingMode", "舍入"], ["share", "divide"]],
     "ERROR", "平摊优惠失败 discount=10 itemCount=3 java.lang.ArithmeticException: Non-terminating decimal expansion; no exact representable decimal result.",
     [at("CouponService.java", "share", "discount.divide")]),
    ("为什么有些订单创建时报主键重复？", [["重试", "重复提交", "幂等"], ["requestId", "幂等"]],
     "ERROR", "创建订单失败 requestId=r-7781 第2次请求 DuplicateKeyException: Duplicate entry 'r-7781' for key 'uk_request_id'",
     [at("OrderService.java", "create", "orders.insert")]),
    ("预支付接口大量超时，是什么问题？", [["500"], ["超时"]],
     "ERROR", "预支付失败 orderId=A2031 java.net.SocketTimeoutException: Read timed out after 500 ms",
     [at("PaymentClient.java", "prepay", "http.post")]),
    ("下单时偶尔出现数据库死锁，怎么造成的？", [["顺序"], ["lockAll", "锁"]],
     "ERROR", "锁定库存失败 事务1 skus=[KB-87,MS-02] 事务2 skus=[MS-02,KB-87] DeadlockLoserDataAccessException: Deadlock found when trying to get lock",
     [at("InventoryService.java", "lockAll", "selectForUpdate")]),
    ("秒杀商品 HOT-1 的库存变成了负数或者超卖，为什么？", [["并发", "原子", "竞态", "竞争"], ["deduct"]],
     "ERROR", "超卖告警 sku=HOT-1 库存10 已售13 同一毫秒内有多个线程读到 available=1",
     [at("InventoryService.java", "deduct", "stock.setAvailable")]),
    ("报表任务在处理已取消的行时报错，原因是什么？", [["遍历", "循环", "迭代"], ["remove", "删除"]],
     "ERROR", "报表任务失败 java.util.ConcurrentModificationException",
     [at("ReportJob.java", "removeCancelled", "for (ReportRow row")]),
    ("跑报表时数据库连接池被耗尽，为什么？", [["关闭", "释放", "close", "归还"], ["load", "connection", "连接"]],
     "ERROR", "报表任务失败 storeId=S051 SQLTransientConnectionException: HikariPool-1 - Connection is not available, active=50 idle=0",
     [at("ReportJob.java", "load", "getConnection")]),
    ("年底的报表文件名年份不对，为什么？", [["YYYY"], ["yyyy", "周"]],
     "WARN", "报表文件名异常 期望 report-2025-12-30.csv 实际 report-2026-12-30.csv",
     [at("ReportJob.java", "fileName", "day.format")]),
    ("用户列表接口偶尔返回 500，是什么原因？", [["空字符串", "空串", "空", "校验"], ["page"]],
     "ERROR", 'GET /users?page= 500 java.lang.NumberFormatException: For input string: ""',
     [at("UserController.java", "list", "Integer.parseInt")]),
]

NOISE = [
    ("INFO", "订单创建成功 orderId=A{n}"), ("INFO", "支付回调 orderId=A{n} 状态=成功"),
    ("INFO", "GET /users?page={p} 200"), ("INFO", "库存同步完成 共 {n} 个商品"),
    ("DEBUG", "缓存命中 key=user:{n}"), ("WARN", "慢查询 {n} ms select * from order_item"),
    ("INFO", "健康检查通过"),
]


def main():
    rng = random.Random(42)
    lines, clock = [], 9 * 3600

    def write(level, text, stack=()):
        nonlocal clock
        clock += rng.randint(1, 40)
        stamp = f"2025-12-30 {clock // 3600:02}:{clock // 60 % 60:02}:{clock % 60:02}"
        lines.append(f"{stamp} {level:5} [t{rng.randint(100, 999)}] {text}")
        lines.extend(stack)

    def noise(count):
        for _ in range(count):
            level, text = rng.choice(NOISE)
            write(level, text.format(n=rng.randint(1000, 3000), p=rng.randint(1, 9)))

    faults = FAULTS[:]
    rng.shuffle(faults)
    for _, _, level, text, stack in faults:
        noise(rng.randint(25, 45))
        write(level, text, stack)
    noise(30)

    (SHOP / "app.log").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    cases = [{"question": q, "must": must} for q, must, *_ in FAULTS]
    (SHOP / "cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"生成 {len(lines)} 行日志，{len(cases)} 道考题")


if __name__ == "__main__":
    main()
