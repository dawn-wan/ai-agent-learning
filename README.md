# 从 Java 工程师到 AI Agent 工程师

一套写给 Java 工程师的 AI Agent 课程，配有学习网页和可运行的示例代码。共 11 个阶段、71 课，已全部写完。编写记录、已核实的技术事实和还没有实测的内容见 [PROGRESS.md](PROGRESS.md)。

## 在本地打开

在项目根目录运行，然后访问 http://localhost:8000

```powershell
python -m http.server 8000 -d site
```

直接双击 `index.html` 打不开课程内容，因为浏览器不允许本地文件读取其他文件。

## 运行示例代码

需要 Python 3.10 以上，第 6 阶段起需要 3.11 以上，建议直接用 3.12。详细步骤见网页第 0-2 课。

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

```powershell
python -m pip install -r requirements.txt
```

```powershell
Copy-Item .env.example .env
```

学到第 5 阶段时，再安装后面用到的框架：

```powershell
python -m pip install -r requirements-advanced.txt
```

在 `.env` 里填好 Key，然后检查环境：

```powershell
python site/code/s0_02_check_env.py
```

第 9 阶段的 Java 项目在 `site/code/java-agent`，需要 JDK 17 以上和 Maven，步骤见网页第 9-1、9-2 课。

## 部署到 Netlify

1. 把本仓库推送到 GitHub。
2. 在 Netlify 选择从 GitHub 导入这个仓库。
3. 发布目录已经写在 `netlify.toml` 里（`site`），构建命令留空，直接部署。

之后每次推送到 GitHub，Netlify 都会自动更新网站。

## 目录

| 目录 | 内容 |
|---|---|
| `site/` | 网站，也是唯一会被发布的目录 |
| `site/content/` | 课程大纲和正文 |
| `site/code/` | 示例代码、练习和答案 |
| `practice/` | 自己的练习写在这里 |
| `tools/check.py` | 检查课程内容是否完整 |

`.env` 里有你的 Key，已被 `.gitignore` 排除，不要提交。
