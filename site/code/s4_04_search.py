"""4-4 课：检索。加上 --explain 可以看执行计划。

python site/code/s4_04_search.py "任务晚了 8 个小时"
python site/code/s4_04_search.py "故障怎么赔偿" --internal
"""
import sys

from pgvector import Vector

from embed import embed
from vector_db import SEARCH, connect, search

if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not words:
        raise SystemExit(__doc__)
    allowed = ["public", "internal"] if "--internal" in sys.argv else ["public"]
    vector = embed([words[0]])[0]
    with connect() as conn:
        for r in search(conn, vector, allowed):
            print(f"{r['score']:.3f}  {r['doc']}  [{r['heading']}]\n       {r['content'][:60]!r}")
        if "--explain" in sys.argv:
            args = {"q": Vector(vector), "allowed": allowed, "k": 4}
            with conn.transaction():
                # 数据很少时，全表扫描更快，数据库不会用索引。这里临时禁用全表扫描，只是为了看到索引生效
                conn.execute("SET LOCAL enable_seqscan = off")
                plan = conn.execute("EXPLAIN (ANALYZE, COSTS OFF) " + SEARCH, args).fetchall()
            print("\n执行计划：")
            for (line,) in plan:
                print("  " + line[:110])
