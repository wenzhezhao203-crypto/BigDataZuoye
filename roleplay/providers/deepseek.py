"""DeepSeek provider using the OpenAI-compatible Chat Completions API."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from roleplay.providers.base import ProviderError


class DeepSeekProvider:
    name = "DeepSeek"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 45,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("DEEPSEEK_API_KEY", "")
        self.base_url = (base_url or os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")).rstrip("/")
        self.model = model or os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
        self.timeout = timeout
        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY is required")

    def reply(self, system_prompt: str, history: list[dict[str, str]], user_message: str) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history[-12:])
        messages.append({"role": "user", "content": user_message})
        body = json.dumps({"model": self.model, "messages": messages, "temperature": 0.75}, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
            answer = result["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                raise ProviderError("模型返回了空回复，请稍后重试。")
            return answer.strip()
        except urllib.error.HTTPError as exc:
            # Never include request headers or credentials in the surfaced error.
            if exc.code in (401, 403):
                message = "DeepSeek API 认证失败，请检查本机环境变量中的 API key。"
            elif exc.code == 429:
                message = "DeepSeek API 请求频率或额度受限，请稍后重试。"
            else:
                message = f"DeepSeek API 暂时不可用（HTTP {exc.code}）。"
            raise ProviderError(message) from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, IndexError) as exc:
            if isinstance(exc, urllib.error.URLError) or isinstance(exc, TimeoutError):
                message = "无法连接 DeepSeek API，请检查网络后重试。"
            else:
                message = "DeepSeek API 返回的数据格式暂时无法识别。"
            raise ProviderError(message) from None
