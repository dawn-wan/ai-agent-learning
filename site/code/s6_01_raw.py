"""6-1 课：不用任何 SDK 的客户端，看清楚 MCP 传输的到底是什么。不需要 API Key。"""
import json
import subprocess
import sys
from pathlib import Path

SERVER = Path(__file__).parent / "s6_02_server.py"
META = {  # 协议是无状态的，所以每个请求都要带上版本和客户端能力
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
}


class RawClient:
    def __init__(self):
        # stdio 方式：客户端把服务当成子进程启动，通过标准输入输出对话，每行一个 JSON
        self.process = subprocess.Popen([sys.executable, str(SERVER)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.next_id = 0

    def request(self, method: str, **params) -> dict:
        self.next_id += 1
        message = {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": {**params, "_meta": META}}
        print(f"\n→ {method} {json.dumps(params, ensure_ascii=False)}")
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        reply = json.loads(self.process.stdout.readline())
        return reply.get("result") or reply["error"]

    def close(self) -> None:
        self.process.stdin.close()  # 关闭输入，服务就会自己退出
        self.process.wait(timeout=5)


if __name__ == "__main__":
    client = RawClient()
    info = client.request("server/discover")
    print("  支持的版本：", info["supportedVersions"], " 能力：", list(info["capabilities"]))
    for t in client.request("tools/list")["tools"]:
        print(f"  工具 {t['name']}：{t['description']}")
        print(f"    参数 {json.dumps(t['inputSchema'], ensure_ascii=False)}")
    for name, args in [("list_jobs", {}), ("pause_job", {"name": "不存在的任务"})]:
        result = client.request("tools/call", name=name, arguments=args)
        print(f"  出错={result['isError']}：", *[c["text"] for c in result["content"]], sep="\n    ")
    for p in client.request("prompts/list")["prompts"]:
        print(f"  提示词 {p['name']}：{p['description']}")
    client.close()
