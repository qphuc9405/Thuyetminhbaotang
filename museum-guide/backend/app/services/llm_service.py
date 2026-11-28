"""Gọi Ollama với JSON, timeout và retry có giới hạn."""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import time
from dataclasses import dataclass

import httpx

from ..config import Settings
from ..core.exceptions import ConfigError, LLMUnavailable

log = logging.getLogger(__name__)


@dataclass
class LLMResult:
    content: str
    model: str
    elapsed_ms: int
    attempts: int
    thinking: str | None = None


class LLMService:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.s = settings
        self._transport = transport  # tiêm mock transport cho unit test (không tốn quota)
        self._local_model_verified_until = 0.0

    @property
    def model(self) -> str:
        return self.s.effective_ollama_model

    def _check_config(self) -> None:
        if self.s.offline_mode and not self.s.offline_ollama_allowed:
            raise ConfigError("Chế độ offline cần Ollama loopback và model cục bộ.", code="ollama_offline_config")
        direct_cloud = self.s.ollama_host.rstrip("/").endswith("ollama.com")
        if direct_cloud and not self.s.ollama_api_key.get_secret_value():
            raise ConfigError("Chưa cấu hình OLLAMA_API_KEY (tạo tại https://ollama.com/settings/keys).", code="ollama_key_missing")

    async def _verify_local_model(self, client: httpx.AsyncClient) -> None:
        if time.monotonic() < self._local_model_verified_until:
            return
        try:
            response = await client.post(self.s.ollama_host.rstrip("/") + "/api/show", json={"model": self.model},
                                         timeout=min(self.s.llm_timeout_s, 5))
            if response.status_code == 404:
                raise LLMUnavailable(f"Chưa tải model Ollama '{self.model}'.", code="llm_model_not_found")
            response.raise_for_status()
            model = response.json()
        except httpx.TimeoutException as exc:
            raise LLMUnavailable("Không kiểm tra được Ollama trong thời gian chờ.", code="llm_timeout") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMUnavailable("Không kiểm tra được model Ollama cục bộ.", code="llm_unavailable") from exc
        if not isinstance(model, dict) or model.get("remote_host") or model.get("remote_model") or not model.get("model_info"):
            raise ConfigError("Ollama chưa xác nhận model có trọng số cục bộ.", code="ollama_offline_config")
        self._local_model_verified_until = time.monotonic() + 60

    async def chat(self, messages: list[dict], *, json_mode: bool = True, temperature: float = 0.1, max_tokens: int = 1200,
                   output_schema: dict | None = None) -> LLMResult:
        self._check_config()
        url = self.s.ollama_host.rstrip("/") + "/api/chat"
        headers = {"Content-Type": "application/json"}
        key = self.s.ollama_api_key.get_secret_value()
        if key and not self.s.local_llm:
            headers["Authorization"] = f"Bearer {key}"
        if self.s.local_llm:
            temperature = 0.0  # Ollama cục bộ: đầu ra xác định, dễ kiểm tra và tái lập
        body = {"model": self.model, "messages": messages, "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens}}
        if json_mode:
            body["format"] = output_schema or "json"
        if self.s.local_llm:
            body["keep_alive"] = "30m"
            body["options"]["num_ctx"] = self.s.llm_context_tokens
        t0 = time.perf_counter()
        last_err = "unknown"
        max_attempts = 1 + max(0, self.s.llm_max_retries)
        async with httpx.AsyncClient(timeout=self.s.llm_timeout_s, transport=self._transport, trust_env=not self.s.offline_mode) as client:
            if self.s.offline_mode:
                await self._verify_local_model(client)
            for attempt in range(1, max_attempts + 1):
                try:
                    r = await client.post(url, headers=headers, json=body)
                except httpx.TimeoutException:
                    last_err = "timeout"
                except httpx.HTTPError as e:
                    last_err = f"network_error:{type(e).__name__}"
                else:
                    if r.status_code == 200:
                        try:
                            msg = r.json()["message"]
                            content = msg["content"]
                        except (ValueError, KeyError, TypeError):
                            last_err = "invalid_response"
                        else:
                            if isinstance(content, str) and content.strip():
                                return LLMResult(content=content.strip(), model=self.model,
                                                 elapsed_ms=int((time.perf_counter() - t0) * 1000), attempts=attempt,
                                                 thinking=msg.get("thinking"))
                            last_err = "empty_response"
                    elif r.status_code in (401, 403):
                        raise LLMUnavailable("Xác thực Ollama Cloud thất bại (kiểm tra OLLAMA_API_KEY).", code="llm_auth_error")
                    elif r.status_code == 404:
                        raise LLMUnavailable(f"Model '{self.model}' không tồn tại trên máy chủ Ollama.", code="llm_model_not_found")
                    elif r.status_code == 429 or r.status_code >= 500:
                        last_err = f"http_{r.status_code}"
                        ra = r.headers.get("Retry-After")
                        if ra and ra.isdigit() and attempt < max_attempts:
                            await asyncio.sleep(min(10, int(ra)))
                            continue
                    else:
                        raise LLMUnavailable(f"Ollama trả mã lỗi {r.status_code}.", code="llm_bad_request")
                if attempt < max_attempts:
                    await asyncio.sleep(min(8, 0.8 * (2 ** (attempt - 1))) + random.random() * 0.2)
        log.warning("LLM không khả dụng sau %d lần thử: %s", max_attempts, last_err)
        code = {"http_429": "llm_rate_limited", "timeout": "llm_timeout", "invalid_response": "llm_invalid_response"}.get(last_err, "llm_unavailable")
        raise LLMUnavailable("Dịch vụ mô hình AI tạm thời không khả dụng.", code=code)


def parse_json_loose(text: str) -> dict | None:
    """Parse JSON do LLM trả về; chấp nhận bọc ```json hoặc có chữ thừa."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.I)
    try:
        v = json.loads(t)
        return v if isinstance(v, dict) else None
    except Exception:
        m = re.search(r"\{.*\}", t, re.S)
        if m:
            try:
                v = json.loads(m.group(0))
                return v if isinstance(v, dict) else None
            except Exception:
                return None
    return None
