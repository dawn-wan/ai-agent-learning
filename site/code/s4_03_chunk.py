"""4-3 课：对比两种切法。不需要 API Key。"""
from pathlib import Path

from chunking import chunk_markdown

DOCS = Path(__file__).parent / "data/docs"

text = (DOCS / "errors.md").read_text(encoding="utf-8")
print("【粗暴地每 150 字切一刀】")
for i in range(0, 450, 150):
    print("-" * 40 + "\n" + text[i:i + 150])

print("\n\n【按结构切】")
for c in chunk_markdown("errors.md", text, size=250):
    print("-" * 40 + f"\n[{c.heading}]\n{c.content}")

print("\n\n【全部文档】")
total = [c for p in sorted(DOCS.glob("*.md")) for c in chunk_markdown(p.name, p.read_text(encoding="utf-8"))]
sizes = sorted(len(c.text) for c in total)
print(f"{len(total)} 块，最短 {sizes[0]} 字，中间值 {sizes[len(sizes) // 2]} 字，最长 {sizes[-1]} 字")
