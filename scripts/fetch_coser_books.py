import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import requests


ROOT = Path(__file__).resolve().parents[1] / "datasets" / "coser_books"
ENDPOINT = "https://hf-mirror.com/datasets/Neph0s/CoSER"
SERIES = ("Harry Potter", "Dresden Files", "Wheel of Time", "A Song of Ice and Fire",
          "Sherlock Holmes", "Inheritance Cycle")


def fetch(entry):
    source = entry["path"]
    path = ROOT / Path(source).name
    expected_size = entry["size"]
    if path.exists() and path.stat().st_size == expected_size:
        return "cached"
    response = requests.get(f"{ENDPOINT}/resolve/main/{quote(source)}", timeout=(10, 25))
    response.raise_for_status()
    if len(response.content) != expected_size:
        raise ValueError(f"{path.name}: size mismatch")
    response.json()
    path.write_bytes(response.content)
    return "downloaded"


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    index = ROOT / "index.json"
    if not index.exists() or not index.stat().st_size:
        response = requests.get(
            "https://hf-mirror.com/api/datasets/Neph0s/CoSER/tree/main/full",
            timeout=(10, 25),
        )
        response.raise_for_status()
        entries = response.json()
        index.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    else:
        entries = json.loads(index.read_text(encoding="utf-8-sig"))
    entries = [entry for entry in entries if entry["type"] == "file" and entry["path"].endswith(".json")]
    entries = sorted(entries, key=lambda item: -item["size"])
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    selected = {entry["path"]: entry for entry in entries[:limit]}
    selected.update((entry["path"], entry) for entry in entries
                    if any(series in entry["path"] for series in SERIES))
    failures = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = {name: pool.submit(fetch, entry) for name, entry in selected.items()}
        for name, job in jobs.items():
            try:
                print(job.result(), name, flush=True)
            except (requests.RequestException, ValueError) as error:
                failures += 1
                print("failed", name, type(error).__name__, flush=True)
    print(f"Selected {len(jobs)} books; failed {failures}.")


if __name__ == "__main__":
    main()
