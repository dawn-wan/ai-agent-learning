"""3-6 课：复习计划。什么时候复习由代码计算，不交给模型。"""
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

INTERVALS = [1, 3, 7, 14, 30]  # 连续答对 1 次、2 次……之后，隔几天再复习
CURRICULUM = Path(__file__).resolve().parents[1] / "content/curriculum.json"


def load_lessons(path: Path = CURRICULUM) -> dict[str, dict]:
    """课程编号 → 标题和要点，直接用这个网站的大纲。"""
    course = json.loads(path.read_text(encoding="utf-8"))
    return {l["id"]: l for s in course["stages"] for l in s["lessons"] if l["status"] == "done"}


class ReviewStore:
    def __init__(self, path: str = "study.db"):
        self.db = sqlite3.connect(path, timeout=10, check_same_thread=False)  # 工具在另一个线程里执行
        self.db.execute("""CREATE TABLE IF NOT EXISTS review (
            lesson TEXT PRIMARY KEY, streak INTEGER NOT NULL, wrong INTEGER NOT NULL,
            note TEXT NOT NULL, due TEXT NOT NULL)""")

    def record(self, lesson: str, correct: bool, note: str, today: date | None = None) -> date:
        """答对：间隔逐渐拉长。答错：从头开始，明天再来。返回下次复习的日期。"""
        today = today or date.today()
        row = self.db.execute("SELECT streak, wrong FROM review WHERE lesson = ?", (lesson,)).fetchone()
        streak, wrong = row or (0, 0)
        if correct:
            due = today + timedelta(days=INTERVALS[min(streak, len(INTERVALS) - 1)])
            streak += 1
        else:
            due, streak, wrong = today + timedelta(days=1), 0, wrong + 1
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO review VALUES (?, ?, ?, ?, ?)",
                            (lesson, streak, wrong, note, due.isoformat()))
        return due

    def due(self, today: date | None = None) -> list[dict]:
        """今天该复习的，错得多的排前面。"""
        rows = self.db.execute(
            "SELECT lesson, streak, wrong, note, due FROM review WHERE due <= ? ORDER BY wrong DESC, due",
            ((today or date.today()).isoformat(),))
        return [dict(zip(("lesson", "streak", "wrong", "note", "due"), r)) for r in rows]


if __name__ == "__main__":
    s, d = ReviewStore(":memory:"), date(2026, 1, 1)
    assert s.record("1-1", True, "", d) == date(2026, 1, 2)
    assert s.record("1-1", True, "", date(2026, 1, 2)) == date(2026, 1, 5)
    assert s.record("1-1", False, "混淆了 token 和字", date(2026, 1, 5)) == date(2026, 1, 6)
    assert s.record("1-1", True, "", date(2026, 1, 6)) == date(2026, 1, 7)
    s.record("2-3", True, "", date(2026, 1, 6))
    assert [r["lesson"] for r in s.due(date(2026, 1, 7))] == ["1-1", "2-3"]
    assert s.due(date(2026, 1, 6)) == []
    for i in range(10):
        last = s.record("2-1", True, "", d)
    assert last == date(2026, 1, 31), "间隔最长 30 天"
    print("复习计划检查通过，可用课程", len(load_lessons()), "节")
