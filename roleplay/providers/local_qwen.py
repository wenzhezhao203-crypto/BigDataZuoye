"""Provider for the OpenAI-compatible local Qwen API."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from roleplay.providers.base import ProviderError


class LocalQwenProvider:
    name = "本地 Qwen3-1.7B · 角色 QLoRA"

    def __init__(self, base_url: str | None = None, model: str | None = None, timeout: float = 120):
        self.base_url = (base_url or os.getenv("LOCAL_QWEN_BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.model = model or os.getenv("LOCAL_QWEN_MODEL", "qwen3-1.7b-coser-qlora")
        self.timeout = timeout

    def reply(self, system_prompt: str, history: list[dict[str, str]], user_message: str, *, model: str | None = None) -> str:
        requested_model = model or self.model
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history[-12:])
        messages.append({"role": "user", "content": user_message})
        body = json.dumps(
            {"model": requested_model, "messages": messages, "temperature": 0.7, "max_tokens": 256},
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
            if model and result.get("model") != model:
                raise ProviderError("本地服务未返回该角色的专属模型，请检查角色推理服务。")
            answer = result["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                raise ProviderError("本地 Qwen 返回了空回复，请重试。")
            return answer.strip()
        except urllib.error.HTTPError as exc:
            raise ProviderError(f"本地 Qwen 请求失败（HTTP {exc.code}），请检查本地模型服务。") from None
        except (urllib.error.URLError, TimeoutError):
            raise ProviderError("无法连接本地 Qwen，请先启动 D:\\SFT\\start_local_api.ps1。") from None
        except (json.JSONDecodeError, KeyError, IndexError, TypeError):
            raise ProviderError("本地 Qwen 返回的数据格式无法识别。") from None
