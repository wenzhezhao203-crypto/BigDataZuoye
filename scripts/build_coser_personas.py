"""Build five separate ShareGPT datasets from CoSER per-book JSON files."""

import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path

from tokenizers import Tokenizer


ROOT = Path(__file__).resolve().parents[1]
BOOK_DIR = ROOT / "datasets" / "coser_books"
OUTPUT = ROOT / "datasets" / "coser_personas"
MODEL = ROOT / "models" / "Qwen3-1.7B"
SEED = 42
TRAIN_COUNT = 1000
VALIDATION_COUNT = 20
MAX_TOKENS = 1024
ROLES = {
    ("The Dresden Files", "Harry Dresden"): "harry_dresden",
    ("Vampire Academy", "Rose Hathaway"): "rose_hathaway",
    ("The Inheritance Cycle", "Eragon"): "eragon",
    ("Sookie Stackhouse", "Sookie Stackhouse"): "sookie_stackhouse",
    ("Throne of Glass", "Aelin Ashryver Whitethorn Galathynius"): "aelin",
}
SPECIAL_TOKEN = re.compile(r"<\|[^<>]+\|>")


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def short_text(value, words):
    return " ".join((value or "").split()[:words])


def visible_text(text):
    return " ".join(re.sub(r"\[[^\]]*\]", "", text).split())


def speech_key(text):
    return " ".join(re.findall(r"\w+", re.sub(r"\([^)]*\)", "", text).casefold()))


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def candidates(tokenizer):
    groups = defaultdict(list)
    books = sorted(BOOK_DIR.glob("*.json"))
    for book in books:
        series = re.search(r"\(([^()]*)\s*,\s*#", book.stem)
        if not series:
            continue
        book_roles = {name: slug for (collection, name), slug in ROLES.items()
                      if collection == series[1]}
        if not book_roles:
            continue
        data = json.loads(book.read_text(encoding="utf-8-sig"))
        profiles = data["character_datasets"]
        for plot_index, plot in enumerate(data["plots"]):
            held_out = plot_index >= data["split_plot_index"]
            for scene_index, scene in enumerate(plot.get("conversation") or []):
                if scene.get("truncated_for_safety_concerns"):
                    continue
                dialogue = [(item["character"], visible_text(item["message"]))
                            for item in scene.get("dialogues") or []]
                scene_hash = digest("\n".join(f"{actor}: {line}".casefold() for actor, line in dialogue))
                for turn, (actor, answer) in enumerate(dialogue):
                    if actor not in book_roles or actor not in profiles or turn == 0:
                        continue
                    reply_key = speech_key(answer)
                    if len(reply_key.split()) < 3 or SPECIAL_TOKEN.search(answer):
                        continue
                    history = [(speaker, line) for speaker, line in dialogue[max(0, turn - 8):turn]
                               if line]
                    if not any(speaker != actor for speaker, _ in history):
                        continue
                    profile = short_text(profiles[actor].get("profile"), 125)
                    system = (f"You are roleplaying as {actor} from {series[1]}. "
                              "Continue the scene as this character. Write only this character's dialogue "
                              "and, when appropriate, brief visible actions.\n\n"
                              f"Character profile: {profile}")
                    setting = short_text(scene.get("scenario"), 90)
                    reply = f"{actor}: {answer}"
                    while history:
                        if not any(speaker != actor for speaker, _ in history):
                            break
                        transcript = "\n".join(f"{speaker}: {line}" for speaker, line in history)
                        prompt = f"Scene: {setting}\n\nDialogue so far:\n{transcript}\n\nRespond as {actor}."
                        if SPECIAL_TOKEN.search(system + prompt):
                            break
                        messages = [("system", system), ("human", prompt), ("assistant", reply)]
                        formatted = "".join(
                            f"<|im_start|>{'user' if role == 'human' else role}\n{text}<|im_end|>\n"
                            for role, text in messages
                        )
                        token_count = len(tokenizer.encode(formatted, add_special_tokens=False).ids)
                        if token_count <= MAX_TOKENS:
                            groups[book_roles[actor]].append({
                                "messages": {"conversations": [{"from": role, "value": text}
                                                                for role, text in messages]},
                                "book": book.name, "plot": plot_index, "scene": scene_index, "turn": turn,
                                "held_out": held_out, "reply_hash": digest(reply_key),
                                "scene_hash": scene_hash, "tokens": token_count,
                            })
                            break
                        history.pop(0)
    return groups


def choose(rows, count, used_replies, excluded_scenes):
    selected = []
    for row in rows:
        if row["reply_hash"] in used_replies or row["scene_hash"] in excluded_scenes:
            continue
        used_replies.add(row["reply_hash"])
        selected.append(row)
        if len(selected) == count:
            return selected
    raise ValueError(f"Only {len(selected)} of {count} eligible samples")


def main():
    tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    groups = candidates(tokenizer)
    all_splits = {}
    for (_, name), slug in ROLES.items():
        rows = groups[slug]
        random.Random(SEED).shuffle(rows)
        train_pool = [row for row in rows if not row["held_out"]]
        eval_pool = [row for row in rows if row["held_out"]]
        print(slug, "unique_train_candidates", len({row["reply_hash"] for row in train_pool}),
              "unique_validation_candidates", len({row["reply_hash"] for row in eval_pool}), flush=True)
        used_replies = set()
        train = choose(train_pool, TRAIN_COUNT, used_replies, set())
        validation = choose(eval_pool, VALIDATION_COUNT, used_replies,
                            {row["scene_hash"] for row in train})
        all_splits[slug] = name, train, validation

    OUTPUT.mkdir(parents=True, exist_ok=True)
    dataset_info = {}
    manifest = {"source": "https://huggingface.co/datasets/Neph0s/CoSER/tree/main/full",
                "seed": SEED, "max_tokens": MAX_TOKENS, "characters": {}}
    for slug, (name, train, validation) in all_splits.items():
        manifest["characters"][slug] = {"name": name, "splits": {}}
        for split, rows in (("train", train), ("validation", validation)):
            dataset_id = f"coser_{slug}_{split}"
            filename = f"{dataset_id}.json"
            write_json(OUTPUT / filename, [row["messages"] for row in rows])
            write_json(OUTPUT / f"{dataset_id}_sources.json",
                       [{key: value for key, value in row.items() if key != "messages"} for row in rows])
            dataset_info[dataset_id] = {
                "file_name": filename, "formatting": "sharegpt",
                "columns": {"messages": "conversations"},
                "tags": {"role_tag": "from", "content_tag": "value", "user_tag": "human",
                         "assistant_tag": "assistant", "system_tag": "system"},
            }
            manifest["characters"][slug]["splits"][split] = {
                "file": filename, "samples": len(rows),
                "scenes": len({row["scene_hash"] for row in rows}),
                "max_tokens": max(row["tokens"] for row in rows),
                "books": sorted({row["book"] for row in rows}),
            }
    write_json(OUTPUT / "dataset_info.json", dataset_info)
    write_json(OUTPUT / "manifest.json", manifest)


if __name__ == "__main__":
    main()
