# 部署与配置

## 本地运行

1. 安装 Python 3.10+。
2. 在项目根目录创建并激活虚拟环境。
3. 执行 `python -m pip install -r requirements.txt`。
4. 运行 `python app.py`，然后访问控制台显示的本机地址。

## DeepSeek 环境变量

- `DEEPSEEK_API_KEY`：本机密钥，不要提交到版本库。
- `DEEPSEEK_BASE_URL`：默认为 `https://api.deepseek.com`。
- `DEEPSEEK_MODEL`：默认为 `deepseek-flash`。
- `PORT`：Web 服务端口，默认为 `7860`。

未设置 `DEEPSEEK_API_KEY` 时应用自动使用本地演示 Provider。生产部署需在服务管理器的密钥配置中设置环境变量，并通过受控反向代理提供 HTTPS。不要把 API key 放入前端代码、命令行共享日志或截图。

对话记录保存在 `data/conversations.json`。请备份该文件以保留会话。文件已被 Git 忽略，避免把用户对话推送到代码仓库。浏览器匿名标识存于本地浏览器存储，刷新网页后会继续使用同一对话列表。

## 数据位置

角色设定在 `data/characters/`，知识 Markdown 在 `data/knowledge/`。新增角色时需添加角色 JSON 和对应知识文件，并确保 JSON 的 `knowledge_file` 指向该文件名。
