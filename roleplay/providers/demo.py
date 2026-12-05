"""Local demo provider that keeps the full application usable offline."""

from roleplay.providers.base import ChatProvider


class DemoProvider:
    name = "本地演示模式"

    def reply(self, system_prompt: str, history: list[dict[str, str]], user_message: str) -> str:
        # Extract the role label from the assembled prompt for a visible local demo.
        role_line = next((line for line in system_prompt.splitlines() if line.startswith("角色：")), "角色：会客厅伙伴")
        role_name = role_line.removeprefix("角色：").split("（", 1)[0]
        if "当前没有检索到" in system_prompt:
            context = "这个问题暂时没有匹配到我的资料。"
        else:
            context = "我会结合自己的经历和知识资料来回答。"
        return (
            f"{role_name}：收到你的问题「{user_message.strip()}」。{context} "
            "现在运行在本地演示模式，角色设定、知识检索和多轮会话流程都已启用。"
        )
