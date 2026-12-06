"""Prepare model copies and run independent QLoRA jobs on one GPU."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml


def train(root: Path, prepare_only: bool) -> None:
    data = root / "datasets" / "coser_personas"
    training_config = root / "configs" / "qwen3_1_7b_coser_qlora.yaml"
    settings = yaml.safe_load(training_config.read_text(encoding="utf-8"))
    settings.pop("max_samples", None)
    roles = json.loads((data / "manifest.json").read_text(encoding="utf-8"))["characters"]
    base = root / "models" / "Qwen3-1.7B"
    configs = root / "configs" / "personas"
    logs = root / "logs" / "personas"
    for directory in (configs, logs):
        directory.mkdir(parents=True, exist_ok=True)

    jobs = []
    for index, role in enumerate(roles):
        model = base if index == 0 else base.with_name(f"{base.name}-{role}")
        if not model.exists():
            staging = model.with_suffix(model.suffix + ".copying")
            shutil.copytree(base, staging, dirs_exist_ok=True)
            staging.rename(model)
        for filename in ("config.json", "tokenizer.json", "model-00001-of-00002.safetensors",
                         "model-00002-of-00002.safetensors"):
            if (model / filename).stat().st_size != (base / filename).stat().st_size:
                raise RuntimeError(f"Incomplete model copy: {model / filename}")
            if model != base:
                with (base / filename).open("rb") as original, (model / filename).open("rb") as copied:
                    if hashlib.file_digest(original, "sha256").digest() != hashlib.file_digest(copied, "sha256").digest():
                        raise RuntimeError(f"Model copy checksum mismatch: {model / filename}")
        output = root / "outputs" / "personas" / role
        config_path = configs / f"{role}.yaml"
        config = dict(settings, model_name_or_path=model.as_posix(), dataset_dir=data.as_posix(),
                      dataset=f"coser_{role}_train", eval_dataset=f"coser_{role}_validation",
                      output_dir=output.as_posix(), num_train_epochs=1.0,
                      overwrite_output_dir=False, save_steps=50, save_total_limit=2,
                      logging_steps=5, trust_remote_code=False)
        config_path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        jobs.append((role, config_path, output))
        print(f"Prepared {role}: {model}", flush=True)

    if prepare_only:
        return
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", HF_HUB_OFFLINE="1",
               HF_DATASETS_OFFLINE="1")
    for role, config_path, output in jobs:
        if (output / "adapter_model.safetensors").is_file() and (output / "all_results.json").is_file():
            print(f"Already completed {role}", flush=True)
            continue
        checkpoints = sorted(output.glob("checkpoint-*"), key=lambda path: int(path.name.split("-")[1]))
        command = [sys.executable, "-m", "llamafactory.cli", "train", str(config_path)]
        if checkpoints:
            config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
            config["resume_from_checkpoint"] = checkpoints[-1].as_posix()
            config_path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        print(f"Training {role}", flush=True)
        with (logs / f"{role}.log").open("a", encoding="utf-8") as log:
            subprocess.run(command, env=env, cwd=root / "LLaMA-Factory",
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        if not (output / "adapter_model.safetensors").is_file() or not (output / "all_results.json").is_file():
            raise RuntimeError(f"Missing training artifacts for {role}")
        print(f"Completed {role}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("D:/SFT"))
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    train(args.root, args.prepare_only)
