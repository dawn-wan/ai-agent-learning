"""4-4 课：把文档写入向量数据库。可以反复运行，只处理有变化的部分。"""
import sys
from pathlib import Path

from chunking import chunk_markdown
from embed import EMBED_MODEL, embed
from vector_db import connect, sync

DOCS = Path(__file__).parent / "data/docs"

if __name__ == "__main__":
    with connect() as conn:
        if "--rebuild" in sys.argv:
            conn.execute("DROP TABLE IF EXISTS chunk")
        chunks = [c for p in sorted(DOCS.glob("*.md")) for c in chunk_markdown(p.name, p.read_text(encoding="utf-8"))]
        new, old, same = sync(conn, chunks, EMBED_MODEL, embed)
        print(f"新增 {new} 块，删除 {old} 块，{same} 块没有变化（没有花钱）")
