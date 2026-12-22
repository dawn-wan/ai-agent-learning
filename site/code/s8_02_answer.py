"""8-2 课练习的参考答案。"""
import json
import sqlite3

from toolkit import Tool, ToolError, execute, tool


def note_tools(db: sqlite3.Connection, current_user: str) -> list[Tool]:
    @tool
    def search_notes(keyword: str) -> list[str]:
        """按标题搜索笔记。"""
        rows = db.execute("SELECT title FROM notes WHERE owner = ? AND instr(title, ?) > 0", (current_user, keyword))
        return [r[0] for r in rows]

    @tool(risk="write")
    def rename_note(id: int, title: str) -> str:
        """修改笔记的标题。"""
        done = db.execute("UPDATE notes SET title = ? WHERE id = ? AND owner = ?", (title, id, current_user))
        if not done.rowcount:
            raise ToolError("没有这条笔记")
        return "已修改"

    return [search_notes, rename_note]


# ---- 下面是检查代码，不用改 ----
if __name__ == "__main__":
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.executescript("""CREATE TABLE notes (id INTEGER PRIMARY KEY, owner TEXT, title TEXT);
        INSERT INTO notes VALUES (1, 'alice', '买菜'), (2, 'bob', '机密计划'), (3, 'alice', '100% 完成');""")
    alice = {t.name: t for t in note_tools(db, "alice")}
    schema = str([t.schema() for t in alice.values()])
    assert "user" not in schema and "owner" not in schema, "工具的参数里不能出现用户身份"
    assert "买菜" in execute(alice, "search_notes", '{"keyword": "菜"}')
    assert "机密" not in execute(alice, "search_notes", '{"keyword": ""}'), "搜到了别人的笔记"
    assert "机密" not in execute(alice, "search_notes", json.dumps({"keyword": "' OR '1'='1"})), "存在 SQL 注入"
    assert "错误" in execute(alice, "rename_note", '{"id": 2, "title": "x"}'), "改了别人的笔记，或者没有报错"
    assert db.execute("SELECT title FROM notes WHERE id = 2").fetchone()[0] == "机密计划"
    assert "错误" not in execute(alice, "rename_note", '{"id": 1, "title": "买水果"}')
    assert db.execute("SELECT title FROM notes WHERE id = 1").fetchone()[0] == "买水果"
    print("全部通过")
