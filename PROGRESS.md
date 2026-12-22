# 编写进度

这份文件记录课程**编写**到哪里了，用来在新的会话里接着写。
你自己的**学习**进度保存在浏览器里，在网页上看。

## 当前位置

- **71 / 71 课全部写完**（2026-12-22）
- 还没做的：用真实的模型 Key 跑一遍，见下面的“还没有实测的”

每节课的标题、要点和状态以 `site/content/curriculum.json` 为准，`status` 为 `done` 的是已编写。

## 以后怎么维护

在本目录打开 Claude，说一句，例如：

> 按 PROGRESS.md，用我 .env 里的 Key 跑一遍 4-8 和 7-6 的评测，把正文里没有数据的地方补上

> 检查“已核实的技术事实”里哪些过时了，并更新对应的课程

## 批次记录

| 日期 | 内容 |
|---|---|
| 2026-12-22 | 网站框架、完整大纲、第 0-1 ～ 0-4 课、1-1、1-2 课 |
| 2026-12-22 | 1-3 ～ 1-8、阶段 2、阶段 3、4-1 ～ 4-4，共 24 课；新增演示 `tool-flow`、`vector-map` |
| 2026-12-22 | 4-5 ～ 4-8、阶段 5 ～ 10，共 41 课；新增演示 `chooser`、`cost-calculator`；新增 Java 项目 `java-agent` |

### 测试情况

- 示例代码在 Python 3.12、openai 3.74 下运行通过，但**模型和向量接口用的是本地模拟服务，没有用真实 API Key 测过**。模型实际的回答质量、2-8 课 10 道考题的通过率，都还没有数据。
- 4-4 课用本机的 PostgreSQL + pgvector 0.6.2 测过建表、增量更新、权限过滤和索引；课文里的 Docker 命令和 pgvector 1.0 没有实测。6-5 课的只读账号脚本也在 PostgreSQL 上测过。
- 41 节新课：全部脚本对模拟服务运行过，各课自带的单元测试全部通过；SQL 题库的参考答案都执行过；旧课的示例也重跑过。
- Java：`java-agent` 用 JDK 21 编译，4 个单元测试通过，并实际启动，测过对话、越权、确认、结构化输出、检索、MCP、指标和审批接口。`LegacyAgentClient.java` 用 JDK 8 编译运行，测过正常、服务停止和密钥错误。
- 网页：71 课在桌面和手机宽度下检查过；8-7 课的问答网页在浏览器里完整使用过一次。

### 还没有实测的

- 真实的模型、向量和重排接口。**所有评测（4-5、4-8、7-3、7-6、10-2、10-3）都还没有真实成绩。**
- Docker 相关：代码沙箱、镜像构建、Compose 启动、Jaeger、Prometheus（只检查过 Compose 配置的语法）。
- 公网部署、域名证书、GitHub Actions（7-6 和 10-3 的配置）、MCP Inspector、Claude 桌面版和 VS Code 里的 MCP 接入。
- 9-3 课换成 pgvector 的配置。

### 共用模块（都在 `site/code/`）

| 文件 | 作用 | 首次出现 |
|---|---|---|
| `llm.py` | 模型配置；`EXTRA` 是各家特有的参数，带 `tools` 的请求都要加 `**EXTRA` | 1-2、2-1 |
| `jsonout.py` | `ask_json`：返回校验过的结构化数据 | 1-6 |
| `ledger.py` | 记录 token 和费用 | 1-7 |
| `toolkit.py` | `@tool` 装饰器、`ToolError`、`FatalError`、`execute` | 2-2 |
| `mini_agent.py`、`fake_llm.py` | Agent 框架，以及测试用的假模型 | 2-7 |
| `tokens.py`、`compaction.py` | 估算 token、压缩上下文 | 3-1、3-2 |
| `session_store.py`、`memory_store.py` | 会话保存、长期记忆 | 3-4、3-5 |
| `embed.py`、`chunking.py`、`vector_db.py` | 向量、切分、向量数据库 | 4-2 ～ 4-4 |
| `hybrid.py`、`citations.py` | 混合检索与重排、带引用核对的回答 | 4-5、4-6 |
| `mcp_tools.py` | 把 MCP 服务变成 Agent 的工具 | 6-3 |
| `sandbox.py`、`skills.py` | 代码沙箱、按需加载的技能 | 6-4 |
| `sql_guard.py`、`sql_tools.py` | 检查 SQL、只读查询和审计 | 6-5 |
| `stats.py`、`judge.py`、`trajectory.py` | 统计、模型评委、检查过程 | 7-3、7-4 |
| `redact.py`、`tracing.py` | 脱敏、链路追踪 | 7-5 |
| `guard.py`、`sse_agent.py`、`job_queue.py`、`fast.py` | 防注入、流式接口、任务队列、缓存和模型切换 | 8-1 ～ 8-5 |

虚构数据：`data/resumes`（简历）、`data/shop`（商城日志和源码）、`data/docs`（“青鸟”平台文档；`oncall.md` 是内部资料，用来演示权限）、`data/qa`（题库、问答记录和人工标签、SQL 题）、`data/research`（调研材料）、`data/shopdb` 和 `s6_05_make_db.py`（示例数据库）、`data/skills`、`data/review`（代码审查案例）。

## 已经确定的事

| 项目 | 决定 |
|---|---|
| 学习者 | Java 后端工程师，没有 AI 基础，目标是转岗做 AI 应用工程师 |
| 时间 | 每周 10 小时以上，全程约 131 小时 |
| 语言 | Python 为主，新概念用 Java 类比；阶段 9 用 Java 落地（示例用 JDK 21，老系统的例子用 JDK 8） |
| 大模型 | 可切换多家，走 OpenAI 兼容的 Chat Completions 接口，配置放 `.env` |
| 网站 | 纯静态，没有构建步骤，不引入前端框架和外部 CDN |
| 部署 | GitHub + Netlify，只发布 `site` 目录 |

## 已核实的技术事实（2026-12，写新课前请重新核实）

- `openai` Python 包 3.x 要求 Python 3.10+。
- 温度：Claude 4.7 及以后的模型，传低于 1 的 `temperature` 会返回 400；DeepSeek 思考模式会忽略它。**示例代码默认不传温度。**
- 强制返回 JSON（1-6 课）：Claude 兼容接口的 `response_format` 只接受 `json_schema` 且 `strict: true`，传 `json_object` 会返回 400。
- 工具调用（阶段 2）：
  - DeepSeek 默认开启思考。请求带 `tools` 时，之后每次请求都必须把 `reasoning_content` 原样传回，否则返回 400。所以要把整条 assistant 消息存回历史，不能只存 `content`。
  - OpenAI 的 `gpt-6-luna` 在 Chat Completions 里使用工具，需要设 `reasoning_effort="none"`。
  - 部分 Claude 模型不支持强制调用工具（`tool_choice` 为 `required` 或指定函数），用 `auto`。
  - Ollama 不支持 `tool_choice`。
- 提示词缓存（3-3 课）：DeepSeek 自动，字段 `prompt_cache_hit_tokens`；百炼自动，至少 1024 token；OpenAI 自动，GPT-5.6 起至少 1024 token，写入单价 1.25 倍；Claude 兼容接口不支持。
- 向量（4-2 课）：百炼 `text-embedding-v4` 默认 1024 维、单次最多 10 条；OpenAI `text-embedding-3-small` 1536 维；Ollama 可用 `bge-m3`；DeepSeek 和 Claude 不提供。
- pgvector 1.0.0（2026-12-08）：HNSW 的迭代扫描默认开启（0.8 起支持）；`vector` 的 HNSW 索引最多 2000 维，`halfvec` 最多 4000 维。Python 包 0.5 要求 Python 3.11+，3.10 会装到 0.4。
- 实际使用的版本：langgraph 1.3.5、langchain 1.7.1、langchain-openai 1.8.11、mcp 2.4.0、fastapi 0.168.4、uvicorn 0.58.0、httpx 0.29.0、opentelemetry-sdk 1.46.2、sqlglot 30.41.0。
- LangGraph 1.x：`create_react_agent` 已弃用，改用 `langchain.agents` 的 `create_agent`（阶段 5）。
- 百炼重排：`qwen3-rerank`，地址以 `/compatible-api/v1/reranks` 结尾，返回 `results[].index` 和 `relevance_score`（4-5 课）。
- MCP 规范 2026-07-28（阶段 6）：无状态，没有 `initialize` 握手和会话编号；每个请求的 `params._meta` 必须带 `io.modelcontextprotocol/protocolVersion` 和 `io.modelcontextprotocol/clientCapabilities`；Roots、Sampling、Logging 和旧的 HTTP+SSE 传输已弃用。
- MCP Python SDK 2.x（Python 3.11+）：`FastMCP` 改名为 `MCPServer`；普通异常的内容不会传给客户端，只有 `mcp.server.mcpserver.exceptions.ToolError` 的文字会；`Client(服务实例)` 可以在进程内测试。
- OpenTelemetry 的 GenAI 约定仍是开发中状态（7-5 课）。OWASP LLM Top 10 是 2026 版（8-1 课）。
- FastAPI 自带 SSE：`fastapi.sse` 的 `EventSourceResponse`、`ServerSentEvent`；客户端断开时，生成器的 `finally` 会执行（8-3 课）。
- Spring AI 2.1.1（阶段 9）：配合 Spring Boot 4.2.1，最低 Java 17。模型配置是 `spring.ai.openai.chat.model`，没有 `.options`；工具审批用 `@Tool(requiresConfirmation = true)` 和 `ToolCallDecisions`；MCP 服务端的注解是 `org.springframework.ai.mcp.annotation.McpTool`，`protocol` 默认 `streamable`；`MessageChatMemoryAdvisor` 已弃用。
- Spring 直接注入 `Path` 时，`../` 这样的相对路径会被 Tomcat 拒绝，要注入字符串再转换（9-3 课踩过）。
- LangChain4j 的版本和 JDK 要求没有核实，9-1 课只写了“以官方文档为准”。
