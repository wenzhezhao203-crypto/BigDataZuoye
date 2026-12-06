"""Compare assistant-token loss on each character's 20 held-out samples."""

import json

import torch

from serve_coser_personas import ADAPTERS, DEVICE, ROOT, model, tokenizer


def mean_loss(examples):
    total_loss = 0.0
    total_tokens = 0
    for row in examples:
        system, user, assistant = (turn["value"] for turn in row["conversations"])
        prefix = (
            f"<|im_start|>system\n{system}<|im_end|>\n"
            f"<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n"
        )
        prompt = tokenizer.encode(prefix, add_special_tokens=False)
        target = tokenizer.encode(assistant + "<|im_end|>\n", add_special_tokens=False)
        tokens = torch.tensor([prompt + target], device=DEVICE)
        labels = tokens.clone()
        labels[:, :len(prompt)] = -100
        loss = model(input_ids=tokens, labels=labels, use_cache=False).loss
        total_loss += loss.item() * len(target)
        total_tokens += len(target)
    return total_loss / total_tokens


def main():
    dataset_dir = ROOT / "datasets" / "coser_personas"
    results = {}
    with torch.inference_mode():
        for model_id in ADAPTERS:
            role = model_id.removeprefix("coser-")
            rows = json.loads((dataset_dir / f"coser_{role}_validation.json").read_text(encoding="utf-8"))
            model.set_adapter(model_id)
            model.requires_grad_(False)
            with model.disable_adapter():
                baseline = mean_loss(rows)
            adapted = mean_loss(rows)
            results[role] = {"samples": len(rows), "base_loss": baseline, "adapter_loss": adapted}
            print(role, results[role], flush=True)
    report = ROOT / "outputs" / "personas" / "validation-comparison.json"
    report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
