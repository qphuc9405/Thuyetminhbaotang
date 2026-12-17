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
    usage: dict | None = None  # token usage nếu nhà cung cấp trả về (chỉ ghi vào trace)
    message: dict | None = None  # chat_with_tools: {content, tool_calls}


class LLMService:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.s = settings
        self._transport = transport  # tiêm mock transport cho unit test (không tốn quota)
        self._local_model_verified_until = 0.0
        self._sem: asyncio.Semaphore | None = None
        # model -> (token còn lại theo header Groq, thời điểm monotonic tới khi model dùng lại được)
        self._limits: dict[str, tuple[float, float]] = {}

    def _semaphore(self) -> asyncio.Semaphore:
        if self._sem is None:
            self._sem = asyncio.Semaphore(max(1, self.s.llm_max_concurrency))
        return self._sem

    def _groq_models(self) -> list[str]:
        extra = [m.strip() for m in self.s.groq_fallback_models.split(",") if m.strip()]
        return list(dict.fromkeys([self.model, *extra]))

    def _usable(self, model: str, need_tokens: int) -> bool:
        """False khi header gần nhất cho biết model còn ít token hơn yêu cầu (hoặc đang bị khoá do 429) và chưa tới lúc reset."""
        remaining, until = self._limits.get(model, (float("inf"), 0.0))
        return time.monotonic() >= until or remaining >= need_tokens

    def _note_limits(self, model: str, r: httpx.Response, retry_after: float = 0.0) -> None:
        now = time.monotonic()
        if retry_after > 0:
            self._limits[model] = (0, now + retry_after)
            return
        try:
            remaining = float(r.headers["x-ratelimit-remaining-tokens"])
        except (KeyError, ValueError):
            return
        self._limits[model] = (remaining, now + _duration_s(r.headers.get("x-ratelimit-reset-tokens", "")))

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
                   output_schema: dict | None = None, on_progress: Callable[[str], None] | None = None,
                   reasoning_effort: str | None = None) -> LLMResult:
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
                    "reasoning_effort": reasoning_effort or self.s.groq_reasoning_effort}
            if json_mode:
                body["response_format"] = {"type": "json_object"}
        t0 = time.perf_counter()
        last_err = "unknown"
        max_attempts = 1 + max(0, self.s.llm_max_retries)
        groq = self.s.llm_provider == "groq"
        models = self._groq_models() if groq else [self.model]
        need = len(json.dumps(body, ensure_ascii=False)) // 3 + body.get("max_completion_tokens", 0) // 2
        usable = [i for i, m in enumerate(models) if self._usable(m, need)]
        mi = usable[0] if usable else 0
        if groq and not usable and self._local_fallback_ready():
            # Header Groq gần nhất cho biết mọi model còn đang bị khoá: không tốn thêm một lượt 429.
            return await self._local_fallback(messages, json_mode, output_schema, max_tokens, on_progress, t0, "groq_limits")
        if groq:
            body["model"] = models[mi]
        async with self._semaphore() if groq else _nullcontext(), \
                httpx.AsyncClient(timeout=self.s.llm_timeout_s, transport=self._transport, trust_env=not self.s.offline_mode) as client:
            if self.s.offline_mode:
                await self._verify_local_model(client)
            if on_progress is not None:
                body["stream"] = True
            attempt = 0
            while attempt < max_attempts:
                attempt += 1
                try:
                    if on_progress is None:
                        r = await client.post(url, headers=headers, json=body)
                        streamed = None
                        if (r.status_code == 400 and groq and "response_format" in body
                                and "json_validate_failed" in r.text):
                            # Groq tự kiểm JSON ở json_object mode và trả 400 khi model viết JSON hỏng (vd dấu "
                            # chưa escape trong câu trích). Gửi lại đúng một lần không kèm response_format;
                            # hợp đồng JSON vẫn nằm trong prompt và đầu ra vẫn qua cùng bước kiểm của RAG.
                            try:
                                failed = (r.json().get("error") or {}).get("failed_generation") or ""
                            except ValueError:
                                failed = ""
                            log.info("Groq json_validate_failed (failed_generation %d ký tự, cuối: %r) → thử lại "
                                     "một lần không response_format", len(failed), failed[-160:])
                            body = {k: v for k, v in body.items() if k != "response_format"}
                            r = await client.post(url, headers=headers, json=body)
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
                                content, thinking, usage = streamed
                            else:
                                packet = r.json()
                                content, thinking = self._packet_message(packet)
                                usage = _usage(packet)
                        except (ValueError, KeyError, TypeError, IndexError):
                            last_err = "invalid_response"
                        else:
                            if groq:
                                self._note_limits(body["model"], r)
                            if isinstance(content, str) and content.strip():
                                return LLMResult(content=content.strip(), model=body.get("model") or self.model,
                                                 elapsed_ms=int((time.perf_counter() - t0) * 1000), attempts=attempt,
                                                 thinking=thinking, usage=usage)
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
                        if groq and r.status_code == 429:
                            self._note_limits(body["model"], r, retry_after if retry_after > 5 else 0)
                            if mi + 1 < len(models) and (retry_after <= 0 or retry_after > 5):
                                # Hạn mức của model này cần chờ lâu: chuyển ngay sang model dự phòng (không tính lượt thử).
                                mi += 1
                                body["model"] = models[mi]
                                log.info("Groq 429 → chuyển sang model dự phòng %s", models[mi])
                                attempt -= 1
                                continue
                            if retry_after > 60 and self._local_fallback_ready():
                                break  # hết hạn mức dài: thử lại Groq vô ích, sang Ollama cục bộ ngay
                        if 0 < retry_after <= 60 and attempt < max_attempts:
                            await asyncio.sleep(retry_after)
                            continue
                    else:
                        log.warning("LLM trả mã %s: %s", r.status_code, r.text[:300])
                        raise LLMUnavailable(f"Dịch vụ AI trả mã lỗi {r.status_code}.", code="llm_bad_request")
                if attempt < max_attempts:
                    await asyncio.sleep(min(8, 0.8 * (2 ** (attempt - 1))) + random.random() * 0.2)
        log.warning("LLM không khả dụng sau %d lần thử: %s", max_attempts, last_err)
        if groq and last_err == "http_429" and self._local_fallback_ready():
            return await self._local_fallback(messages, json_mode, output_schema, max_tokens, on_progress, t0, last_err)
        code = {"http_429": "llm_rate_limited", "timeout": "llm_timeout", "invalid_response": "llm_invalid_response"}.get(last_err, "llm_unavailable")
        raise LLMUnavailable("Dịch vụ mô hình AI tạm thời không khả dụng.", code=code)

    def _local_fallback_ready(self) -> bool:
        return bool(self.s.llm_local_fallback_model.strip()) and self.s.local_llm

    async def _local_fallback(self, messages: list[dict], json_mode: bool, output_schema: dict | None, max_tokens: int,
                              on_progress: Callable[[str], None] | None, t0: float, reason: str) -> LLMResult:
        """Groq hết hạn mức: gọi một lần model Ollama cục bộ (LLM_LOCAL_FALLBACK_MODEL) với cùng messages.

        Không stream; nếu bên gọi cần bản nháp thì nhận toàn văn một lần. Đầu ra vẫn đi qua bước kiểm nguồn
        của RAG như mọi câu trả lời khác. Lỗi ở đây trả về LLMUnavailable mã llm_rate_limited như trước.
        """
        model = self.s.llm_local_fallback_model.strip()
        log.info("Groq hết hạn mức (%s) → chuyển sang Ollama cục bộ %s", reason, model)
        body = {"model": model, "messages": messages, "stream": False, "keep_alive": "30m",
                "options": {"temperature": 0.0, "num_predict": min(max_tokens, 1024), "num_ctx": self.s.llm_context_tokens}}
        if json_mode:
            body["format"] = output_schema or "json"
        if model.lower().startswith("qwen3"):
            body["think"] = False
        url = self.s.ollama_host.rstrip("/") + "/api/chat"
        try:
            async with httpx.AsyncClient(timeout=self.s.llm_timeout_s, transport=self._transport, trust_env=False) as client:
                r = await client.post(url, json=body)
            if r.status_code != 200:
                raise ValueError(f"Ollama trả mã {r.status_code}")
            packet = r.json()
            msg = packet["message"]
            content = msg["content"]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            log.warning("Ollama cục bộ dự phòng lỗi: %s", exc)
            raise LLMUnavailable("Dịch vụ mô hình AI tạm thời không khả dụng.", code="llm_rate_limited") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMUnavailable("Dịch vụ mô hình AI tạm thời không khả dụng.", code="llm_rate_limited")
        if on_progress is not None:
            on_progress(content.strip())
        return LLMResult(content=content.strip(), model=f"ollama:{model}", elapsed_ms=int((time.perf_counter() - t0) * 1000),
                         attempts=1, thinking=msg.get("thinking"), usage=_usage(packet))

    async def chat_with_tools(self, messages: list[dict], tools: list[dict], *, tool_choice: str = "auto",
                              reasoning_effort: str = "low", max_tokens: int = 700, timeout_s: float = 8.0) -> LLMResult:
        """Một lượt Groq có tool (không response_format). Trả LLMResult với `message` = {content, tool_calls}.
        400 tool_use_failed: thử lại đúng một lần. 429, lỗi khác hay hết giờ: LLMUnavailable ngay (bên gọi bỏ pha tool)."""
        self._check_config()
        if self.s.llm_provider != "groq":
            raise LLMUnavailable("Tool chỉ hỗ trợ Groq.", code="llm_tools_unsupported")
        url = self.s.groq_base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json",
                   "Authorization": "Bearer " + self.s.groq_api_key.get_secret_value()}
        body = {"model": self.model, "messages": messages, "tools": tools, "tool_choice": tool_choice, "stream": False,
                "temperature": 0, "max_completion_tokens": max_tokens, "reasoning_effort": reasoning_effort}
        t0 = time.perf_counter()
        timeout_s = max(0.5, timeout_s)
        async with httpx.AsyncClient(timeout=timeout_s, transport=self._transport, trust_env=True) as client:
            for attempt in (1, 2):
                try:
                    r = await asyncio.wait_for(client.post(url, headers=headers, json=body), timeout_s)
                except (asyncio.TimeoutError, httpx.TimeoutException) as exc:
                    raise LLMUnavailable("Hết thời gian.", code="llm_timeout") from exc
                except httpx.HTTPError as exc:
                    raise LLMUnavailable("Lỗi mạng.", code="llm_unavailable") from exc
                if r.status_code == 400 and attempt == 1 and "tool_use_failed" in r.text:
                    continue
                if r.status_code == 429:
                    raise LLMUnavailable("Hết hạn mức.", code="llm_rate_limited")
                if r.status_code == 400 and "tool_use_failed" in r.text:
                    raise LLMUnavailable("Model gọi tool sai.", code="llm_tool_use_failed")
                if r.status_code != 200:
                    raise LLMUnavailable(f"Mã {r.status_code}.", code="llm_bad_request")
                try:
                    packet = r.json()
                    msg = packet["choices"][0]["message"]
                except (ValueError, KeyError, TypeError, IndexError) as exc:
                    raise LLMUnavailable("Phản hồi không hợp lệ.", code="llm_invalid_response") from exc
                message = {"content": msg.get("content") or "", "tool_calls": msg.get("tool_calls") or []}
                return LLMResult(content=message["content"], model=self.model,
                                 elapsed_ms=int((time.perf_counter() - t0) * 1000), attempts=attempt,
                                 usage=_usage(packet), message=message)
        raise LLMUnavailable("Model gọi tool sai.", code="llm_tool_use_failed")

    async def quick_text(self, messages: list[dict], *, model: str, timeout_s: float, max_tokens: int = 96) -> str:
        """Một lần gọi Groq ngắn, không thử lại, không JSON mode (dùng cho bước viết lại câu hỏi để truy xuất).
        Lỗi, mã khác 200, nội dung rỗng hay quá thời gian đều thành LLMUnavailable để bên gọi quay về cách cũ."""
        self._check_config()
        if self.s.llm_provider != "groq":
            raise LLMUnavailable("Chỉ hỗ trợ Groq.", code="llm_unavailable")
        url = self.s.groq_base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json",
                   "Authorization": "Bearer " + self.s.groq_api_key.get_secret_value()}
        body = {"model": model, "messages": messages, "stream": False, "temperature": 0,
                "max_completion_tokens": max_tokens}
        if model.lower().startswith("openai/gpt-oss"):
            # gpt-oss luôn suy luận trước khi trả lời: giữ mức thấp và chừa token cho phần suy luận.
            body["reasoning_effort"] = "low"
            body["max_completion_tokens"] = max(max_tokens, 320)
        try:
            async with httpx.AsyncClient(timeout=timeout_s, transport=self._transport, trust_env=True) as client:
                r = await asyncio.wait_for(client.post(url, headers=headers, json=body), timeout_s)
        except (asyncio.TimeoutError, httpx.TimeoutException) as exc:
            raise LLMUnavailable("Hết thời gian.", code="llm_timeout") from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailable("Lỗi mạng.", code="llm_unavailable") from exc
        if r.status_code != 200:
            raise LLMUnavailable(f"Mã {r.status_code}.", code="llm_rate_limited" if r.status_code == 429 else "llm_bad_request")
        try:
            content = r.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise LLMUnavailable("Phản hồi không hợp lệ.", code="llm_invalid_response") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMUnavailable("Phản hồi rỗng.", code="llm_invalid_response")
        return content.strip()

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
                    packet = r.json()
                    content, thinking = self._packet_message(packet)
                except (ValueError, KeyError, TypeError, IndexError):
                    return r, None  # bên gọi phân tích lại và báo invalid_response
                if isinstance(content, str) and content:
                    on_progress(content)
                return r, (content, thinking, _usage(packet))
            parts: list[str] = []
            thoughts: list[str] = []
            usage: dict | None = None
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
                usage = _usage(obj) or usage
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
            return r, ("".join(parts), "".join(thoughts) or None, usage)


class _nullcontext:
    async def __aenter__(self):
        return None

    async def __aexit__(self, *exc):
        return False


def _duration_s(text: str) -> float:
    """'600ms', '7.66s', '1m2.5s', '26m3.84s' -> giây."""
    total = 0.0
    for value, unit in re.findall(r"([\d.]+)(ms|h|m|s)", text or ""):
        total += float(value) * {"ms": 0.001, "s": 1, "m": 60, "h": 3600}[unit]
    return total


def _usage(packet) -> dict | None:
    """Số token từ gói Groq/OpenAI (`usage`, hoặc `x_groq.usage` ở mẩu stream cuối) hay Ollama
    (`prompt_eval_count`/`eval_count`). Không có thì None."""
    if not isinstance(packet, dict):
        return None
    u = packet.get("usage") or (packet.get("x_groq") or {}).get("usage")
    if isinstance(u, dict):
        keys = ("prompt_tokens", "completion_tokens", "total_tokens")
        out = {k: u[k] for k in keys if isinstance(u.get(k), int)}
        details = u.get("completion_tokens_details") or {}
        if isinstance(details.get("reasoning_tokens"), int):
            out["reasoning_tokens"] = details["reasoning_tokens"]
        return out or None
    if isinstance(packet.get("eval_count"), int):
        return {"prompt_tokens": packet.get("prompt_eval_count") or 0, "completion_tokens": packet["eval_count"]}
    return None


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
