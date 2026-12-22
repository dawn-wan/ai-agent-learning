"""生成 6-4 课使用的 data/sales.csv。数据是虚构的，每次生成的结果相同。"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

if __name__ == "__main__":
    rng = random.Random(7)
    with open(Path(__file__).parent / "data/sales.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "city", "amount", "status"])
        for i in range(21):  # 三周，从周一开始
            day = date(2026, 3, 2) + timedelta(days=i)
            for city, base in [("临江", 5), ("云州", 4), ("青石", 3)]:
                if city == "青石" and day in (date(2026, 3, 18), date(2026, 3, 19)):
                    continue  # 故意缺两天，看模型能不能发现异常
                for _ in range(rng.randint(base - 1, base + 1)):
                    w.writerow([day, city, f"{rng.uniform(20, 300):.2f}", "refunded" if rng.random() < 0.06 else "paid"])
