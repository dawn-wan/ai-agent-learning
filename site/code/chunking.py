"""把 Markdown 文档切成适合检索的小块。"""
import re
from dataclasses import dataclass


@dataclass
class Chunk:
    doc: str         # 来源文件
    heading: str     # 标题路径，例如“失败重试 > 默认策略”
    content: str
    visibility: str  # public 或 internal，用来控制谁能搜到

    @property
    def text(self) -> str:
        """真正拿去计算向量的内容：带上标题，单独看也知道在讲什么。"""
        return f"{self.heading}\n{self.content}"


def split_blocks(text: str) -> list[str]:
    """按空行分成自然段，但代码块里的空行不算。"""
    blocks, current, in_code = [], [], False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if line.strip() or in_code:
            current.append(line)
        elif current:
            blocks.append("\n".join(current))
            current = []
    if current:
        blocks.append("\n".join(current))
    return blocks


def split_large(block: str, size: int) -> list[str]:
    """处理单独一段就超长的情况。"""
    if len(block) <= size or block.startswith("```"):
        return [block]  # 代码切开就没法用了，宁可长一点
    if block.startswith("|"):  # 表格按行切，每一块都带上表头
        head, rows = block.splitlines()[:2], block.splitlines()[2:]
        pieces, sep, prefix = rows, "\n", "\n".join(head) + "\n"
    else:  # 普通文字按句子切
        pieces, sep, prefix = re.findall(r"[^。！？\n]+[。！？\n]*", block), "", ""
    parts, current = [], ""
    for piece in pieces:
        if current and len(prefix) + len(current) + len(piece) > size:
            parts.append(prefix + current.strip())
            current = ""
        current += piece + sep
    return parts + [prefix + current.strip()]


def chunk_markdown(name: str, text: str, size: int = 400, overlap: int = 80) -> list[Chunk]:
    """先按标题分节，再把节内的段落拼到接近 size 个字。overlap 是相邻两块最多重复的字数。"""
    meta = {}
    if m := re.match(r"---\n(.*?)\n---\n", text, re.S):  # 文件开头的属性
        meta = dict(line.split(": ", 1) for line in m[1].splitlines())
        text = text[m.end():]

    # 没有写明就按内部资料处理：漏标时宁可搜不到，也不要泄露
    visibility = meta.get("visibility", "internal")
    chunks: list[Chunk] = []
    path: list[str] = []
    section: list[str] = []

    def flush() -> None:
        """把当前这一节的段落拼成若干块。"""
        current: list[str] = []
        for part in [p for b in section for p in split_large(b, size)]:
            only_short = len(current) == 1 and len(current[0]) <= overlap  # 太短，不值得单独成块
            if current and not only_short and sum(map(len, current)) + len(part) > size:
                chunks.append(Chunk(name, " > ".join(path), "\n\n".join(current), visibility))
                last = current[-1]
                current = [last] if len(last) <= overlap else []  # 短的结尾段重复一次，保持连贯
            current.append(part)
        if current:
            chunks.append(Chunk(name, " > ".join(path), "\n\n".join(current), visibility))
        section.clear()

    for block in split_blocks(text):
        first, _, rest = block.partition("\n")
        if m := re.match(r"(#{1,6}) (.+)", first):
            flush()
            level = len(m[1])
            path[level - 1:] = [m[2]]
            if rest:
                section.append(rest)
        else:
            section.append(block)
    flush()
    return chunks
