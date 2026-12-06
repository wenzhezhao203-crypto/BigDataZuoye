"""Serve five CoSER adapters on a shared Qwen3-1.7B CUDA model."""

from __future__ import annotations

import os
import threading
import time
import uuid
from typing import Literal
from pathlib import Path

import torch
from transformers import BitsAndBytesConfig
from fastapi import FastAPI, HTTPException
from peft import PeftModel
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer


ROOT = Path(os.getenv("COSER_SFT_ROOT", "D:/SFT"))
MODEL_PATH = ROOT / "models" / "Qwen3-1.7B"
ROLES = ("harry_dresden", "rose_hathaway", "eragon", "sookie_stackhouse", "aelin")
ADAPTERS = {f"coser-{role}": ROOT / "outputs" / "personas" / role for role in ROLES}
MODEL_ID = next(iter(ADAPTERS))
DEVICE = "cuda:0"

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.float16,
)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH,
    dtype=torch.float16,
    quantization_config=quantization_config,
    device_map={"": DEVICE},
    local_files_only=True,
    low_cpu_mem_usage=True,
)
model = PeftModel.from_pretrained(model, ADAPTERS[MODEL_ID], adapter_name=MODEL_ID)
for name in ROLES[1:]:
    adapter_name = f"coser-{name}"
    model.load_adapter(ADAPTERS[adapter_name], adapter_name=adapter_name)
model.eval()
model.requires_grad_(False)
generation_lock = threading.Lock()

app = FastAPI(title="Local CoSER roleplay API", version="1.0.0")


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = MODEL_ID
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=0.9, gt=0, le=1)
    max_tokens: int = Field(default=256, ge=1, le=1024)
    stream: bool = False


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "models": list(ADAPTERS),
        "device": DEVICE,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    }


@app.get("/v1/models")
def list_models() -> dict:
    return {"object": "list", "data": [{"id": name, "object": "model", "owned_by": "local"} for name in ADAPTERS]}


@app.post("/v1/chat/completions")
def chat_completions(request: ChatCompletionRequest) -> dict:
    if request.model not in ADAPTERS:
        raise HTTPException(status_code=404, detail="Unknown role model.")
    if request.stream:
        raise HTTPException(status_code=400, detail="Streaming is not enabled in this local demo server.")

    messages = [{"role": message.role, "content": message.content} for message in request.messages]
    try:
        encoded = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            enable_thinking=False,
            return_tensors="pt",
            return_dict=True,
        )
        encoded = {name: value.to(DEVICE) for name, value in encoded.items()}
        if encoded["input_ids"].shape[-1] > 4096:
            raise HTTPException(status_code=400, detail="Input is longer than the 4096-token local limit.")
        generation_options = {
            "max_new_tokens": request.max_tokens,
            "top_p": request.top_p,
            "pad_token_id": tokenizer.pad_token_id or tokenizer.eos_token_id,
            "eos_token_id": tokenizer.eos_token_id,
            "use_cache": True,
        }
        if request.temperature > 0:
            generation_options["do_sample"] = True
            generation_options["temperature"] = request.temperature
        else:
            generation_options["do_sample"] = False

        with generation_lock, torch.inference_mode():
            model.set_adapter(request.model)
            model.requires_grad_(False)
            output = model.generate(**encoded, **generation_options)
        generated_tokens = output[0, encoded["input_ids"].shape[-1]:]
        answer = tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()
        if not answer:
            raise HTTPException(status_code=502, detail="The local model returned an empty response.")
    except HTTPException:
        raise
    except torch.cuda.OutOfMemoryError as exc:
        torch.cuda.empty_cache()
        raise HTTPException(status_code=503, detail="GPU memory is insufficient for this request.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Local model generation failed.") from exc

    prompt_tokens = int(encoded["input_ids"].shape[-1])
    completion_tokens = int(generated_tokens.shape[-1])
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": request.model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer},
                     "finish_reason": "length" if completion_tokens == request.max_tokens else "stop"}],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }
