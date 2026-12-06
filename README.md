# 星河角色会客厅

星河角色会客厅提供五位 CoSER 小说人物的多轮对话。可用本机 Qwen3-1.7B 的角色适配器生成回复，也可以用本地演示模式查看界面、会话和检索流程。

## 功能

- 五个具有独立 QLoRA 适配器的角色。切换角色时会使用对应的人物设定和适配器。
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

## 使用本地微调模型

在 PowerShell 运行 `scripts/start_coser_personas.ps1` 启动本机推理服务，在启动 Gradio 的终端设置 `$env:ROLEPLAY_PROVIDER = "local"` 后运行 `python app.py`。准备数据和训练适配器的步骤见 [CoSER 五角色训练数据](docs/coser-personas.md)。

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
data/coser/characters/     五位 CoSER 角色的角色卡 JSON
data/coser/knowledge/      各角色 Markdown 知识资料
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
