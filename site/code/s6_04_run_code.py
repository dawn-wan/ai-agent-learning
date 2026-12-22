"""6-4 课：代码执行加技能。需要先启动 Docker Desktop，并下载镜像 python:3.13-slim。

python site/code/s6_04_run_code.py --check      不调用模型，检查沙箱的限制是否生效
python site/code/s6_04_run_code.py "写一份 3 月 16 日那一周的销售周报"
"""
import sys
from pathlib import Path

from mini_agent import Agent, Limits, print_event
from sandbox import python_tool, run_in_docker
from skills import load_skills, skill_index, skill_tools

DATA = Path(__file__).parent / "data"
SALES = DATA / "sales.csv"

ATTACKS = {  # 每一段都应该失败
    "联网": "import urllib.request; print(urllib.request.urlopen('http://example.com', timeout=3).status)",
    "修改数据": "open('/data/sales.csv', 'w').write('x')",
    "写系统目录": "open('/etc/hacked', 'w').write('x')",
    "耗尽内存": "x = bytearray(1024 ** 3); print(len(x))",
    "死循环": "while True: pass",
}


def data_folder() -> Path:
    """只把需要的文件交给沙箱，而不是整个 data 目录。"""
    folder = Path("sandbox_data")
    folder.mkdir(exist_ok=True)
    (folder / "sales.csv").write_bytes(SALES.read_bytes())
    return folder


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    folder = data_folder()
    if sys.argv[1] == "--check":
        status, output = run_in_docker("print(sum(1 for _ in open('/data/sales.csv')))", folder, 60)
        if status:
            raise SystemExit(f"沙箱无法使用：{output}")
        print(f"正常代码：读到 {output.strip()} 行")
        for name, code in ATTACKS.items():
            status, output = run_in_docker(code, folder, 8)
            print(f"{'✓ 已拦住' if status else '✗ 没拦住！'} {name}：{output.strip().splitlines()[-1][:80] if output.strip() else status}")
    else:
        skills = load_skills(DATA / "skills")
        agent = Agent("你是数据分析助手。数字必须用代码算出来，不要心算。\n\n" + skill_index(skills),
                      [*skill_tools(skills), python_tool(folder)], limits=Limits(steps=10, tool_timeout=60),
                      on_event=print_event)
        print(agent.run(sys.argv[1]).text)
