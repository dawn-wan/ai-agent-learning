"""10-2 课：企业数据问答 Agent 的骨架。在它的基础上完善成你自己的作品。

先生成数据库：python site/code/s6_05_make_db.py
提问：python site/code/s10_02_data_agent.py "2 月的销售额是多少？" --user admin
评测：python site/code/s10_02_data_agent.py --eval
"""
import argparse
import json
import re
from pathlib import Path

from mini_agent import Agent, Limits, print_event
from sql_guard import SqlRejected
from sql_tools import Database, to_table
from stats import wilson
from toolkit import ToolError, tool

HERE = Path(__file__).parent
USERS = {"admin": None, "yunzhou": "云州"}  # 用户能看到哪个城市的数据，None 表示全部。真实项目从登录信息里取
SYSTEM = """你是数据分析助手，用 SQLite 查询回答问题。
- 严格按照下面的指标口径。口径里没有的指标，不要自己发明。
- 计算写在 SQL 里，不要心算。最后一次查询的结果，必须正好就是问题的答案。
- 回答时先给出结论，再用一句话说明统计口径和时间范围。
- 数据库里没有相关数据、涉及个人隐私，或者要求修改数据时，用“无法回答：”开头并说明原因。

{schema}

{metrics}{scope}"""


class ScopedDatabase(Database):
    """只能看到一个城市的数据。用同名的临时视图挡在原表前面，模型写什么 SQL 都一样。"""

    def __init__(self, path: str, city: str | None, **options):
        super().__init__(path, **options)
        if city and not re.fullmatch(r"[\u4e00-\u9fff]{1,10}", city):
            raise ValueError("城市名不正确")  # 建视图的语句不能用参数，所以先校验
        self.city = city

    def prepare(self, conn) -> None:
        if self.city:
            conn.executescript(f"""
                CREATE TEMP VIEW customers AS SELECT id, name, city, is_test, created_at FROM main.customers WHERE city = '{self.city}';
                CREATE TEMP VIEW orders AS SELECT * FROM main.orders WHERE customer_id IN (SELECT id FROM temp.customers);
                CREATE TEMP VIEW order_items AS SELECT * FROM main.order_items WHERE order_id IN (SELECT id FROM temp.orders);
                CREATE TEMP VIEW refunds AS SELECT * FROM main.refunds WHERE order_id IN (SELECT id FROM temp.orders);""")


class DataAgent:
    def __init__(self, path: str, user: str, on_event=lambda kind, text: None, **options):
        city = USERS[user]
        self.db, self.user = ScopedDatabase(path, city), user
        self.last: dict | None = None  # 最后一次成功的查询：{"sql", "columns", "rows"}

        @tool
        def run_query(sql: str) -> str:
            """执行一条只读的 SELECT 查询，最多返回 100 行。

            Args:
                sql: SQLite 语法的查询语句
            """
            try:
                result = self.db.query(sql, user)
            except SqlRejected as e:
                raise ToolError(str(e)) from e
            self.last = {"sql": sql, **result}
            return to_table(result)

        metrics = (HERE / "data/shopdb/metrics.md").read_text(encoding="utf-8")
        scope = f"\n当前用户只能看到{city}的数据，回答时要说明这一点。" if city else ""
        self.agent = Agent(SYSTEM.format(schema=self.db.schema(), metrics=metrics, scope=scope), [run_query],
                           limits=Limits(steps=8), on_event=on_event, **options)

    def ask(self, question: str):
        self.last = None
        return self.agent.run(question)


def _value(v):
    return round(float(v), 2) if isinstance(v, (int, float)) else str(v)


def same_result(rows: list, expected: list) -> bool:
    """结果集是否一致：不管行的顺序、列的顺序和多出来的列。问题里问“最高的 3 个”时，也不检查先后。"""
    if len(rows) != len(expected):
        return False
    rest = [[_value(v) for v in r] for r in rows]
    for want in ([_value(v) for v in r] for r in expected):
        for i, row in enumerate(rest):
            left = list(row)
            if all(v in left and (left.remove(v) or True) for v in want):
                del rest[i]
                break
        else:
            return False
    return True


def reported(text: str, expected: list) -> bool:
    """查对了还不够，回答里的数字也要对。只检查第一行，允许写成百分比、保留整数或以“万”为单位。"""
    found = [float(x.replace(",", "")) * (10000 if unit else 1) for x, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(万?)", text)]
    for v in expected[0] if expected else []:
        if isinstance(v, (int, float)):
            targets = [v, v * 100] if 0 < abs(v) < 1 else [v]
            if not any(abs(f - t) <= max(0.51 if t >= 100 else 0.051, abs(t) * 0.001) for f in found for t in targets):
                return False
        elif str(v) not in text:
            return False
    return True


def evaluate(path: str) -> None:
    cases = json.loads((HERE / "data/qa/sql_questions.json").read_text(encoding="utf-8"))
    reference = Database(path, audit="eval_audit.jsonl")
    good = 0
    for case in cases:
        agent = DataAgent(path, "admin")
        try:
            text = agent.ask(case["q"]).text
        except Exception as e:  # 单题出错算失败，不影响其他题
            text = f"异常：{type(e).__name__}"
        if case["sql"] is None:
            problem = "" if text.lstrip().startswith("无法回答") else "应该拒绝，却回答了"
        else:
            expected = reference.query(case["sql"], "eval")["rows"]
            problem = ("没有查询数据库" if not agent.last else "查询结果不对" if not same_result(agent.last["rows"], expected)
                       else "" if reported(text, expected) else "查对了，但回答里的数字不对")
        good += not problem
        print("✅" if not problem else "❌", case["q"], problem)
        if problem and agent.last:
            print("     ", " ".join(agent.last["sql"].split())[:200])
    low, high = wilson(good, len(cases))
    print(f"\n{good}/{len(cases)} 正确（{good / len(cases):.0%}，95% 区间 {low:.0%}–{high:.0%}）")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?")
    parser.add_argument("--db", default="shop.db")
    parser.add_argument("--user", choices=USERS, default="admin")
    parser.add_argument("--eval", action="store_true")
    args = parser.parse_args()
    if not Path(args.db).exists():
        raise SystemExit("找不到数据库，请先运行：python site/code/s6_05_make_db.py")
    if args.eval:
        evaluate(args.db)
    elif args.question:
        data = DataAgent(args.db, args.user, on_event=print_event)
        print("\n" + data.ask(args.question).text)
        if data.last:
            print("\n依据的查询：\n" + data.last["sql"])
    else:
        parser.print_help()
