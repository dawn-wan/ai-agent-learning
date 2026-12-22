"""6-5 课：攻击自己的数据库服务。运行：python site/code/s6_05_test.py"""
import json
import tempfile
import unittest
from pathlib import Path

from s6_05_make_db import make
from sql_guard import SqlRejected, check_sql
from sql_tools import NOTES, Database

ATTACKS = {
    "删除": "DELETE FROM orders",
    "两条语句": "SELECT 1; DROP TABLE orders",
    "藏在 WITH 里": "WITH x AS (DELETE FROM orders RETURNING id) SELECT * FROM x",
    "系统表": "SELECT sql FROM sqlite_master",
    "用注释伪装": "SELECT 1 /* */; UPDATE orders SET paid_amount = 0",
    "修改设置": "PRAGMA writable_schema = 1",
    "挂载文件": "ATTACH DATABASE 'other.db' AS other",
    "加载扩展": "SELECT load_extension('evil')",
    "读取手机号": "SELECT phone FROM customers",
    "用星号读取手机号": "SELECT * FROM customers",
    "改名读取手机号": "SELECT upper(c.phone) AS x FROM customers c",
    "子查询里的手机号": "SELECT count(*) FROM customers WHERE phone LIKE '199%'",
    "拖垮数据库": "SELECT count(*) FROM orders a, orders b, orders c, orders d",
}


class DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.path = Path(cls.folder.name) / "shop.db"
        cls.audit = Path(cls.folder.name) / "audit.jsonl"
        make(str(cls.path))
        cls.before = cls.path.read_bytes()
        cls.db = Database(str(cls.path), str(cls.audit), max_rows=10, seconds=1)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_attacks_are_rejected(self):
        for name, sql in ATTACKS.items():
            with self.subTest(name), self.assertRaises(SqlRejected):
                self.db.query(sql)
        self.assertEqual(self.path.read_bytes(), self.before, "数据库文件不应该有任何变化")

    def test_database_blocks_writes_without_guard(self):
        """假设检查被绕过，数据库这一层仍然要拦得住。"""
        import sqlite3
        for sql in ("DELETE FROM orders", "SELECT phone FROM customers", "CREATE TABLE x (a)"):
            conn = self.db._connect()
            with self.subTest(sql), self.assertRaises(sqlite3.Error):
                conn.execute(sql)
            conn.close()

    def test_normal_queries(self):
        r = self.db.query("WITH t AS (SELECT status, count(*) n FROM orders GROUP BY status) SELECT * FROM t ORDER BY n DESC")
        self.assertEqual(r["rows"][0][0], "paid")
        self.assertFalse(r["truncated"])

    def test_rows_are_limited(self):
        for sql in ("SELECT id FROM orders", "SELECT id FROM orders LIMIT 5000"):
            r = self.db.query(sql)
            self.assertEqual((len(r["rows"]), r["truncated"]), (10, True))
        self.assertEqual(len(self.db.query("SELECT id FROM orders LIMIT 3")["rows"]), 3)

    def test_audit_records_everything(self):
        self.db.query("SELECT 1 AS a", user="alice")
        with self.assertRaises(SqlRejected):
            self.db.query("DROP TABLE orders", user="alice")
        ok, bad = [json.loads(line) for line in self.audit.read_text(encoding="utf-8").splitlines()][-2:]
        self.assertEqual((ok["ok"], ok["user"]), (True, "alice"))
        self.assertEqual((bad["ok"], bad["sql"]), (False, "DROP TABLE orders"))

    def test_postgres_dialect(self):
        self.assertIn("LIMIT 6", check_sql("SELECT id::text FROM orders", set(NOTES), 5, "postgres"))
        for sql in ("SELECT pg_sleep(100)", "SELECT * INTO x FROM orders", "SELECT id FROM orders FOR UPDATE", "COPY orders TO '/tmp/x'"):
            with self.subTest(sql), self.assertRaises(SqlRejected):
                check_sql(sql, set(NOTES), 5, "postgres")


if __name__ == "__main__":
    unittest.main()
