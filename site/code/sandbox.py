"""在 Docker 容器里运行模型写的代码。容器断网、只读、限制资源，用完就删除。"""
import subprocess
import uuid
from pathlib import Path
from typing import Annotated

from pydantic import Field

from toolkit import Tool, ToolError, tool

IMAGE = "python:3.13-slim"
MAX_OUTPUT = 4000


def docker_command(name: str, data: Path) -> list[str]:
    return [
        "docker", "run", "--rm", "-i", "--name", name,
        "--network", "none",            # 断网：偷不走数据，也攻击不了内网
        "--read-only",                  # 根目录只读
        "--tmpfs", "/tmp:size=64m",     # 只有这里能写，容器删除后就没了
        "--memory", "256m", "--cpus", "1", "--pids-limit", "64",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--user", "65534:65534",        # 不用 root 运行
        "--mount", f"type=bind,source={data.resolve()},target=/data,readonly",
        IMAGE, "python", "-I", "-",     # 代码从标准输入传入，不拼进命令行
    ]


def run_in_docker(code: str, data: Path, timeout: float = 20) -> tuple[int, str]:
    """返回（退出码, 输出）。"""
    name = f"sandbox-{uuid.uuid4().hex[:12]}"
    try:
        p = subprocess.run(docker_command(name, data), input=code.encode(), timeout=timeout,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)  # 只结束命令行不够，容器还在跑
        return 124, f"超过 {timeout:g} 秒，已强制停止"
    except FileNotFoundError:
        return 127, "没有找到 docker 命令"
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


def python_tool(data: Path, run=run_in_docker) -> Tool:
    @tool
    def run_python(code: Annotated[str, Field(max_length=8000, description="完整的 Python 3 代码，用 print 输出结果")]) -> str:
        """在隔离的环境里运行 Python 代码，返回打印的内容。
        只有标准库；不能联网；数据文件在 /data 目录下，只读；每次运行都是全新的环境，不保留变量。"""
        status, output = run(code, data)
        if len(output) > MAX_OUTPUT:
            output = output[:MAX_OUTPUT] + f"\n……（共 {len(output)} 字，已截断，请只打印需要的结果）"
        if status in (125, 127):  # Docker 本身的问题，不是代码写错了
            raise ToolError(f"沙箱无法启动，请停止尝试并告诉用户：{output[:300]}")
        if status:
            raise ToolError(f"代码退出码 {status}：\n{output}")
        return output or "（没有输出，记得用 print）"
    return run_python
