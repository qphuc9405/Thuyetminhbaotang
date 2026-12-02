"""Gọi Groq hoặc Ollama với JSON, timeout và retry có giới hạn."""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import time
from collections.abc import Callable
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
        return self.s.effective_llm_model

    def _check_config(self) -> None:
        if self.s.offline_mode and not self.s.offline_ollama_allowed:
            raise ConfigError("Chế độ offline cần Ollama loopback và model cục bộ.", code="ollama_offline_config")
        if self.s.llm_provider == "groq":
            if not self.s.groq_api_key.get_secret_value():
                raise ConfigError("Chưa cấu hình GROQ_API_KEY.", code="groq_key_missing")
            return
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
                   output_schema: dict | None = None, on_progress: Callable[[str], None] | None = None) -> LLMResult:
        """Gọi model và trả nội dung trọn vẹn.

        Với `on_progress`, yêu cầu được gửi ở chế độ stream và callback nhận TOÀN BỘ nội dung đã gom
        (không chỉ phần mới) sau mỗi mẩu. Mỗi lần thử lại bắt đầu từ chuỗi rỗng, nên bên gọi tự nhận ra
        cần vẽ lại. Suy luận nội bộ (reasoning/thinking) không bao giờ được chuyển vào callback.
        """
        self._check_config()
        url = self.s.ollama_host.rstrip("/") + "/api/chat"
        headers = {"Content-Type": "application/json"}
        key = self.s.ollama_api_key.get_secret_value()
        if key and not self.s.local_llm:
            headers["Authorization"] = f"Bearer {key}"
        if self.s.local_llm and not self.s.cloud_llm:
            temperature = 0.0  # Ollama cục bộ: đầu ra xác định, dễ kiểm tra và tái lập
        body = {"model": self.model, "messages": messages, "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens}}
        if json_mode:
            if self.s.cloud_llm:
                contract = "\nReturn only valid JSON, with no markdown or preamble. Follow this output schema:\n" + json.dumps(output_schema or {"type": "object"}, ensure_ascii=False)
                body["messages"] = [dict(message) for message in messages]
                if body["messages"] and body["messages"][0]["role"] == "system":
                    body["messages"][0]["content"] += contract
                else:
                    body["messages"].insert(0, {"role": "system", "content": contract})
            else:
                body["format"] = output_schema or "json"
        if self.s.cloud_llm and self.model.lower().startswith("gpt-oss"):
            body["think"] = "low"
        if self.s.local_llm and not self.s.cloud_llm:
            body["keep_alive"] = "30m"
            body["options"]["num_ctx"] = self.s.llm_context_tokens
            if self.model.lower().startswith("qwen3"):
                # Explicitly reserve the small output budget for the visitor's
                # answer, rather than an internal thinking preamble.
                body["think"] = False
        if self.s.llm_provider == "groq":
            url = self.s.groq_base_url.rstrip("/") + "/chat/completions"
            headers["Authorization"] = "Bearer " + self.s.groq_api_key.get_secret_value()
            body = {"model": self.model, "messages": body["messages"], "stream": False,
                    "temperature": temperature, "max_completion_tokens": min(max_tokens, 2048),
                    "reasoning_effort": self.s.groq_reasoning_effort}
            if json_mode:
                body["response_format"] = {"type": "json_object"}
        t0 = time.perf_counter()
        last_err = "unknown"
        max_attempts = 1 + max(0, self.s.llm_max_retries)
        async with httpx.AsyncClient(timeout=self.s.llm_timeout_s, transport=self._transport, trust_env=not self.s.offline_mode) as client:
            if self.s.offline_mode:
                await self._verify_local_model(client)
            if on_progress is not None:
                body["stream"] = True
            for attempt in range(1, max_attempts + 1):
                try:
                    if on_progress is None:
                        r = await client.post(url, headers=headers, json=body)
                        streamed = None
                    else:
                        r, streamed = await self._stream(client, url, headers, body, on_progress)
                        if (r.status_code == 400 and self.s.llm_provider == "groq" and "response_format" in body):
                            # Một số model Groq không nhận JSON mode khi stream: gửi lại một lần không kèm
                            # response_format. Hợp đồng JSON vẫn nằm trong system prompt và đầu ra vẫn qua
                            # cùng bước kiểm tra của RAG.
                            body = {k: v for k, v in body.items() if k != "response_format"}
                            r, streamed = await self._stream(client, url, headers, body, on_progress)
                except httpx.TimeoutException:
                    last_err = "timeout"
                except httpx.HTTPError as e:
                    last_err = f"network_error:{type(e).__name__}"
                else:
                    if r.status_code == 200:
                        try:
                            if streamed is not None:
                                content, thinking = streamed
                            else:
                                content, thinking = self._packet_message(r.json())
                        except (ValueError, KeyError, TypeError, IndexError):
                            last_err = "invalid_response"
                        else:
                            if isinstance(content, str) and content.strip():
                                return LLMResult(content=content.strip(), model=self.model,
                                                 elapsed_ms=int((time.perf_counter() - t0) * 1000), attempts=attempt,
                                                 thinking=thinking)
                            last_err = "empty_response"
                    elif r.status_code == 402:
                        raise LLMUnavailable("Ollama Cloud yêu cầu bổ sung usage credits hoặc hạn mức tài khoản.", code="llm_quota_exceeded")
                    elif r.status_code in (401, 403):
                        if self.s.llm_provider == "groq":
                            raise LLMUnavailable("Xác thực Groq thất bại (kiểm tra GROQ_API_KEY).", code="llm_auth_error")
                        raise LLMUnavailable("Xác thực Ollama Cloud thất bại (kiểm tra OLLAMA_API_KEY).", code="llm_auth_error")
                    elif r.status_code == 404:
                        raise LLMUnavailable(f"Model '{self.model}' không tồn tại trên máy chủ AI.", code="llm_model_not_found")
                    elif r.status_code == 429 or r.status_code >= 500:
                        last_err = f"http_{r.status_code}"
                        ra = r.headers.get("Retry-After")
                        try:
                            retry_after = float(ra) if ra else 0
                        except ValueError:
                            retry_after = 0
                        if 0 < retry_after <= 60 and attempt < max_attempts:
                            await asyncio.sleep(retry_after)
                            continue
                    else:
                        raise LLMUnavailable(f"Dịch vụ AI trả mã lỗi {r.status_code}.", code="llm_bad_request")
                if attempt < max_attempts:
                    await asyncio.sleep(min(8, 0.8 * (2 ** (attempt - 1))) + random.random() * 0.2)
        log.warning("LLM không khả dụng sau %d lần thử: %s", max_attempts, last_err)
        code = {"http_429": "llm_rate_limited", "timeout": "llm_timeout", "invalid_response": "llm_invalid_response"}.get(last_err, "llm_unavailable")
        raise LLMUnavailable("Dịch vụ mô hình AI tạm thời không khả dụng.", code=code)

    def _packet_message(self, packet) -> tuple:
        """(content, thinking) từ một phản hồi JSON trọn gói của Groq hoặc Ollama."""
        msg = packet["choices"][0]["message"] if self.s.llm_provider == "groq" else packet["message"]
        return msg["content"], msg.get("thinking")

    async def _stream(self, client: httpx.AsyncClient, url: str, headers: dict, body: dict,
                      on_progress: Callable[[str], None]) -> tuple[httpx.Response, tuple | None]:
        """Gửi một yêu cầu stream; trả (response, (content, thinking)), hoặc (response, None) khi mã khác 200
        hay gói JSON trọn vẹn không đọc được (thân đã được đọc để bên gọi xử lý như nhánh thường).

        Groq gửi SSE (`data: {...}` … `data: [DONE]`), Ollama gửi NDJSON. Máy chủ bỏ qua stream và trả
        một gói JSON trọn vẹn cũng được chấp nhận. Gói có `error` hoặc dòng không phải JSON được coi là
        lỗi mạng (httpx.DecodingError) để vòng retry xử lý.
        """
        async with client.stream("POST", url, headers=headers, json=body) as r:
            if r.status_code != 200:
                await r.aread()
                return r, None
            ctype = r.headers.get("content-type", "").lower()
            if "json" in ctype and "ndjson" not in ctype:
                await r.aread()
                try:
                    content, thinking = self._packet_message(r.json())
                except (ValueError, KeyError, TypeError, IndexError):
                    return r, None  # bên gọi phân tích lại và báo invalid_response
                if isinstance(content, str) and content:
                    on_progress(content)
                return r, (content, thinking)
            parts: list[str] = []
            thoughts: list[str] = []
            async for line in r.aiter_lines():
                line = line.strip()
                if not line or line.startswith((":", "event:", "id:", "retry:")):
                    continue
                if line.startswith("data:"):
                    line = line[5:].strip()
                    if line == "[DONE]":
                        break
                try:
                    obj = json.loads(line)
                except ValueError as exc:
                    raise httpx.DecodingError("Dòng stream không phải JSON.") from exc
                if not isinstance(obj, dict) or obj.get("error"):
                    raise httpx.DecodingError("Máy chủ AI báo lỗi giữa stream.")
                if self.s.llm_provider == "groq":
                    choices = obj.get("choices") or [{}]
                    delta = (choices[0] or {}).get("delta") or {}
                    piece, thought = delta.get("content"), delta.get("reasoning")
                else:
                    msg = obj.get("message") or {}
                    piece, thought = msg.get("content"), msg.get("thinking")
                if isinstance(thought, str) and thought:
                    thoughts.append(thought)  # chỉ giữ cho trace, không gửi cho khách
                if isinstance(piece, str) and piece:
                    parts.append(piece)
                    on_progress("".join(parts))
                if obj.get("done") is True:
                    break
            return r, ("".join(parts), "".join(thoughts) or None)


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
