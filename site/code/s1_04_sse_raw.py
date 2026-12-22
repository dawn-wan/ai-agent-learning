"""1-4 课：不用 SDK，看看流式响应在网络上长什么样。"""
import json
import os
import urllib.request

from llm import MODEL  # 导入时会顺便读取 .env

request = urllib.request.Request(
    os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
    data=json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": "用一句话介绍杭州"}],
        "stream": True,
    }).encode(),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {os.environ['LLM_API_KEY']}",
    },
)
with urllib.request.urlopen(request, timeout=120) as response:
    print("Content-Type:", response.headers["Content-Type"])
    for number, line in enumerate(response):
        text = line.decode().strip()
        if text and (number < 12 or "[DONE]" in text):  # 只看开头几行和结尾
            print(text[:200])
