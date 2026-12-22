# 编写进度

这份文件记录课程**编写**到哪里了，用来在新的会话里接着写。
你自己的**学习**进度保存在浏览器里，在网页上看。

## 当前位置

- 已编写：阶段 0～3 全部，阶段 4 的 4-1 ～ 4-4，共 30 / 71 课
- **下一课：4-5 混合检索与重排**
- 最近更新：2026-12-22

每节课的标题、要点和状态以 `site/content/curriculum.json` 为准，`status` 为 `done` 的是已编写。

## 怎么接着写

在本目录打开 Claude，说一句：

> 按 PROGRESS.md 接着写后面的课程，这次写 4-5 到 4-8

## 批次记录

| 日期 | 内容 |
|---|---|
| 2026-12-22 | 网站框架、完整大纲、第 0-1 ～ 0-4 课、1-1、1-2 课 |
| 2026-12-22 | 1-3 ～ 1-8、阶段 2、阶段 3、4-1 ～ 4-4，共 24 课；新增演示 `tool-flow`、`vector-map` |

### 测试情况

- 示例代码在 Python 3.12、openai 3.74 下运行通过，但**模型和向量接口用的是本地模拟服务，没有用真实 API Key 测过**。模型实际的回答质量、2-8 课 10 道考题的通过率，都还没有数据。
- 4-4 课用本机的 PostgreSQL + pgvector 0.6.2 测过建表、增量更新、权限过滤和索引；课文里的 Docker 命令和 pgvector 1.0 没有实测。

### 后面的课会用到的共用模块（都在 `site/code/`）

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

虚构数据：`data/resumes`（简历）、`data/shop`（商城日志和源码）、`data/docs`（“青鸟”平台文档，4-5 ～ 4-8 接着用；`oncall.md` 是内部资料，用来演示权限）。

## 已经确定的事

| 项目 | 决定 |
|---|---|
| 学习者 | Java 后端工程师，没有 AI 基础，目标是转岗做 AI 应用工程师 |
| 时间 | 每周 10 小时以上，全程约 131 小时 |
| 语言 | Python 为主，新概念用 Java 类比；阶段 9 用 Java 落地（需要 JDK 17+） |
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
- LangGraph 1.x：`create_react_agent` 已弃用，改用 `langchain.agents` 的 `create_agent`（阶段 5）。
- MCP：当前规范版本 2026-07-28；Python SDK 已是 2.x，`FastMCP` 改名为 `MCPServer`（阶段 6）。
- Spring AI 2.x 基于 Spring Boot 4，最低 Java 17（阶段 9）。
