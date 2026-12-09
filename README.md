# 星河角色会客厅

一个基于 Gradio 的多角色对话系统。当前提供五个 CoSER 角色，各自有角色设定、分主题知识资料和独立的 Qwen3-1.7B QLoRA 适配器。选择角色后，系统按该角色的 BM25 知识结果、提示词和适配器生成回复。

## 当前角色

- Harry Dresden，芝加哥巫师侦探
- Rose Hathaway，达姆菲尔守护者学员
- Eragon，龙骑士
- Sookie Stackhouse，具有读心能力的餐吧招待
- Aelin / Celaena Sardothien，刺客公会成员

角色卡在 data/coser/characters/，身份、关系、能力和分条经历在 data/coser/knowledge/。资料卡包含整部作品的情节内容，具体时期以当前角色卡和对话为准。对话测试、样本范围及已知效果记录见 [CoSER 五角色说明](docs/coser-personas.md) 和 [连续对话评测](docs/dialogue-evaluation.md)。

## 本地运行

训练和模型服务需要 Windows、NVIDIA GPU、CUDA PyTorch、LLaMA-Factory、bitsandbytes，以及放在 D:\SFT 的模型和适配器。训练部署环境已在本机准备好，细节见 D:\SFT\README.md。

**终端 A 启动模型 API**

```powershell
cd "C:\Users\86180\Desktop\大数据大语言模型作业"
.\scripts\start_coser_personas.ps1
```

API 绑定到 127.0.0.1:8000。检查服务：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

**终端 B 启动 Gradio**

```powershell
cd "C:\Users\86180\Desktop\大数据大语言模型作业"
$env:ROLEPLAY_PROVIDER = "local"
& "C:\useApp\Python\myVenv\miniOPEN\Scripts\python.exe" app.py
```

打开 http://127.0.0.1:7860。页面的角色选择会路由到五个独立模型 ID。需要其他 Python 环境时，先执行 python -m pip install -r requirements.txt，再用该环境的 Python 启动 app.py。

## 对话、检索与会话

- 每位角色使用单独的 BM25 知识索引。中文以单字、二字和三字片段分词，英文按词项分词。
- 每次提问取当前角色排名最高的最多三个正分资料段落，按排名顺序将每段标题和完整正文传入系统提示词；命中不足三段时只传实际命中的段落。
- 系统提示词包含当前角色身份、资料卡背景、表达风格、边界和检索结果。对话历史随用户问题传给模型。
- 会话以本机 data/conversations.json 保存，按浏览器标识、角色和会话 ID 区分。该文件已加入 Git 忽略规则。
- 五个角色适配器共用 Qwen3-1.7B 底座，推理时依据角色卡中的 model_id 切换适配器。

## 其他运行模式

没有模型 API 时可用演示 Provider 查看界面、检索和会话流程：

```powershell
$env:ROLEPLAY_PROVIDER = "demo"
python app.py
```

DeepSeek Provider 需要在启动终端设置 DEEPSEEK_API_KEY、DEEPSEEK_BASE_URL 和 DEEPSEEK_MODEL。示例文件只有空值。API key 应只放在本机环境变量或 .env 中。

## 测试

```powershell
& "C:\useApp\Python\myVenv\miniOPEN\Scripts\python.exe" -m pytest -q
```

目前测试覆盖角色加载、知识检索及来源、提示词、对话记忆、JSON 持久化、用户隔离、Provider 与五个适配器路由。

## 数据和凭据安全

- 不要把 API key、D:\SFT 模型权重、适配器、原始 CoSER 书籍数据、抽取训练集或聊天记录提交到仓库。
- 角色对话记录保存在 data/conversations.json，浏览器使用本地存储的匿名 ID 找回会话。
- 远程 Provider 会收到当前问题、对话上下文、角色提示词和命中的资料。使用本地 Qwen 时这些内容发给本机 127.0.0.1 模型 API。
- CoSER 来源与用途说明见 [Hugging Face CoSER](https://huggingface.co/datasets/Neph0s/CoSER)。

## 其他文档

- [项目代码与微调讲解](docs/项目代码与微调讲解.md)
- [架构说明](docs/architecture.md)
- [部署说明](docs/deployment.md)
- [训练数据与角色资料](docs/coser-personas.md)
- [连续对话评测](docs/dialogue-evaluation.md)
- [演示脚本](docs/demo-script.md)
- [实施计划](实施计划.md)
