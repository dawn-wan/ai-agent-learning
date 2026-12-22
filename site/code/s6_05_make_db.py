"""生成 6-5 和 10-2 课使用的示例数据库 shop.db。数据是虚构的，每次生成的结果相同。"""
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, phone TEXT, city TEXT, is_test INTEGER, created_at TEXT);
CREATE TABLE products  (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL, stock INTEGER);
CREATE TABLE orders    (id INTEGER PRIMARY KEY, customer_id INTEGER, status TEXT, paid_amount REAL, created_at TEXT, paid_at TEXT);
CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, qty INTEGER, price REAL);
CREATE TABLE refunds   (id INTEGER PRIMARY KEY, order_id INTEGER, amount REAL, reason TEXT, created_at TEXT);
CREATE INDEX idx_orders_paid ON orders(paid_at);
"""
PRODUCTS = [("机械键盘", "键鼠", 399), ("静音鼠标", "键鼠", 99), ("鼠标垫", "键鼠", 29), ("27 寸显示器", "显示", 1599),
            ("显示器支架", "显示", 259), ("降噪耳机", "音频", 899), ("桌面音箱", "音频", 329), ("扩展坞", "配件", 299),
            ("数据线", "配件", 39), ("笔记本支架", "配件", 159), ("护腕", "配件", 45), ("摄像头", "配件", 269)]
CITIES = ["临江", "云州", "青石", "北湾"]
REASONS = ["质量问题", "不想要了", "发错货", "物流太慢"]


def make(path: str) -> None:
    rng = random.Random(42)
    Path(path).unlink(missing_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for i in range(1, 201):
        day = date(2025, 10, 1) + timedelta(days=rng.randint(0, 180))
        conn.execute("INSERT INTO customers VALUES (?,?,?,?,?,?)",
                     (i, f"顾客{i:03}", f"1990000{i:04}", rng.choice(CITIES), int(i <= 5), str(day)))  # 前 5 个是测试账号
    for i, (name, category, price) in enumerate(PRODUCTS, 1):
        conn.execute("INSERT INTO products VALUES (?,?,?,?,?)", (i, name, category, price, rng.choice([0, 3, 8, 40, 120])))
    refund_id = 0
    for order_id in range(1, 1501):
        day = date(2026, 1, 1) + timedelta(days=rng.randint(0, 89))
        status = rng.choices(["paid", "refunded", "cancelled", "pending"], [80, 8, 8, 4])[0]
        items = rng.sample(range(1, len(PRODUCTS) + 1), rng.choice([1, 1, 1, 2, 3]))
        lines = [(order_id, p, rng.choice([1, 1, 1, 2]), PRODUCTS[p - 1][2]) for p in items]
        total = sum(qty * price for _, _, qty, price in lines)
        # 大约十分之一的订单在第二天才付款，所以“下单日期”和“付款日期”的统计结果不同
        paid = day + timedelta(days=int(rng.random() < 0.1)) if status in ("paid", "refunded") else None
        conn.execute("INSERT INTO orders VALUES (?,?,?,?,?,?)",
                     (order_id, rng.randint(1, 200), status, total if paid else 0, str(day), str(paid) if paid else None))
        conn.executemany("INSERT INTO order_items VALUES (?,?,?,?)", lines)
        if status == "refunded" or (status == "paid" and rng.random() < 0.03):  # 后一种是部分退款
            refund_id += 1
            amount = total if status == "refunded" else round(total * 0.3, 2)
            conn.execute("INSERT INTO refunds VALUES (?,?,?,?,?)",
                         (refund_id, order_id, amount, rng.choice(REASONS), str(paid + timedelta(days=rng.randint(1, 9)))))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "shop.db"
    make(target)
    print(f"已生成 {target}")
