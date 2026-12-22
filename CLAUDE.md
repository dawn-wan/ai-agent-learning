# AI Agent 学习网站

给一位 Java 工程师从零学 AI Agent 的课程网站，71 课已全部写完。修改之前先读 `PROGRESS.md`。

## 目录

- `site/`：Netlify 发布的全部内容，纯静态。**任何密钥、个人练习都不能放进来。**
  - `content/curriculum.json`：大纲，课程编号、要点、时长、状态的唯一来源
  - `content/lessons/{编号}.html`：课程正文，HTML 片段
  - `code/`：示例代码，平铺存放，网页通过 `data-src` 直接读取同一份文件；`java-agent/` 是第 9 阶段的 Maven 项目，`target/` 不能提交
  - `assets/`：`app.js` 路由和渲染，`widgets.js` 互动演示，`highlight.js` 高亮，`style.css` 样式
- `practice/`：用户自己的练习，不要改动
- `tools/check.py`：内容检查

## 新增或修改课程

1. 在 `curriculum.json` 找到这一课，按 `points` 编写，写完把 `status` 改为 `done`。
2. 涉及模型名、接口参数、框架 API 时，先查官方文档，不凭记忆写。
3. 示例代码放 `site/code/`，命名为 `s{阶段}_{课号两位}_{名称}.py`；调用模型统一 `from llm import MODEL, client`，带 `tools` 时再加 `**EXTRA`。已有的共用模块见 `PROGRESS.md`，优先复用。
4. 代码必须实际运行过。没有 API Key 时，用本地模拟服务验证，并如实说明没有用真实模型测过。
5. 运行 `python tools/check.py`，再启动本地服务器在浏览器里看一遍。
6. 更新 `PROGRESS.md`：当前位置、批次记录、新核实的事实。

## 正文约定

- 每课分三种段落：`<section class="think">` 想明白、`class="act"` 动手做、`class="observe"` 看结果。颜色含义固定，不要挪作他用。
- 开头用 `<p class="lead">` 说明学完能做什么。
- 可用的标记：
  - `<pre data-src="文件名">` 引用 `site/code` 下的文件
  - `<pre data-lang="python|java|json|powershell|text" data-title="可选">` 短代码，`<` 和 `&` 要转义
  - `<div class="compare">` 里放两个 `<pre>`，Java 和 Python 左右对照
  - `<div class="note">`、`<div class="warn">` 提示和警告
  - `<div class="quiz" data-answer="序号">`，内含 `<p>`、`<ol>`、`<p class="why">`；正确选项的位置要打散
  - `<details><summary>` 折叠参考答案
  - `<div data-widget="名称">` 互动演示，在 `widgets.js` 里实现
- 命令每条单独一个代码块，用 PowerShell 写法。

## 语言风格

- 中文，短句，说人话。先给例子，再给术语；新术语第一次出现要解释。
- 用 Java 里的东西打比方，同时说清楚哪里不一样。
- 练习要能自己检查对错，答案折叠起来。
- 仓库是公开的：例子用虚构数据，不出现任何公司内部的系统名、数据、地址或人名。
