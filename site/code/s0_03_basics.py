"""0-3 课：用一份订单数据走一遍 Python 基础语法。不需要 API Key。"""

# 列表 ≈ ArrayList，字典 ≈ HashMap。大模型接口的数据全是这两种结构嵌套
orders = [
    {"id": "A1", "customer": "小林", "amount": 120.0, "paid": True},
    {"id": "A2", "customer": "小陈", "amount": 80.0, "paid": False},
    {"id": "A3", "customer": "小林", "amount": 300.0, "paid": True},
]

# 取值：[] 找不到会报 KeyError，get 找不到返回默认值
first = orders[0]
print(first["id"], first.get("coupon", "没有优惠券"))

# 遍历。f"..." 里的 {} 会被替换成变量的值，:.2f 表示保留两位小数
for i, order in enumerate(orders, start=1):
    print(f"{i}. {order['customer']} 消费 {order['amount']:.2f} 元")

# 列表推导式 ≈ stream().filter().map().toList()
paid_ids = [o["id"] for o in orders if o["paid"]]
print("已付款：", paid_ids)

# sum 里也能直接写推导式 ≈ mapToDouble().sum()
print("已付款总额：", sum(o["amount"] for o in orders if o["paid"]))


# 函数：默认参数代替了 Java 的重载，调用时可以写参数名
def total(items, only_paid=False, discount=1.0):
    amounts = [o["amount"] for o in items if o["paid"] or not only_paid]
    return sum(amounts) * discount


print("全部：", total(orders))
print("已付款打九折：", total(orders, only_paid=True, discount=0.9))


# 可以返回多个值（其实是一个元组），调用方直接拆开接收
def min_max(items):
    amounts = [o["amount"] for o in items]
    return min(amounts), max(amounts)


low, high = min_max(orders)
print(f"最低 {low}，最高 {high}")

# 按客户汇总 ≈ Collectors.groupingBy
by_customer = {}
for o in orders:
    name = o["customer"]
    by_customer[name] = by_customer.get(name, 0) + o["amount"]
print("按客户汇总：", by_customer)

# 切片：取一段，-1 表示最后一个。后面裁剪对话历史时天天用
print("前两单：", [o["id"] for o in orders[:2]], "最后一单：", orders[-1]["id"])
