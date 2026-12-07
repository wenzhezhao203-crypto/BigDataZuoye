from pathlib import Path

import pytest

from roleplay.characters import load_characters
from roleplay.conversations import ConversationStore, Message
from roleplay.prompts import build_system_prompt
from roleplay.providers import DeepSeekProvider, DemoProvider, LocalQwenProvider
from roleplay.retrieval import KnowledgeBase
from roleplay.service import RoleplayService


ROOT = Path(__file__).resolve().parents[1]


def make_service(provider=None):
    characters = load_characters(ROOT / "data")
    knowledge = KnowledgeBase(characters)
    return RoleplayService(characters, knowledge, provider or DemoProvider())


def test_all_characters_have_separate_knowledge_and_profiles():
    characters = load_characters(ROOT / "data")
    assert len(characters) >= 5
    assert all(character.knowledge_file.is_file() for character in characters.values())
    assert len({character.knowledge_file for character in characters.values()}) == len(characters)


def test_retrieval_is_character_scoped_and_returns_sources():
    characters = load_characters(ROOT / "data")
    knowledge = KnowledgeBase(characters)
    results = knowledge.search("lin_zhixia", "数据分析 如何拆解问题", limit=2)
    assert results
    assert all(item.chunk.character_id == "lin_zhixia" for item in results)
    assert results[0].chunk.source


def test_retrieval_uses_bm25_scores_and_ranks_matching_terms():
    characters = load_characters(ROOT / "data")
    knowledge = KnowledgeBase(characters)
    results = knowledge.search("lin_zhixia", "因果关系 相关性", limit=3)
    assert results
    assert results[0].score > 0
    assert "因果" in results[0].chunk.text or "相关" in results[0].chunk.text


def test_prompt_contains_character_boundaries_and_retrieved_notes():
    characters = load_characters(ROOT / "data")
    knowledge = KnowledgeBase(characters)
    matches = knowledge.search("lin_zhixia", "数据分析")
    prompt = build_system_prompt(characters["lin_zhixia"], matches)
    assert characters["lin_zhixia"].name in prompt
    assert "行为边界" in prompt
    assert matches[0].chunk.title in prompt


def test_service_keeps_character_conversations_separate():
    service = make_service()
    _, first, _ = service.respond("demo", "lin_zhixia", "你好")
    _, second, _ = service.respond("demo", "zhou_yuan", "你好")
    assert "林知夏" in first
    assert "周远" in second
    lin_conversation = service.conversations.get_or_create("demo", "lin_zhixia")
    assert len(lin_conversation.messages) == 2
    assert lin_conversation.messages[0].content == "你好"


def test_provider_receives_previous_turns():
    class CaptureProvider:
        name = "capture"

        def __init__(self):
            self.history = None

        def reply(self, system_prompt, history, user_message):
            self.history = history
            return "收到"

    provider = CaptureProvider()
    service = make_service(provider)
    service.respond("demo", "lin_zhixia", "第一问")
    service.respond("demo", "lin_zhixia", "第二问")
    assert [message["content"] for message in provider.history] == ["第一问", "收到"]


def test_new_and_clear_conversation():
    store = ConversationStore()
    old = store.get_or_create("u", "lin_zhixia")
    old.messages.append(Message("user", "旧内容"))
    new = store.new("u", "lin_zhixia")
    assert new.id != old.id and not new.messages
    cleared = store.clear("u", "lin_zhixia")
    assert not cleared.messages
    assert old.messages[0].content == "旧内容"


def test_conversations_are_isolated_between_users():
    store = ConversationStore()
    first_user = store.get_or_create("user-a", "lin_zhixia")
    first_user.messages.append(Message("user", "私有内容"))
    second_user = store.get_or_create("user-b", "lin_zhixia")
    assert second_user.id != first_user.id
    assert not second_user.messages
    assert store.list_for("user-b", "lin_zhixia") == [second_user]
    with pytest.raises(KeyError):
        store.select("user-b", "lin_zhixia", first_user.id)


def test_json_store_restores_conversations_and_active_id(tmp_path):
    storage_path = tmp_path / "conversations.json"
    store = ConversationStore(storage_path)
    conversation = store.get_or_create("browser-user", "lin_zhixia")
    store.append_turn(conversation, "第一轮问题", "第一轮回答")
    conversation_id = conversation.id

    restored = ConversationStore(storage_path)
    active_conversation = restored.get_or_create("browser-user", "lin_zhixia")
    assert active_conversation.id == conversation_id
    assert restored.history(active_conversation) == [
        {"role": "user", "content": "第一轮问题"},
        {"role": "assistant", "content": "第一轮回答"},
    ]
    assert restored.list_for("browser-user", "lin_zhixia")[0].id == conversation_id


def test_deepseek_provider_requires_a_key():
    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        DeepSeekProvider(api_key="")


def test_roleplay_passes_three_complete_bm25_sections(tmp_path):
    from dataclasses import replace

    character = load_characters(ROOT / "data" / "coser")["eragon"]
    knowledge_file = tmp_path / "eragon.md"
    knowledge_file.write_text(
        "# 人物资料\n\n" + "\n\n".join(
            f"## 事件 {index} 萨菲拉\n萨菲拉在场。\n\n这是事件 {index} 的结局。"
            for index in range(4)
        ),
        encoding="utf-8",
    )
    characters = {character.id: replace(character, knowledge_file=knowledge_file)}
    knowledge = KnowledgeBase(characters)

    class CaptureProvider:
        name = "capture"

        def reply(self, system_prompt, history, user_message):
            self.prompt = system_prompt
            return "收到"

    provider = CaptureProvider()
    ranked = knowledge.search(character.id, "萨菲拉", limit=4)
    service = RoleplayService(characters, knowledge, provider)
    _, _, sources = service.respond("reader", character.id, "萨菲拉")

    assert len(ranked) == 4
    assert sources == ranked[:3]
    positions = []
    for result in sources:
        assert "\n\n这是事件" in result.chunk.text
        positions.append(provider.prompt.index(result.chunk.text))
    assert positions == sorted(positions)
    assert ranked[3].chunk.title not in provider.prompt


def test_coser_cast_routes_each_character_to_its_own_adapter(monkeypatch):
    import json
    from io import BytesIO

    characters = load_characters(ROOT / "data" / "coser")
    provider = LocalQwenProvider(base_url="http://127.0.0.1:8000")
    service = RoleplayService(characters, KnowledgeBase(characters), provider)
    requests = []

    def respond(request, timeout):
        payload = json.loads(request.data)
        requests.append(payload)
        return BytesIO(json.dumps({
            "model": payload["model"],
            "choices": [{"message": {"content": "In character."}}],
        }).encode())

    monkeypatch.setattr("roleplay.providers.local_qwen.urllib.request.urlopen", respond)
    assert len(characters) == 5
    for role, character in characters.items():
        _, answer, _ = service.respond("smoke", role, "Introduce yourself.")
        assert answer == "In character."
        assert requests[-1]["model"] == f"coser-{role}"
        assert character.canonical_name in requests[-1]["messages"][0]["content"]
