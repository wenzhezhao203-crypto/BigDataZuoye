# 星河角色会客厅

一个以角色为入口的多轮对话演示系统。项目默认可在没有 API 凭据的情况下运行，使用本地演示回复验证界面、角色切换、会话记忆和知识检索。配置 DeepSeek API 后，系统通过相同的 Provider 接口生成真实模型回复。

## 功能

- 六个具有不同背景、语气和知识领域的角色。
- 每个角色独立的角色卡和 Markdown 知识资料。
- 基于 BM25 的本地中文知识检索，回复中可查看使用到的资料来源和相关度。
- 按角色保存的多轮会话，记录写入本机 JSON，刷新网页或重启服务后仍可继续。
- Gradio 聊天界面，支持新建会话、清空当前会话和查看角色介绍。
- DeepSeek OpenAI-compatible API Provider，可由环境变量启用。
- 未配置 API 时自动使用本地演示 Provider。

## 运行

要求 Python 3.10 或更新版本。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

打开终端显示的本地地址即可使用。若 Windows 的 `python` 命令未安装或未加入 PATH，请使用已安装 Python 的完整路径执行相同命令。

## 配置 DeepSeek

在启动应用的终端中设置环境变量。PowerShell 示例：

```powershell
$env:DEEPSEEK_API_KEY = "你的 DeepSeek API key"
$env:DEEPSEEK_BASE_URL = "https://api.deepseek.com"
$env:DEEPSEEK_MODEL = "deepseek-flash"
python app.py
```

也可复制 `.env.example` 为 `.env` 并填入配置。`.env` 已加入 Git 忽略规则。应用不会把 API key 展示在网页、错误提示或日志中。没有 API key 时使用演示 Provider。

## 项目结构

```text
app.py                     Gradio 应用入口
roleplay/                  对话编排、角色、检索、Provider 和会话
data/characters/           角色卡 JSON
data/knowledge/            各角色 Markdown 知识资料
tests/                     自动化测试
docs/                      架构、部署和演示说明
```

## 测试

```powershell
python -m pytest -q
```

核心服务不依赖 Gradio，可独立测试角色加载、检索、上下文构建、会话隔离和 API Provider 行为。

## 隐私与安全

- API key 只从环境变量或本机 `.env` 读取，不应提交到 Git。
- 对话记录保存在本机 `data/conversations.json`，该文件已加入 Git 忽略规则，不会提交到仓库。
- 浏览器使用本地存储的匿名标识关联自己的对话记录。清除浏览器站点数据后，旧记录仍在 JSON 文件中，但该浏览器将无法自动关联到原记录。
- 启用远程 API 后，发给 Provider 的用户消息、角色提示词和检索片段会传送给所配置的模型服务。

## 项目文档

- [架构说明](docs/architecture.md)
- [部署与配置](docs/deployment.md)
- [演示脚本](docs/demo-script.md)
- [实施计划](实施计划.md)
