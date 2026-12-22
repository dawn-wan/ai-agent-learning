"""10-3 课的测试，不需要模型。运行：python site/code/s10_03_test.py"""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import s10_03_review as r

DIFF = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,3 +1,4 @@
 import os
-x = 1
+x = 2
+++ 这一行的内容以两个加号开头
 y = 3
diff --git a/old.py b/old.py
--- a/old.py
+++ /dev/null
@@ -1 +0,0 @@
-gone
"""


def finding(line, quote):
    return r.Finding(line=line, quote=quote, severity="严重", problem="p", suggestion="s")


class ReviewTest(unittest.TestCase):
    def test_parse(self):
        files = r.parse_diff(DIFF)
        self.assertEqual(list(files), ["a.py"], "删除的文件不审查")
        self.assertEqual(files["a.py"][1], {2: "x = 2", 3: "++ 这一行的内容以两个加号开头"})

    def test_line_is_corrected_and_fake_is_dropped(self):
        added = {5: "    return a / b", 9: "x = 1"}
        self.assertEqual(r.verify(finding(7, "return a/b"), added).line, 5)
        self.assertIsNone(r.verify(finding(5, "return a % b"), added))

    def test_report(self):
        with patch.object(r, "ask_json", return_value=r.Review(findings=[finding(3, "x = 2"), finding(1, "编造的代码")])):
            text = r.to_markdown(*r.review(DIFF))
        self.assertIn("`a.py:2`", text)
        self.assertNotIn("a.py:1`", text)

    def test_failure_is_visible(self):
        with patch.object(r, "ask_json", side_effect=r.BadOutput("x")):
            text = r.to_markdown(*r.review(DIFF))
        self.assertIn("没有审查：a.py", text, "没审查到的文件必须写出来，不能让人以为没有问题")

    def test_cases_are_valid(self):
        for case in json.loads((Path(__file__).parent / "data/review/cases.json").read_text(encoding="utf-8")):
            (_, added), = r.parse_diff(case["diff"]).values()
            self.assertTrue(set(case["bug_lines"]) <= set(added), case["name"])


if __name__ == "__main__":
    unittest.main()
