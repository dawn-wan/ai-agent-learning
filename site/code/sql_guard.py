"""检查模型写的 SQL：只允许一条查询，只能访问名单里的表，并且限制返回的行数。"""
import sqlglot
from sqlglot import exp

FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter, exp.TruncateTable,
             exp.Command, exp.Pragma, exp.Set, exp.Use, exp.Into, exp.Lock, exp.Attach, exp.Detach, exp.Copy)
FORBIDDEN_FUNCTIONS = {"load_extension", "readfile", "writefile", "pg_read_file", "pg_sleep", "dblink", "lo_import",
                       "pg_ls_dir", "set_config", "pg_terminate_backend", "randomblob", "zeroblob"}


class SqlRejected(Exception):
    """不允许执行，理由会告诉模型。"""


def check_sql(sql: str, tables: set[str], max_rows: int = 100, dialect: str = "sqlite") -> str:
    """通过检查就返回加好行数限制的 SQL，否则抛出 SqlRejected。"""
    try:
        statements = [s for s in sqlglot.parse(sql, read=dialect) if s]
    except sqlglot.errors.SqlglotError as e:
        raise SqlRejected(f"SQL 无法解析：{str(e).splitlines()[0]}") from e
    if len(statements) != 1:
        raise SqlRejected("一次只能执行一条语句")
    tree = statements[0]
    if not isinstance(tree, exp.Query):  # SELECT、UNION、WITH … SELECT
        raise SqlRejected("只允许 SELECT 查询")
    for node in tree.walk():
        if isinstance(node, FORBIDDEN):  # 例如 WITH x AS (DELETE …) SELECT …
            raise SqlRejected(f"不允许使用 {node.key.upper()}")
        if isinstance(node, exp.Func):
            name = (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).lower()
            if name in FORBIDDEN_FUNCTIONS:
                raise SqlRejected(f"不允许使用函数 {name}")

    ctes = {c.alias.lower() for c in tree.find_all(exp.CTE)}
    for t in tree.find_all(exp.Table):
        name = t.name.lower()
        if t.db or t.catalog:
            raise SqlRejected("表名前不要加库名")
        if name not in tables and name not in ctes:
            raise SqlRejected(f"不能访问表 {t.name or t.sql()}，可以使用：{'、'.join(sorted(tables))}")

    # 多查一行，用来判断结果是否被截断。放在最外层，不影响 SQL 自己的 LIMIT 和排序
    return f"SELECT * FROM ({tree.sql(dialect=dialect)}) AS q LIMIT {max_rows + 1}"
