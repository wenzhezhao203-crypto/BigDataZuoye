"""Check trained adapters through the app's normal roleplay service."""

import argparse
import json
from pathlib import Path
from urllib.request import urlopen

from roleplay.characters import load_characters
from roleplay.providers import LocalQwenProvider
from roleplay.retrieval import KnowledgeBase
from roleplay.service import RoleplayService


QUESTIONS = {
    "harry_dresden": "哈里，我在芝加哥遇到一件怪事，准备请你调查。你需要先问我什么？",
    "rose_hathaway": "罗丝，莉萨今天想一个人待着。我该怎么关心她？",
    "eragon": "伊拉贡，第一次发现萨菲拉能和你心灵交流时，你怎么做的？",
    "sookie_stackhouse": "苏琪，在梅洛特餐吧听到太多人的想法时，你怎么应付？",
    "aelin": "瑟莱娜，如果萨姆想赢得你的信任，你会对他说什么？",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("D:/SFT"))
    args = parser.parse_args()
    characters = load_characters(Path(__file__).resolve().parents[1] / "data" / "coser")
    provider = LocalQwenProvider()
    with urlopen(f"{provider.base_url}/v1/models", timeout=15) as response:
        model_ids = {item["id"] for item in json.load(response)["data"]}
    if model_ids != {character.model_id for character in characters.values()}:
        raise RuntimeError(f"Unexpected role models: {model_ids}")
    service = RoleplayService(characters, KnowledgeBase(characters), provider)
    outputs = {}
    for role, question in QUESTIONS.items():
        _, answer, sources = service.respond("smoke-test", role, question)
        outputs[role] = {"model": characters[role].model_id, "question": question, "answer": answer,
                         "sources": [item.chunk.title for item in sources]}
        print(f"Verified {role}", flush=True)
    report = args.root / "outputs" / "personas" / "app-smoke-test.json"
    report.write_text(json.dumps(outputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
