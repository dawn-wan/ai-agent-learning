"""5-7 课：用假模型测试整个流程的结构。运行：python site/code/s5_07_test_report.py"""
import json
import unittest
from unittest.mock import patch

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

import s5_07_report as app


def fake_ask_json(system, user, schema, **_):
    """按需要的结构返回固定内容，不关心顺序，因为 research 是并行的。"""
    if schema is app.Plan:
        return app.Plan(questions=["雨伞的年丢失率是多少", "用户满意度如何"])
    if schema is app.Findings:
        source = next((i for i in range(1, 6) if f"[{i}] 03-operations.md / 共享雨伞运维情况抽查 > 丢失情况" in user), 1)
        return app.Findings(findings=[
            app.Finding(claim="年丢失率 23%", source=source, quote="年丢失率为 23%"),
            app.Finding(claim="编造的", source=1, quote="这句话原文里没有")])
    return app.Conflicts(conflicts=[app.Conflict(topic="丢失率", detail="5% 和 23%", judgement="以台账为准")])


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.graph = app.build(InMemorySaver())
        self.config = {"configurable": {"thread_id": "t"}}
        self.start = {"topic": "x", "feedback": "", "questions": [], "findings": [], "conflicts": []}

    @patch.object(app, "ask_json", fake_ask_json)
    def test_stops_for_review_with_verified_facts_only(self):
        result = self.graph.invoke(self.start, self.config)
        facts = result["__interrupt__"][0].value["事实"]
        self.assertIn("23%", facts)
        self.assertNotIn("编造的", facts)

    @patch.object(app, "ask_json", fake_ask_json)
    def test_redo_goes_back_to_plan(self):
        self.graph.invoke(self.start, self.config)
        result = self.graph.invoke(Command(resume={"ok": False, "feedback": "再查成本"}), self.config)
        self.assertIn("__interrupt__", result, "重新调研之后，还要再审一次")
        self.assertEqual(result["feedback"], "再查成本")

    @patch("s5_02_patterns.ask", lambda system, user: "报告正文")
    @patch.object(app, "ask_json", fake_ask_json)
    def test_writes_after_approval(self):
        self.graph.invoke(self.start, self.config)
        result = self.graph.invoke(Command(resume={"ok": True}), self.config)
        self.assertEqual(result["report"], "报告正文")
        json.dumps(result["findings"])  # 状态要能存进数据库


if __name__ == "__main__":
    unittest.main()
