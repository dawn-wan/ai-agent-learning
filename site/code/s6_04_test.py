"""6-4 课：不需要 Docker 的测试。运行：python site/code/s6_04_test.py"""
import json
import unittest
from pathlib import Path

from fake_llm import FakeLLM
from mini_agent import Agent
from sandbox import docker_command, python_tool
from skills import load_skills, skill_index, skill_tools
from toolkit import execute

SKILLS = load_skills(Path(__file__).parent / "data/skills")


class SandboxTest(unittest.TestCase):
    def test_restrictions_present(self):
        command = " ".join(docker_command("n", Path(".")))
        for flag in ("--network none", "--read-only", "--memory", "--pids-limit", "--cap-drop ALL", "readonly"):
            self.assertIn(flag, command)

    def test_code_error_goes_back_to_model(self):
        tools = {"run_python": python_tool(Path("."), run=lambda code, data: (1, "NameError: x"))}
        self.assertIn("NameError", execute(tools, "run_python", json.dumps({"code": "x"})))

    def test_long_output_is_cut(self):
        tools = {"run_python": python_tool(Path("."), run=lambda code, data: (0, "长" * 9999))}
        self.assertLess(len(execute(tools, "run_python", json.dumps({"code": "x"}))), 4200)


class SkillsTest(unittest.TestCase):
    def test_only_index_in_prompt(self):
        index = skill_index(SKILLS)
        self.assertIn("sales-weekly", index)
        self.assertNotIn("refunded", index, "正文不应该提前放进提示词")

    def test_load_on_demand(self):
        llm = FakeLLM([("load_skill", {"name": "sales-weekly"})],
                      [("read_skill_file", {"name": "sales-weekly", "path": "references/columns.md"})], "好")
        Agent(skill_index(SKILLS), skill_tools(SKILLS), client=llm, model="m").run("写周报")
        self.assertIn("references/columns.md", llm.requests[1]["messages"][-1]["content"])
        self.assertIn("实付金额", llm.requests[2]["messages"][-1]["content"])

    def test_cannot_escape_folder(self):
        tools = {t.name: t for t in skill_tools(SKILLS)}
        for path in ("../incident-note/SKILL.md", "../../../llm.py", "C:/Windows/win.ini"):
            self.assertIn("没有这个文件", execute(tools, "read_skill_file", json.dumps({"name": "sales-weekly", "path": path})))


if __name__ == "__main__":
    unittest.main()
