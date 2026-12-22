"""技能（Agent Skills）：把做事的经验写成文件，用到时才读进上下文。"""
import re
from dataclasses import dataclass
from pathlib import Path

from toolkit import Tool, ToolError, tool


@dataclass
class Skill:
    name: str
    description: str
    body: str
    folder: Path


def load_skills(root: Path) -> dict[str, Skill]:
    skills = {}
    for path in sorted(root.glob("*/SKILL.md")):
        m = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
        if not m:
            raise ValueError(f"{path} 开头缺少 --- 包起来的信息")
        meta = dict(re.findall(r"^(\w+):\s*(.+)$", m[1], re.M))
        name, description = meta.get("name", ""), meta.get("description", "")
        if name != path.parent.name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
            raise ValueError(f"{path} 的 name 必须和目录同名，只能用小写字母、数字和连字符")
        if not 1 <= len(description) <= 1024:
            raise ValueError(f"{path} 缺少 description，或者超过 1024 个字符")
        skills[name] = Skill(name, description, m[2].strip(), path.parent)
    return skills


def skill_index(skills: dict[str, Skill]) -> str:
    """第一层：放进系统提示词的目录，每个技能只占一行。"""
    return "可用的技能（需要时先用 load_skill 读取说明，再动手）：\n" + "\n".join(
        f"- {s.name}：{s.description}" for s in skills.values())


def skill_tools(skills: dict[str, Skill]) -> list[Tool]:
    def find(name: str) -> Skill:
        if name not in skills:
            raise ToolError(f"没有技能 {name}，可选：{'、'.join(skills)}")
        return skills[name]

    @tool
    def load_skill(name: str) -> str:
        """读取一个技能的完整说明。"""
        s = find(name)  # 第二层：正文
        files = [p.relative_to(s.folder).as_posix() for p in sorted(s.folder.rglob("*")) if p.is_file() and p.name != "SKILL.md"]
        return s.body + (f"\n\n附带的文件：{'、'.join(files)}" if files else "")

    @tool
    def read_skill_file(name: str, path: str) -> str:
        """读取技能附带的文件，path 是 load_skill 列出的路径。"""
        folder = find(name).folder.resolve()  # 第三层：附带的资料
        target = (folder / path).resolve()
        if not target.is_relative_to(folder) or not target.is_file():  # 防止读到技能目录以外的文件
            raise ToolError("没有这个文件")
        return target.read_text(encoding="utf-8")

    return [load_skill, read_skill_file]
