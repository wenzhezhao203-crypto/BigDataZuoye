"""Gradio entry point for the multi-character roleplay system."""

from __future__ import annotations

import os
import uuid
from html import escape
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

from roleplay.characters import Character, load_characters
from roleplay.retrieval import KnowledgeBase, SearchResult
from roleplay.providers import DemoProvider, DeepSeekProvider, LocalQwenProvider, ProviderError
from roleplay.service import RoleplayService


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
CHARACTERS = load_characters(BASE_DIR / "data")
KNOWLEDGE = KnowledgeBase(CHARACTERS)
provider_mode = os.getenv("ROLEPLAY_PROVIDER", "").strip().lower()
if provider_mode == "local":
    PROVIDER = LocalQwenProvider()
elif provider_mode == "deepseek" or (not provider_mode and os.getenv("DEEPSEEK_API_KEY")):
    PROVIDER = DeepSeekProvider()
else:
    PROVIDER = DemoProvider()
SERVICE = RoleplayService(
    CHARACTERS,
    KNOWLEDGE,
    PROVIDER,
    conversation_path=BASE_DIR / "data" / "conversations.json",
)

CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Serif+SC:wght@400;500;600;700&display=swap');
:root { --ink:#152625; --muted:#697a74; --paper:#f4f3ed; --panel:#fbfaf6; --line:#dce2d9; --green:#176b56; --mint:#d8ebe0; }
body, .gradio-container { background:var(--paper) !important; color:var(--ink) !important; font-family:'DM Sans','Noto Serif SC',sans-serif !important; }
.gradio-container { max-width:1240px !important; margin:0 auto !important; }
.hero { padding:32px 0 22px; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; align-items:flex-end; gap:24px; }
.eyebrow { color:var(--green); font-size:11px; font-weight:700; letter-spacing:.18em; text-transform:uppercase; }
.hero h1 { font-family:'Noto Serif SC',serif; font-size:36px; line-height:1.2; margin:8px 0 8px; letter-spacing:-.04em; }
.hero p { margin:0; color:var(--muted); font-size:14px; }
.live { border:1px solid var(--line); background:var(--panel); border-radius:999px; padding:9px 14px; font-size:12px; color:var(--muted); white-space:nowrap; }
.live i { display:inline-block; width:7px; height:7px; border-radius:50%; background:#56a77f; margin-right:8px; }
.character-card { background:linear-gradient(145deg,#e4eee7,#d5e6dc); border:1px solid #c9dbd0; padding:20px; border-radius:16px; min-height:152px; }
.character-card h2 { font-family:'Noto Serif SC',serif; margin:4px 0 8px; font-size:23px; }
.character-card p { color:#4f655b; font-size:13px; line-height:1.7; margin:0; }
.character-tag { color:#176b56; font-size:11px; letter-spacing:.12em; font-weight:700; }
.side-title { font-size:11px; font-weight:700; color:#718079; letter-spacing:.14em; margin:18px 0 8px; }
.sources { background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:14px; color:var(--muted); font-size:12px; line-height:1.65; }
.source-item { padding:8px 0; border-bottom:1px solid #e8ebe5; }
.source-item:last-child { border:0; padding-bottom:0; }
.source-item strong { color:var(--ink); display:block; font-size:12px; }
.source-item span { color:#718079; }
.chatbot { border:1px solid var(--line) !important; border-radius:18px !important; background:var(--panel) !important; }
button.primary { background:var(--green) !important; border-color:var(--green) !important; }
footer { display:none !important; }
@media (max-width:700px) { .hero { align-items:flex-start; flex-direction:column; } .hero h1 { font-size:30px; } }
"""


def _character_card(character_id: str) -> str:
    character = CHARACTERS[character_id]
    domains = " · ".join(character.knowledge_domains)
    return (
        f'<div class="character-card"><div class="character-tag">{escape(character.title)}</div>'
        f'<h2>{escape(character.name)}</h2><p>{escape(character.tagline)}<br>{escape(domains)}</p></div>'
    )


def _sources_html(sources: list[SearchResult]) -> str:
    if not sources:
        return '<div class="sources">发送问题后，这里会显示与当前问题相关的角色资料。</div>'
    entries = "".join(
        f'<div class="source-item"><strong>{escape(item.chunk.title)}</strong>'
        f'<span>{escape(item.chunk.source)} · 相关度 {item.score:.2f}</span></div>'
        for item in sources
    )
    return f'<div class="sources">{entries}</div>'


def _history(character_id: str, user_id: str) -> list[dict[str, str]]:
    conversation = SERVICE.conversations.get_or_create(user_id, character_id)
    if not conversation.messages:
        return [{"role": "assistant", "content": CHARACTERS[character_id].greeting}]
    return SERVICE.conversations.history(conversation)


def _session_choices(character_id: str, user_id: str):
    conversations = SERVICE.conversations.list_for(user_id, character_id)
    return [
        (" · ".join((conversation.topic[:32] or "新会话", conversation.id[:8])), conversation.id)
        for conversation in conversations
    ]


def _select_character(character_id: str, user_id: str):
    conversation = SERVICE.conversations.get_or_create(user_id, character_id)
    return (
        _character_card(character_id), _history(character_id, user_id), _sources_html([]), gr.update(value=""),
        gr.update(choices=_session_choices(character_id, user_id), value=conversation.id),
    )


def _initialize(character_id: str, user_id: str):
    user_id = user_id or uuid.uuid4().hex
    conversation = SERVICE.conversations.get_or_create(user_id, character_id)
    return (
        _history(character_id, user_id),
        gr.update(choices=_session_choices(character_id, user_id), value=conversation.id),
        user_id,
    )


def _new_chat(character_id: str, user_id: str):
    conversation = SERVICE.conversations.new(user_id, character_id)
    return _history(character_id, user_id), _sources_html([]), gr.update(choices=_session_choices(character_id, user_id), value=conversation.id)


def _clear_chat(character_id: str, user_id: str):
    conversation = SERVICE.conversations.clear(user_id, character_id)
    return _history(character_id, user_id), _sources_html([]), gr.update(choices=_session_choices(character_id, user_id), value=conversation.id)


def _select_session(session_id: str, character_id: str, user_id: str):
    if not session_id:
        return _history(character_id, user_id)
    conversation = SERVICE.conversations.select(user_id, character_id, session_id)
    messages = SERVICE.conversations.history(conversation)
    return messages or [{"role": "assistant", "content": CHARACTERS[character_id].greeting}]


def _send_message(message: str, character_id: str, user_id: str):
    if not message or not message.strip():
        return "", _history(character_id, user_id), _sources_html([]), gr.update(choices=_session_choices(character_id, user_id))
    try:
        conversation, _, sources = SERVICE.respond(user_id, character_id, message)
        return "", SERVICE.conversations.history(conversation), _sources_html(sources), gr.update(choices=_session_choices(character_id, user_id), value=conversation.id)
    except ProviderError as exc:
        conversation = SERVICE.conversations.get_or_create(user_id, character_id)
        SERVICE.conversations.append_turn(conversation, message.strip(), str(exc))
        current = SERVICE.conversations.history(conversation)
        return "", current, _sources_html([]), gr.update(choices=_session_choices(character_id, user_id), value=conversation.id)
    except Exception:
        # Do not leak stack traces or configuration values into the chat.
        conversation = SERVICE.conversations.get_or_create(user_id, character_id)
        SERVICE.conversations.append_turn(conversation, message.strip(), "处理消息时遇到问题，请重试。")
        current = SERVICE.conversations.history(conversation)
        return "", current, _sources_html([]), gr.update(choices=_session_choices(character_id, user_id), value=conversation.id)


def build_app() -> gr.Blocks:
    choices = [(f"{character.name} · {character.title}", character_id) for character_id, character in CHARACTERS.items()]
    initial_id = next(iter(CHARACTERS))
    with gr.Blocks(title="星河角色会客厅", theme=gr.themes.Base(), css=CSS) as demo:
        user_state = gr.BrowserState(default_value="", storage_key="roleplay-user-id")
        gr.HTML(
            '<div class="hero"><div><div class="eyebrow">PERSONA · KNOWLEDGE · CONVERSATION</div>'
            '<h1>星河角色会客厅</h1><p>选一位伙伴，沿着TA的故事与知识继续聊下去。</p></div>'
            f'<div class="live"><i></i>{escape(PROVIDER.name)}</div></div>'
        )
        with gr.Row(equal_height=False):
            with gr.Column(scale=7, min_width=420):
                character = gr.Dropdown(choices=choices, value=initial_id, label="选择角色", elem_id="character-select")
                sessions = gr.Dropdown(choices=[], label="历史会话", interactive=True)
                chatbot = gr.Chatbot(value=[{"role": "assistant", "content": CHARACTERS[initial_id].greeting}], type="messages", height=500, show_label=False, elem_classes=["chatbot"], allow_tags=False)
                with gr.Row():
                    textbox = gr.Textbox(placeholder="写下你想聊的事……", show_label=False, scale=8, container=False, lines=1)
                    send = gr.Button("发送", variant="primary", scale=1)
                with gr.Row():
                    new_button = gr.Button("新建会话", size="sm")
                    clear_button = gr.Button("清空当前会话", size="sm", variant="secondary")
            with gr.Column(scale=4, min_width=260):
                card = gr.HTML(_character_card(initial_id))
                gr.HTML('<div class="side-title">KNOWLEDGE NOTES</div>')
                sources = gr.HTML(_sources_html([]))
                gr.Markdown(
                    "**会话说明**\n\n切换角色会回到该角色最近使用的会话，可从历史会话列表中切换旧记录。清空会移除当前会话内容。\n\n**运行模式**\n\n"
                    + (
                        "当前连接本地 Qwen3-0.6B。"
                        if isinstance(PROVIDER, LocalQwenProvider)
                        else "当前连接 DeepSeek API。"
                        if isinstance(PROVIDER, DeepSeekProvider)
                        else "当前为本地演示模式，可配置 ROLEPLAY_PROVIDER 启用本地 Qwen。"
                    )
                )
        demo.load(_initialize, inputs=[character, user_state], outputs=[chatbot, sessions, user_state])
        character.change(_select_character, inputs=[character, user_state], outputs=[card, chatbot, sources, textbox, sessions])
        sessions.input(_select_session, inputs=[sessions, character, user_state], outputs=chatbot)
        send.click(_send_message, inputs=[textbox, character, user_state], outputs=[textbox, chatbot, sources, sessions])
        textbox.submit(_send_message, inputs=[textbox, character, user_state], outputs=[textbox, chatbot, sources, sessions])
        new_button.click(_new_chat, inputs=[character, user_state], outputs=[chatbot, sources, sessions])
        clear_button.click(_clear_chat, inputs=[character, user_state], outputs=[chatbot, sources, sessions])
    return demo


if __name__ == "__main__":
    build_app().launch(server_name="127.0.0.1", server_port=int(os.getenv("PORT", "7860")))
