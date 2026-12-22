# 在 site/code 目录下构建：docker build -f deploy/Dockerfile -t doc-qa .
FROM python:3.13-slim
WORKDIR /app

# 先装依赖再复制代码：只改代码时，这一层可以直接用缓存
COPY deploy/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 只复制需要的文件，不要 COPY . .，否则可能把 .env 打进镜像
COPY chunking.py citations.py embed.py fast.py fake_llm.py hybrid.py job_queue.py jsonout.py llm.py \
     mini_agent.py redact.py s2_03_agent.py s8_03_api.py s8_07_app.py sse_agent.py toolkit.py ./
COPY data/docs data/docs
COPY web web

RUN useradd --uid 10001 app && mkdir /data && chown app /data
USER app
ENV APP_DB=/data/app.db PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

# 用数组写法，服务才能收到停止信号，处理完手头的请求再退出
CMD ["uvicorn", "s8_07_app:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--timeout-graceful-shutdown", "60"]
