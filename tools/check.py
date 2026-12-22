"""发布前检查课程内容是否完整。在项目根目录运行：python tools/check.py"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
VOID = {"br", "img", "input", "hr", "meta", "link"}
errors = []


class Balance(HTMLParser):
    """检查标签是否成对。代码块里忘记把 < 写成 &lt; 时也会在这里暴露。"""

    def __init__(self, name):
        super().__init__()
        self.name, self.stack = name, []

    def handle_starttag(self, tag, attrs):
        if self.stack and self.stack[-1][0] == "pre":
            errors.append(f"{self.name} 第 {self.getpos()[0]} 行：代码块里出现标签 <{tag}>，应写成 &lt;")
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1][0] != tag:
            errors.append(f"{self.name} 第 {self.getpos()[0]} 行：</{tag}> 没有对应的开始标签")
        else:
            self.stack.pop()


course = json.loads((SITE / "content/curriculum.json").read_text(encoding="utf-8"))
lessons = [l for s in course["stages"] for l in s["lessons"]]
widgets = set(re.findall(r'^  "([\w-]+)"\(el\)', (SITE / "assets/widgets.js").read_text(encoding="utf-8"), re.M))
files = {p.stem: p for p in (SITE / "content/lessons").glob("*.html")}

ids = [l["id"] for l in lessons]
if len(ids) != len(set(ids)):
    errors.append("curriculum.json 里有重复的课程编号")
for l in lessons:
    if (l["status"] == "done") != (l["id"] in files):
        errors.append(f"{l['id']}：状态是 {l['status']}，但课程文件{'存在' if l['id'] in files else '不存在'}")
for name in files.keys() - set(ids):
    errors.append(f"{name}.html 不在 curriculum.json 里")

for name, path in files.items():
    html = path.read_text(encoding="utf-8")
    parser = Balance(path.name)
    parser.feed(html)
    errors += [f"{path.name} 第 {line} 行：<{tag}> 没有关闭" for tag, line in parser.stack]
    for src in re.findall(r'data-src="([^"]+)"', html):
        if not (SITE / "code" / src).exists():
            errors.append(f"{path.name}：引用的代码 {src} 不存在")
    for w in re.findall(r'data-widget="([^"]+)"', html):
        if w not in widgets:
            errors.append(f"{path.name}：互动演示 {w} 不存在")
    for q in re.findall(r'<div class="quiz".*?</div>', html, re.S):
        answer = re.search(r'data-answer="(\d+)"', q)
        if not answer or not 1 <= int(answer[1]) <= q.count("<li>") or 'class="why"' not in q:
            errors.append(f"{path.name}：有一道小测缺少正确答案或解释")

for p in SITE.rglob(".env*"):
    errors.append(f"{p} 在发布目录里，会被公开到网上，请移走")

done = sum(l["status"] == "done" for l in lessons)
print(f"课程 {done} / {len(lessons)} 已编写")
if errors:
    print("\n".join(["发现问题："] + [" - " + e for e in errors]))
    sys.exit(1)
print("检查通过")
