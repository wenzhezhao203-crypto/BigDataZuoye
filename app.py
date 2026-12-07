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
CHARACTERS = load_characters(BASE_DIR / "data" / "coser")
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
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=DM+Serif+Display&family=Noto+Serif+SC:wght@400;500;600;700&display=swap');
:root { --night:#101817; --night-2:#151f1d; --panel:#192421; --panel-2:#202d29; --line:#2c3c36; --ink:#e9eee8; --muted:#91a198; --moss:#98b49d; --gold:#c7a66a; --gold-soft:#e0c48b; --shadow:0 24px 70px rgba(0,0,0,.22); }
html, body { min-height:100%; background:var(--night) !important; }
body, .gradio-container { background:radial-gradient(ellipse at 48% -12%,rgba(119,151,126,.14),transparent 43%),var(--night) !important; color:var(--ink) !important; font-family:'DM Sans','Noto Serif SC',sans-serif !important; }
.gradio-container { max-width:1600px !important; margin:0 auto !important; padding:0 34px 28px !important; }
header { display:none !important; }
.topbar { height:78px; display:flex; align-items:center; justify-content:space-between; border-bottom:1px solid rgba(201,219,207,.12); margin-bottom:24px; }
.brand { display:flex; align-items:center; gap:13px; }
.brand-mark { width:35px; height:35px; display:grid; place-items:center; border:1px solid rgba(199,166,106,.55); border-radius:50% 50% 46% 46%; color:var(--gold-soft); font-family:'DM Serif Display',serif; font-size:20px; box-shadow:inset 0 0 18px rgba(199,166,106,.1); }
.brand-name { color:var(--ink); font-family:'DM Serif Display','Noto Serif SC',serif; font-size:18px; letter-spacing:.02em; }
.brand-sub { color:#77877f; font-size:9px; letter-spacing:.22em; margin-top:2px; }
.topbar-right { display:flex; align-items:center; gap:14px; }
.top-note { color:#75877e; font-size:11px; letter-spacing:.04em; }
.live { display:inline-flex; align-items:center; border:1px solid #30433a; background:#17221e; border-radius:999px; padding:8px 12px; font-size:11px; color:#c0cec4; white-space:nowrap; }
.live i { display:inline-block; width:6px; height:6px; border-radius:50%; background:#9ec49f; box-shadow:0 0 10px #83b887; margin-right:8px; }
.layout-row { gap:20px !important; align-items:stretch !important; }
.rail, .insight-rail { min-width:250px !important; }
.rail { background:linear-gradient(180deg,rgba(28,41,36,.84),rgba(20,30,27,.72)); border:1px solid rgba(148,177,153,.14); border-radius:20px; padding:18px !important; box-shadow:var(--shadow); }
.main-stage { min-width:420px !important; }
.insight-rail { padding:4px 0 0 2px !important; }
.section-kicker { color:#90a79a; font-size:9px; letter-spacing:.2em; font-weight:700; text-transform:uppercase; margin:2px 0 11px; }
.rail .role-picker { --input-background-fill:#202d28; --input-background-fill-focus:#25362e; --input-border-color-focus:#c7a66a; background:transparent !important; border:0 !important; }
.rail .role-picker .wrap { border-color:#43594c; border-radius:10px; min-height:42px; }
.rail .role-picker label { color:#c5d1c8; }
.rail [role=listbox] { border-color:#43594c; }
.character-card { position:relative; overflow:hidden; margin:12px 0 16px; padding:19px 17px 17px; min-height:175px; border:1px solid rgba(199,166,106,.24); border-radius:16px; background:radial-gradient(circle at 88% 14%,rgba(199,166,106,.16),transparent 35%),linear-gradient(145deg,#24332d,#18221f 72%); }
.character-card:after { content:''; position:absolute; right:-33px; bottom:-77px; width:160px; height:160px; border:1px solid rgba(199,166,106,.2); border-radius:50%; box-shadow:0 0 0 16px rgba(199,166,106,.025),0 0 0 34px rgba(199,166,106,.02); }
.identity-row { display:flex; align-items:center; gap:12px; position:relative; z-index:1; }
.character-seal { width:52px; height:52px; flex:0 0 52px; display:grid; place-items:center; border:1px solid rgba(222,196,139,.56); border-radius:50%; background:radial-gradient(circle,rgba(206,176,118,.16),rgba(20,31,27,.6)); color:#ecd8a8; font-family:'DM Serif Display','Noto Serif SC',serif; font-size:23px; box-shadow:inset 0 0 15px rgba(204,176,118,.13); }
.character-tag { color:var(--gold-soft); font-size:9px; letter-spacing:.13em; font-weight:700; text-transform:uppercase; }
.character-card h2 { color:#f0eee5; font-family:'DM Serif Display','Noto Serif SC',serif; margin:3px 0 0; font-size:23px; font-weight:400; }
.character-card p { position:relative; z-index:1; color:#a9b8ad; font-size:12px; line-height:1.75; margin:15px 0 0; max-width:280px; }
.domain-list { position:relative; z-index:1; display:flex; flex-wrap:wrap; gap:6px; margin-top:12px; }
.domain-chip { border:1px solid rgba(145,169,149,.19); color:#a9b9ad; background:rgba(13,22,19,.28); padding:4px 8px; border-radius:999px; font-size:9px; }
.welcome-line { color:#809187; font-size:11px; margin:4px 0 14px; }
.session-tools { display:flex; gap:8px; margin:7px 0 2px; }
.thread-pill { color:#82938a; font-size:10px; padding:11px 12px; border:1px solid rgba(145,169,149,.13); border-radius:12px; background:rgba(8,14,12,.15); line-height:1.5; }
.chat-heading { display:flex; justify-content:space-between; align-items:center; padding:5px 2px 14px; border-bottom:1px solid rgba(201,219,207,.11); margin-bottom:13px; }
.chat-heading-title { font-family:'DM Serif Display','Noto Serif SC',serif; font-size:21px; color:#e7ede6; }
.chat-heading-sub { color:#82938a; font-size:10px; margin-top:3px; }
.chat-presence { color:#aab9ae; display:flex; align-items:center; gap:7px; font-size:10px; }
.chat-presence b { width:6px; height:6px; background:#9fc29b; border-radius:50%; display:inline-block; box-shadow:0 0 9px #8bac87; }
.chatbot { --body-text-color:#fff; --body-text-color-subdued:#c5d1c8; --color-text-link:#efd39b; --background-fill-secondary:#25332c; border:1px solid rgba(152,180,157,.16) !important; border-radius:19px !important; background:linear-gradient(155deg,rgba(27,39,35,.98),rgba(19,29,26,.98)) !important; box-shadow:var(--shadow); }
.chatbot .message { font-size:14px !important; line-height:1.8 !important; }
.chatbot .message.user { background:linear-gradient(135deg,#294239,#22372f) !important; border:1px solid rgba(153,188,158,.16) !important; border-radius:17px 17px 5px 17px !important; }
.chatbot .message.bot { background:rgba(33,45,40,.8) !important; border:1px solid rgba(199,166,106,.13) !important; border-radius:17px 17px 17px 5px !important; }
.chatbot .message, .chatbot .message :is(p, li, strong, em, blockquote, code, h1, h2, h3, h4, th, td) { color:#fff !important; }
.chatbot .message a { color:#efd39b !important; }
.composer { padding:10px; margin-top:12px; border:1px solid rgba(152,180,157,.19); background:#19231f; border-radius:16px; box-shadow:0 12px 35px rgba(0,0,0,.17); }
.composer textarea { background:#faf7ee !important; color:#000 !important; caret-color:#000; -webkit-text-fill-color:#000; border:1px solid #d7d0bf !important; border-radius:10px; font-size:14px !important; }
.composer textarea:focus { outline:2px solid var(--gold); outline-offset:2px; }
.composer textarea::placeholder { color:#5c675f; -webkit-text-fill-color:#5c675f; }
.composer button { border-radius:12px !important; min-height:42px !important; }
button.primary { background:linear-gradient(135deg,#c5a66d,#a98852) !important; border:1px solid #d4b77d !important; color:#17201b !important; font-weight:700 !important; }
button.primary:hover { filter:brightness(1.08); }
.session-tools button { border-radius:10px !important; }
.sources { background:linear-gradient(145deg,#192420,#151e1b); border:1px solid rgba(152,180,157,.17); border-radius:15px; padding:13px 14px; color:#94a49a; font-size:11px; line-height:1.7; }
.source-item { padding:9px 0; border-bottom:1px solid rgba(190,210,192,.1); }
.source-item:last-child { border:0; padding-bottom:0; }
.source-item strong { color:#d5dfd5; display:block; font-size:11px; font-weight:600; }
.source-item span { color:#82948a; font-size:9px; }
.insight-title { color:#d6ddcf; font-family:'DM Serif Display','Noto Serif SC',serif; font-size:17px; margin:4px 0 10px; }
.insight-copy { color:#84958a; font-size:10px; line-height:1.7; }
.character-profile { margin-top:22px; }
.character-profile-copy { margin:0; padding:14px 16px; background:#17211e; border:1px solid rgba(152,180,157,.18); border-radius:14px; color:#d5dfd5; font-size:13px; line-height:1.85; white-space:pre-line; }
.footer-note { color:#96a89d; font-size:11px; line-height:1.6; margin-top:16px; padding-top:12px; border-top:1px solid rgba(201,219,207,.09); }
footer { display:none !important; }
@media (max-width:1150px) { .insight-rail { display:none !important; } .rail { min-width:240px !important; } }
@media (max-width:760px) { .gradio-container { padding:0 12px 18px !important; } .topbar { height:65px; margin-bottom:14px; } .top-note { display:none; } .layout-row { gap:12px !important; } .rail { min-width:100% !important; } .main-stage { min-width:100% !important; } .chatbot { height:56vh !important; min-height:370px !important; } .brand-name { font-size:16px; } }
"""


def _character_card(character_id: str) -> str:
    character = CHARACTERS[character_id]
    initials = character.name[:1]
    domains = "".join(f'<span class="domain-chip">{escape(domain)}</span>' for domain in character.knowledge_domains)
    return (
        f'<div class="character-card"><div class="identity-row"><div class="character-seal">{escape(initials)}</div>'
        f'<div><div class="character-tag">{escape(character.title)}</div><h2>{escape(character.name)}</h2></div></div>'
        f'<p>{escape(character.tagline)}</p><div class="domain-list">{domains}</div></div>'
    )


def _chat_heading(character_id: str) -> str:
    character = CHARACTERS[character_id]
    return (
        f'<div><div class="chat-heading-title">与 {escape(character.name)} 对话</div>'
        f'<div class="chat-heading-sub">{escape(character.tagline)}</div></div>'
    )


def _character_profile(character_id: str) -> str:
    section = KNOWLEDGE.get_section(character_id, "身份与性格")
    description = section.text if section else CHARACTERS[character_id].background
    return (
        '<section class="character-profile">'
        '<h2 class="insight-title">身份与性格</h2>'
        f'<p class="character-profile-copy">{escape(description)}</p></section>'
    )


def _sources_html(sources: list[SearchResult]) -> str:
    if not sources:
        return '<div class="sources">发送问题后，这里会显示与当前问题相关的角色资料。</div>'
    entries = "".join(
        f'<div class="source-item"><strong>{escape(item.chunk.title)}</strong>'
        f'<span>{escape(item.chunk.source)} · BM25 {item.score:.2f}</span></div>'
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
        _character_card(character_id), _chat_heading(character_id), _history(character_id, user_id), _sources_html([]), gr.update(value=""),
        gr.update(choices=_session_choices(character_id, user_id), value=conversation.id),
        _character_profile(character_id),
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
    initial_id = "harry_dresden"
    palette = {
        "body_text_color": "#eef2ed",
        "body_text_color_subdued": "#aebdb3",
        "background_fill_primary": "#192421",
        "background_fill_secondary": "#293b32",
        "block_background_fill": "#192421",
        "block_border_color": "#34463c",
        "block_label_text_color": "#c5d1c8",
        "border_color_primary": "#43594c",
        "color_accent_soft": "#30483b",
        "button_secondary_background_fill": "#202d28",
        "button_secondary_background_fill_hover": "#304238",
        "button_secondary_text_color": "#e2eae3",
        "button_secondary_border_color": "#43594c",
    }
    theme = gr.themes.Base().set(**palette, **{f"{key}_dark": value for key, value in palette.items()})
    with gr.Blocks(title="星河角色会客厅", theme=theme, css=CSS) as demo:
        user_state = gr.BrowserState(default_value="", storage_key="roleplay-user-id")
        gr.HTML(
            '<div class="topbar"><div class="brand"><div class="brand-mark">✦</div><div>'
            '<div class="brand-name">星河会客厅</div><div class="brand-sub">PERSONA · STORIES · CONVERSATION</div></div></div>'
            '<div class="topbar-right"><div class="top-note">一场由角色与记忆共同延续的对话</div>'
            f'<div class="live"><i></i>{escape(PROVIDER.name)}</div></div></div>'
        )
        with gr.Row(equal_height=False, elem_classes=["layout-row"]):
            with gr.Column(scale=3, min_width=245, elem_classes=["rail"]):
                gr.HTML('<div class="section-kicker">Character directory</div>')
                gr.HTML('<div class="welcome-line">选择一位伙伴，进入 TA 的故事。</div>')
                character = gr.Dropdown(choices=choices, value=initial_id, label="当前角色",
                                        elem_id="character-select", elem_classes=["role-picker"], container=False)
                card = gr.HTML(_character_card(initial_id))
                sessions = gr.Dropdown(choices=[], label="历史会话", interactive=True,
                                       elem_id="session-select", elem_classes=["role-picker"], container=False)
                with gr.Row(elem_classes=["session-tools"]):
                    new_button = gr.Button("＋ 新对话", size="sm")
                    clear_button = gr.Button("清空", size="sm", variant="secondary")
                gr.HTML('<div class="thread-pill">对话按角色分别保存。刷新页面后，历史会话仍可继续。</div>')

            with gr.Column(scale=7, min_width=420, elem_classes=["main-stage"]):
                with gr.Row(elem_classes=["chat-heading"]):
                    heading = gr.HTML(_chat_heading(initial_id))
                    gr.HTML('<div class="chat-presence"><b></b>在这里，故事继续</div>')
                chatbot = gr.Chatbot(
                    value=[{"role": "assistant", "content": CHARACTERS[initial_id].greeting}],
                    type="messages",
                    height=590,
                    show_label=False,
                    elem_classes=["chatbot"],
                    allow_tags=False,
                )
                with gr.Row(elem_classes=["composer"]):
                    textbox = gr.Textbox(
                        placeholder="写下一句话，让对话继续……",
                        show_label=False,
                        scale=8,
                        container=False,
                        lines=2,
                        max_lines=5,
                    )
                    send = gr.Button("发送　↗", variant="primary", scale=1)

            with gr.Column(scale=3, min_width=245, elem_classes=["insight-rail"]):
                gr.HTML('<div class="section-kicker">Knowledge traces</div>')
                gr.HTML('<div class="insight-title">这次对话的线索</div>')
                gr.HTML('<div class="insight-copy">角色资料会在相关时进入回复上下文。这里展示本轮实际命中的片段。</div>')
                sources = gr.HTML(_sources_html([]))
                profile = gr.HTML(_character_profile(initial_id))
                gr.HTML(
                    '<div class="footer-note">会话记录保存在本机。连接远程模型时，当前问题、上下文与命中的资料会发送给所配置的模型服务。</div>'
                )
        demo.load(_initialize, inputs=[character, user_state], outputs=[chatbot, sessions, user_state])
        character.change(_select_character, inputs=[character, user_state], outputs=[card, heading, chatbot, sources, textbox, sessions, profile])
        sessions.input(_select_session, inputs=[sessions, character, user_state], outputs=chatbot)
        send.click(_send_message, inputs=[textbox, character, user_state], outputs=[textbox, chatbot, sources, sessions])
        textbox.submit(_send_message, inputs=[textbox, character, user_state], outputs=[textbox, chatbot, sources, sessions])
        new_button.click(_new_chat, inputs=[character, user_state], outputs=[chatbot, sources, sessions])
        clear_button.click(_clear_chat, inputs=[character, user_state], outputs=[chatbot, sources, sessions])
    return demo


if __name__ == "__main__":
    build_app().launch(server_name="127.0.0.1", server_port=int(os.getenv("PORT", "7860")))
