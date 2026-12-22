"""4-3 课练习：先写出切分应该满足的规则，再写切分代码。运行：python site/code/s4_03_test_chunk.py"""
import unittest
from pathlib import Path

from chunking import chunk_markdown

DOCS = sorted((Path(__file__).parent / "data/docs").glob("*.md"))


class ChunkTest(unittest.TestCase):
    def test_code_block_is_never_split(self):
        for p in DOCS:
            for c in chunk_markdown(p.name, p.read_text(encoding="utf-8"), size=120):
                self.assertEqual(c.content.count("```") % 2, 0, f"{p.name} 的代码块被切断：\n{c.content}")

    def test_every_table_piece_has_header(self):
        table = "# 表\n\n| 编号 | 说明 |\n|---|---|\n" + "\n".join(f"| {i} | 第 {i} 行 |" for i in range(50))
        chunks = chunk_markdown("t.md", table, size=100)
        self.assertGreater(len(chunks), 3)
        for c in chunks:
            self.assertTrue(c.content.startswith("| 编号 | 说明 |\n|---|---|\n"))
        rows = [line for c in chunks for line in c.content.splitlines()[2:]]
        self.assertEqual(len(rows), 50, "不能丢行，也不能重复")

    def test_heading_path(self):
        chunks = chunk_markdown("t.md", "# 甲\n\n## 乙\n\n一\n\n## 丙\n\n二\n\n# 丁\n\n三")
        self.assertEqual([c.heading for c in chunks], ["甲 > 乙", "甲 > 丙", "丁"])

    def test_long_paragraph_keeps_all_text(self):
        text = "".join(f"这是第 {i} 句话。" for i in range(100))
        chunks = chunk_markdown("t.md", f"# 长文\n\n{text}", size=100, overlap=0)
        self.assertEqual("".join(c.content for c in chunks), text)
        self.assertTrue(all(len(c.content) <= 100 for c in chunks))

    def test_short_paragraph_overlaps(self):
        chunks = chunk_markdown("t.md", "# 甲\n\n" + "长" * 90 + "\n\n短句。\n\n" + "长" * 90, size=100)
        self.assertEqual(len(chunks), 2)
        self.assertTrue(chunks[1].content.startswith("短句。"))

    def test_unmarked_document_is_internal(self):
        self.assertEqual(chunk_markdown("t.md", "# 甲\n\n一")[0].visibility, "internal")


if __name__ == "__main__":
    unittest.main()
