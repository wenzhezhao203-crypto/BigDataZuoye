# 系统架构

## 请求流程

1. Gradio 收到用户消息和选定角色。
2. `RoleplayService` 按当前用户和角色取得独立会话。
3. `KnowledgeBase` 只检索该角色的 Markdown 知识片段，并返回标题、文件名和相关度。
4. `build_system_prompt` 合并角色卡、行为边界和检索结果。
5. Provider 接收系统提示词、有限长度的历史消息和当前问题。
6. 回复进入当前角色会话，界面更新聊天记录并展示检索来源。

## 模块边界

- `roleplay/characters.py` 读取并校验角色卡。
- `roleplay/retrieval.py` 实现按角色隔离的 BM25 检索，返回知识片段、来源和 BM25 分数。
- `roleplay/prompts.py` 组装角色约束和知识上下文。
- `roleplay/conversations.py` 管理 JSON 持久化会话、消息和活跃会话索引。
- `roleplay/providers/` 提供演示、DeepSeek 和本地 Qwen。使用本地 Qwen 时，角色卡里的 `model_id` 会选中推理服务中的独立适配器。
- `roleplay/service.py` 编排检索、提示词、Provider 和会话记忆。
- `app.py` 实现 Gradio UI 和回调。

## 当前设计边界

会话数据保存在 `data/conversations.json`，以会话 ID 区分记录，并保留用户与角色归属、消息、主题和活跃会话索引。文件以原子替换方式更新。浏览器用 `gr.BrowserState` 在本地存储匿名用户标识，刷新或服务重启后可找回该用户的历史会话。该 JSON 文件已加入 Git 忽略规则。

检索采用按角色独立索引的 BM25。中文使用单字、二字和三字片段，英文使用词项，BM25 使用 `k1=1.5` 和 `b=0.75`。五个 CoSER 角色分别微调。推理服务共用一个 Qwen3-1.7B 底座，按模型 ID 切换适配器。
