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
- `roleplay/retrieval.py` 实现中文字符 n-gram 与英文词项的轻量本地检索。
- `roleplay/prompts.py` 组装角色约束和知识上下文。
- `roleplay/conversations.py` 管理 JSON 持久化会话、消息和活跃会话索引。
- `roleplay/providers/` 定义演示 Provider 和 DeepSeek OpenAI-compatible Provider。
- `roleplay/service.py` 编排检索、提示词、Provider 和会话记忆。
- `app.py` 实现 Gradio UI 和回调。

## 当前设计边界

会话数据保存在 `data/conversations.json`，以会话 ID 区分记录，并保留用户与角色归属、消息、主题和活跃会话索引。文件以原子替换方式更新。浏览器用 `gr.BrowserState` 在本地存储匿名用户标识，刷新或服务重启后可找回该用户的历史会话。该 JSON 文件已加入 Git 忽略规则。

检索采用无外部模型依赖的关键词相关度基线。模型微调不属于当前版本，后续训练模型可通过 Provider 接口接入。
