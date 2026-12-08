# 部署与配置

## 运行环境

当前 Windows 部署使用本机 NVIDIA GPU 上的 Qwen3-1.7B 4-bit 共享底座，并挂载五个独立 CoSER QLoRA 适配器。推理 API 和 Gradio 前端应分别运行。

## 本地模型 API

在 PowerShell 终端 A 中运行：

```powershell
cd D:\SFT
.\scripts\start_coser_personas.ps1
```

API 绑定到 `127.0.0.1:8000`。健康检查返回五个可用角色模型 ID：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

服务提供 OpenAI-compatible Chat Completions：`POST http://127.0.0.1:8000/v1/chat/completions`。请求的 `model` 必须是角色对应的模型 ID，例如 `coser-eragon`。服务默认仅监听本机回环地址。

## Gradio 前端

在终端 B 中启动：

```powershell
cd "C:\Users\86180\Desktop\大数据大语言模型作业"
$env:ROLEPLAY_PROVIDER = "local"
& "C:\useApp\Python\myVenv\miniOPEN\Scripts\python.exe" app.py
```

访问 `http://127.0.0.1:7860`。切换角色会选择对应模型 ID、人物角色卡、知识索引和本地 JSON 会话。要在其他 Python 环境运行，先安装 `requirements.txt` 中的依赖，再用该环境启动 `app.py`。

## Provider 配置

Gradio 按以下配置选择模型提供者：

- `ROLEPLAY_PROVIDER=local`：连接本机五适配器推理服务。可用 `LOCAL_QWEN_BASE_URL` 修改 API 地址。
- `ROLEPLAY_PROVIDER=demo`：使用固定演示回复，不调用大模型。
- `ROLEPLAY_PROVIDER=deepseek`：调用 DeepSeek。需设置 `DEEPSEEK_API_KEY`，并可选设置 `DEEPSEEK_BASE_URL` 与 `DEEPSEEK_MODEL`。未显式选择 Provider、但已设置 DeepSeek key 时，应用会自动选择 DeepSeek；否则使用演示 Provider。

API key 只从环境变量或本机 `.env` 读取。`.env` 已被 Git 忽略，不要把真实 key 填进 `.env.example`、源码、终端日志或截图。

## 数据和会话

- 角色卡：`data/coser/characters/`。
- 分角色知识资料：`data/coser/knowledge/`。
- 会话文件：`data/conversations.json`。该文件已被 Git 忽略。备份它可以保留本机聊天记录。
- BM25 对每次提问检索当前角色知识库中排名最高的最多三条正分资料，并把完整段落交给模型。

## 训练目录

Qwen3-1.7B 底座、LLaMA-Factory、五份训练集、配置和适配器位于本机 `D:\SFT`。这些模型与数据不随代码仓库分发。五角色数据准备、逐角色训练及验证见 [训练与数据说明](coser-personas.md)。
