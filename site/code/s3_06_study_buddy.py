"""3-6 课项目参考实现：有记忆的学习助手。运行：python site/code/s3_06_study_buddy.py"""
from datetime import date
from typing import Annotated

from pydantic import Field

from compaction import Compactor
from memory_store import MemoryStore, memory_tools
from mini_agent import Agent, print_event
from s3_06_review import ReviewStore, load_lessons
from session_store import SessionStore, missing_results
from toolkit import ToolError, tool

LESSONS = load_lessons()
reviews = ReviewStore()
USER = "me"


@tool
def due_reviews() -> dict:
    """查看今天该复习的课程，以及上次记下的薄弱点。每次开始学习时先调用它。"""
    items = [{**r, "title": LESSONS.get(r["lesson"], {}).get("title")} for r in reviews.due()]
    return {"today": date.today().isoformat(), "due": items}


@tool
def lesson_points(lesson: Annotated[str, Field(description="课程编号，例如 2-3")]) -> dict:
    """查看一节课的标题和要点。出题前必须先看，只考这些要点。"""
    if lesson not in LESSONS:
        raise ToolError(f"没有这节课。可选：{'、'.join(LESSONS)}")
    return {"title": LESSONS[lesson]["title"], "points": LESSONS[lesson]["points"]}


@tool
def record_answer(
    lesson: Annotated[str, Field(description="课程编号，例如 2-3")],
    correct: Annotated[bool, Field(description="回答的核心意思是否正确")],
    note: Annotated[str, Field(max_length=100, description="答错时写清楚具体误解了什么；答对填空字符串")],
) -> str:
    """用户答完一题后，记录结果。每道题只记录一次。"""
    if lesson not in LESSONS:
        raise ToolError("没有这节课")
    return f"已记录，下次复习：{reviews.record(lesson, correct, note)}"


SYSTEM = """你是学习助手，帮一位 Java 工程师复习 AI Agent 课程。

- 一次只出一道题，等用户回答后再点评。多出“为什么”“会怎样”这类题，少考名词解释。
- 用户答错时，先指出哪里想岔了，再用 Java 里的例子解释，不要只给标准答案。
- 答得模棱两可时，追问一句再判断对错，不要放水。
- 出题之前先看课程要点；优先考到期的和有薄弱点的。
"""


def main():
    memory, store = MemoryStore("study.db"), SessionStore("study.db")
    history = store.load(USER)
    for m in missing_results(history):
        store.append(USER, len(history), m)
        history.append(m)
    system = SYSTEM + "\n" + memory.as_prompt(USER)
    tools = [due_reviews, lesson_points, record_answer, *memory_tools(memory, USER)]
    compactor = Compactor()
    text = "我来学习了，看看今天该复习什么"
    while text != "/quit":
        if text:
            agent = Agent(system, tools, prepare=compactor, on_message=store.writer(USER, len(history)),
                          on_event=lambda kind, t: kind == "行动" and print_event(kind, t))
            result = agent.run(text, history)
            history = result.messages
            print(f"\n助手：{result.text}")
        try:
            text = input("\n你（/quit 退出）：").strip()
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == "__main__":
    main()
