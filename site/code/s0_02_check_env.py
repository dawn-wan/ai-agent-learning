"""检查学习环境是否就绪。在项目根目录运行：python site/code/s0_02_check_env.py"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
problems = []


def check(ok: bool, name: str, fix: str) -> None:
    print(f"[{'通过' if ok else '未通过'}] {name}")
    if not ok:
        problems.append(fix)


check(sys.version_info >= (3, 10),
      f"Python 版本 {sys.version.split()[0]}",
      "需要 Python 3.10 以上：用 py -3.12 重新创建虚拟环境")
check(sys.prefix != sys.base_prefix,
      "正在使用虚拟环境",
      "先激活虚拟环境：.venv\\Scripts\\Activate.ps1")
for module, package in [("openai", "openai"), ("dotenv", "python-dotenv")]:
    check(importlib.util.find_spec(module) is not None,
          f"已安装 {package}",
          "安装依赖：python -m pip install -r requirements.txt")
check((ROOT / ".env").exists(),
      "找到 .env 文件",
      "复制 .env.example 为 .env，并填入你的 Key")

if problems:
    print("\n需要处理：")
    for fix in dict.fromkeys(problems):  # 去掉重复的提示，保留顺序
        print(" -", fix)
    sys.exit(1)

print("\n本机环境没问题，向大模型发一条消息试试……")
from llm import MODEL, client  # noqa: E402  前面的检查通过后才能导入

try:
    reply = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "请只回复两个字：成功"}],
    )
except Exception as e:
    print(f"[未通过] 调用 {MODEL}：{type(e).__name__}: {e}")
    print("对照第 0-2 课最后的报错表排查。")
    sys.exit(1)

print(f"[通过] {MODEL} 回复：{reply.choices[0].message.content}")
print("\n全部就绪，可以开始学习了。")
