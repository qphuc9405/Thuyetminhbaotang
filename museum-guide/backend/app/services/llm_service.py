"""Gọi Ollama Cloud, Groq, Gemini hoặc Ollama cục bộ với JSON, timeout và retry có giới hạn.

Groq và Gemini dùng chung API chat/completions kiểu OpenAI. Khi một model cloud bị 429 (hoặc 5xx), model đó bị khoá
tạm (theo Retry-After/retryDelay hoặc LLM_RATE_LIMIT_COOLDOWN_S) và yêu cầu chuyển sang model kế tiếp trong
chuỗi: model chính → GROQ/GEMINI_FALLBACK_MODELS → nhà cung cấp còn lại (LLM_CLOUD_FAILOVER). Hết thời gian
khoá thì yêu cầu sau tự quay về nhà cung cấp chính. Mọi model cloud đều hết hạn mức mới sang Ollama cục bộ.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import time
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass

import httpx

from ..config import Settings
from ..core.exceptions import ConfigError, LLMUnavailable

log = logging.getLogger(__name__)

# Một lượt trả lời (RagService.answer) đặt hai biến này: GPU_USED ghi lại việc máy GPU đã viết câu trả lời,
# GPU_DISABLED=True để làm lại lượt đó chỉ bằng Groq/Gemini khi bản của máy GPU không qua kiểm nguồn.
GPU_USED: ContextVar[list | None] = ContextVar("gpu_used", default=None)
GPU_DISABLED: ContextVar[bool] = ContextVar("gpu_disabled", default=False)


# Gemini tính token suy luận vào max_tokens: cộng thêm phần này để câu trả lời không bị cắt.
_OLLAMA_CLOUD_HEADROOM = 1024  # gpt-oss trên Ollama Cloud cũng tính token suy luận vào max_tokens
_OLLAMA_CLOUD_NO_CREDIT_S = 600.0  # hết credit (402): 10 phút sau mới thử lại
_GEMINI_THINKING_HEADROOM = {"none": 0, "low": 1024, "medium": 4096, "high": 8192}


@dataclass(frozen=True)
class _Target:
    provider: str  # "ollama_cloud" | "groq" | "gemini"
    model: str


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
        # Máy GPU riêng: thời điểm monotonic tới khi được thử lại sau lần lỗi gần nhất.
        self._gpu_down_until = 0.0

    def _semaphore(self) -> asyncio.Semaphore:
        if self._sem is None:
            self._sem = asyncio.Semaphore(max(1, self.s.llm_max_concurrency))
        return self._sem

    def _cloud_targets(self) -> list[_Target]:
        """Chuỗi model cloud theo thứ tự thử: nhà cung cấp chính (model chính + dự phòng), rồi nhà còn lại."""
        out: list[_Target] = []
        for provider in self.s.cloud_providers():
            main, extra = {"groq": (self.s.groq_model, self.s.groq_fallback_models),
                           "gemini": (self.s.gemini_model, self.s.gemini_fallback_models),
                           "ollama_cloud": (self.s.ollama_cloud_model, self.s.ollama_cloud_fallback_models)}[provider]
            models = [main, *(m.strip() for m in extra.split(",") if m.strip())]
            out += [_Target(provider, m) for m in dict.fromkeys(models)]
        return out

    def _endpoint(self, provider: str) -> tuple[str, dict]:
        if provider == "gemini":
            base, key = self.s.gemini_base_url, self.s.gemini_api_key
        elif provider == "ollama_cloud":
            base, key = self.s.ollama_cloud_base_url, self.s.ollama_api_key
        else:
            base, key = self.s.groq_base_url, self.s.groq_api_key
        return (base.rstrip("/") + "/chat/completions",
                {"Content-Type": "application/json", "Authorization": "Bearer " + key.get_secret_value()})

    def _cloud_body(self, target: _Target, messages: list[dict], *, temperature: float, max_tokens: int,
                    reasoning_effort: str | None, json_mode: bool, stream: bool) -> dict:
        body = {"model": target.model, "messages": messages, "stream": stream, "temperature": temperature}
        if target.provider == "gemini":
            effort = self.s.gemini_reasoning_effort
            body["max_tokens"] = min(max_tokens, 2048) + _GEMINI_THINKING_HEADROOM[effort]
            body["reasoning_effort"] = effort
        elif target.provider == "ollama_cloud":
            body["max_tokens"] = min(max_tokens, 2048) + _OLLAMA_CLOUD_HEADROOM
            if target.model.lower().startswith("gpt-oss"):
                body["reasoning_effort"] = reasoning_effort or self.s.groq_reasoning_effort
            if stream:
                body["stream_options"] = {"include_usage": True}
            return body  # Ollama Cloud không hỗ trợ structured outputs: hợp đồng JSON chỉ nằm trong prompt
        else:
            body["max_completion_tokens"] = min(max_tokens, 2048)
            body["reasoning_effort"] = reasoning_effort or self.s.groq_reasoning_effort
        if json_mode and not stream:
            # Khi stream, JSON mode của Groq kiểm xong cả gói rồi mới gửi nội dung thành MỘT mẩu (đo 12/2026:
            # 1 mẩu so với ~130 mẩu khi không có response_format), nên khách không thấy chữ hiện dần.
            # Hợp đồng JSON vẫn nằm trong prompt; JSON hỏng thì chat() gọi lại một lần có JSON mode.
            body["response_format"] = {"type": "json_object"}
        return body

    def _note_429(self, target: _Target, r: httpx.Response, retry_after: float) -> float:
        """Ghi khoá hạn mức cho model vừa bị 429; trả số giây chờ đọc được (0 nếu không rõ)."""
        if target.provider == "gemini":
            # Gemini không gửi header x-ratelimit-*; thời gian chờ nằm trong RetryInfo.retryDelay ("37s").
            retry_after = retry_after or _retry_delay(r.text)
            self._limits[target.model] = (0, time.monotonic() + (retry_after or self.s.llm_rate_limit_cooldown_s))
            return retry_after
        self._note_limits(target.model, r, retry_after if retry_after > 5 else 0)
        if retry_after <= 0 and target.model not in self._limits:
            self._limits[target.model] = (0, time.monotonic() + self.s.llm_rate_limit_cooldown_s)
        return retry_after

    def _note_overload(self, target: _Target) -> None:
        """Model trả 5xx: tạm tránh trong LLM_OVERLOAD_COOLDOWN_S (không rút ngắn khoá 429 dài hơn đang có)."""
        until = time.monotonic() + self.s.llm_overload_cooldown_s
        if self._limits.get(target.model, (0, 0.0))[1] < until:
            self._limits[target.model] = (0, until)

    def _note_no_credit(self) -> None:
        """Ollama Cloud trả 402 (hết credit): khoá mọi model Ollama Cloud, vì chúng dùng chung một số dư."""
        until = time.monotonic() + _OLLAMA_CLOUD_NO_CREDIT_S
        for t in self._cloud_targets():
            if t.provider == "ollama_cloud":
                self._limits[t.model] = (0, until)
        log.warning("Ollama Cloud hết credit (402). Nạp thêm tại https://ollama.com/settings")

    def _next_target(self, targets: list[_Target], current: int, need_tokens: int) -> int | None:
        for j in range(current + 1, len(targets)):
            if self._usable(targets[j].model, need_tokens):
                return j
        return None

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
        if self.s.openai_compatible_llm:
            if not self.s.cloud_providers():
                if self.s.llm_provider == "ollama_cloud":
                    raise ConfigError("Chưa cấu hình OLLAMA_API_KEY (tạo tại https://ollama.com/settings/keys).", code="ollama_key_missing")
                if self.s.llm_provider == "gemini":
                    raise ConfigError("Chưa cấu hình GEMINI_API_KEY.", code="gemini_key_missing")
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
        cloud = self.s.openai_compatible_llm
        cloud_messages = body["messages"]
        targets: list[_Target] = self._cloud_targets() if cloud else []
        ti = 0

        def build(i: int) -> tuple[str, dict, dict]:
            u, h = self._endpoint(targets[i].provider)
            return u, h, self._cloud_body(targets[i], cloud_messages, temperature=temperature, max_tokens=max_tokens,
                                          reasoning_effort=reasoning_effort, json_mode=json_mode,
                                          stream=on_progress is not None)

        t0 = time.perf_counter()
        if cloud and self.gpu_ready() and not GPU_DISABLED.get():
            gpu = await self._gpu_chat(messages, json_mode, output_schema, temperature, max_tokens, on_progress, t0)
            if gpu is not None:
                return gpu
        last_err = "unknown"
        max_attempts = 1 + max(0, self.s.llm_max_retries)
        need = 0
        if cloud:
            url, headers, body = build(0)
            need = len(json.dumps(body, ensure_ascii=False)) // 3 + max_tokens // 2
            usable = [i for i, t in enumerate(targets) if self._usable(t.model, need)]
            if not usable and self._local_fallback_ready():
                # Mọi model cloud còn đang bị khoá theo lần 429/header gần nhất: không tốn thêm một lượt 429.
                return await self._local_fallback(messages, json_mode, output_schema, max_tokens, on_progress, t0, "cloud_limits")
            ti = usable[0] if usable else 0
            if ti:
                url, headers, body = build(ti)
                log.info("Model cloud chính đang bị khoá hạn mức → dùng %s:%s", targets[ti].provider, targets[ti].model)
        async with self._semaphore() if cloud else _nullcontext(), \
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
                        if (r.status_code == 400 and cloud and "response_format" in body
                                and ("json_validate_failed" in r.text or targets[ti].provider == "gemini")):
                            # Groq tự kiểm JSON ở json_object mode và trả 400 khi model viết JSON hỏng (vd dấu "
                            # chưa escape trong câu trích). Gửi lại đúng một lần không kèm response_format;
                            # hợp đồng JSON vẫn nằm trong prompt và đầu ra vẫn qua cùng bước kiểm của RAG.
                            try:
                                failed = (r.json().get("error") or {}).get("failed_generation") or ""
                            except ValueError:
                                failed = ""
                            log.info("%s 400 với JSON mode (failed_generation %d ký tự, cuối: %r) → thử lại "
                                     "một lần không response_format", targets[ti].provider, len(failed), failed[-160:])
                            body = {k: v for k, v in body.items() if k != "response_format"}
                            r = await client.post(url, headers=headers, json=body)
                    else:
                        # Stream không kèm response_format (xem _cloud_body).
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
                            if cloud:
                                self._note_limits(body["model"], r)
                            if (cloud and streamed is not None and json_mode and "response_format" not in body
                                    and isinstance(content, str) and content.strip() and parse_json_loose(content) is None):
                                # Stream không kèm JSON mode mà model viết JSON hỏng: gọi lại một lần, không stream,
                                # có response_format. Bản nháp đang hiện vẫn giữ tới khi có câu trả lời chính thức.
                                log.info("%s:%s stream trả JSON hỏng → gọi lại không stream với JSON mode",
                                         targets[ti].provider, targets[ti].model)
                                body = {k: v for k, v in body.items() if k != "stream_options"} | {"stream": False}
                                if targets[ti].provider != "ollama_cloud":
                                    body["response_format"] = {"type": "json_object"}
                                on_progress = None
                                last_err = "invalid_response"
                                continue
                            if isinstance(content, str) and content.strip():
                                return LLMResult(content=content.strip(), model=body.get("model") or self.model,
                                                 elapsed_ms=int((time.perf_counter() - t0) * 1000), attempts=attempt,
                                                 thinking=thinking, usage=usage)
                            last_err = "empty_response"
                    elif r.status_code == 402:
                        if cloud and targets[ti].provider == "ollama_cloud":
                            self._note_no_credit()
                            nxt = self._next_target(targets, ti, need)
                            if nxt is not None:
                                log.info("Ollama Cloud hết credit → chuyển sang %s:%s", targets[nxt].provider, targets[nxt].model)
                                ti = nxt
                                url, headers, body = build(ti)
                                attempt -= 1
                                continue
                            if self._local_fallback_ready():
                                return await self._local_fallback(messages, json_mode, output_schema, max_tokens, on_progress, t0, "http_402")
                        raise LLMUnavailable("Ollama Cloud yêu cầu bổ sung usage credits hoặc hạn mức tài khoản.", code="llm_quota_exceeded")
                    elif r.status_code in (401, 403):
                        if cloud and targets[ti].provider == "gemini":
                            raise LLMUnavailable("Xác thực Gemini thất bại (kiểm tra GEMINI_API_KEY).", code="llm_auth_error")
                        if cloud and targets[ti].provider == "groq":
                            raise LLMUnavailable("Xác thực Groq thất bại (kiểm tra GROQ_API_KEY).", code="llm_auth_error")
                        raise LLMUnavailable("Xác thực Ollama Cloud thất bại (kiểm tra OLLAMA_API_KEY).", code="llm_auth_error")
                    elif r.status_code == 404:
                        raise LLMUnavailable(f"Model '{body.get('model') or self.model}' không tồn tại trên máy chủ AI.",
                                             code="llm_model_not_found")
                    elif r.status_code == 429 or r.status_code >= 500:
                        last_err = f"http_{r.status_code}"
                        ra = r.headers.get("Retry-After")
                        try:
                            retry_after = float(ra) if ra else 0
                        except ValueError:
                            retry_after = 0
                        if cloud and r.status_code == 429:
                            retry_after = self._note_429(targets[ti], r, retry_after)
                            nxt = self._next_target(targets, ti, need)
                            if nxt is not None and (retry_after <= 0 or retry_after > 5 or attempt >= max_attempts):
                                # Hạn mức của model này cần chờ lâu, hoặc đã hết lượt thử lại nên không chờ ngắn được:
                                # chuyển ngay sang model/nhà cung cấp kế tiếp (không tính lượt thử).
                                log.info("%s:%s 429 → chuyển sang %s:%s", targets[ti].provider, targets[ti].model,
                                         targets[nxt].provider, targets[nxt].model)
                                ti = nxt
                                url, headers, body = build(ti)
                                attempt -= 1
                                continue
                            if retry_after > 60 and self._local_fallback_ready():
                                break  # hết hạn mức dài: thử lại cloud vô ích, sang Ollama cục bộ ngay
                        elif cloud:
                            # 5xx (503 quá tải, 500, 502, 504): còn model/nhà cung cấp khác thì chuyển ngay
                            # thay vì chờ thử lại cùng model; tạm tránh model lỗi trong LLM_OVERLOAD_COOLDOWN_S.
                            nxt = self._next_target(targets, ti, need)
                            if nxt is not None:
                                self._note_overload(targets[ti])
                                log.info("%s:%s %s → chuyển sang %s:%s", targets[ti].provider, targets[ti].model,
                                         r.status_code, targets[nxt].provider, targets[nxt].model)
                                ti = nxt
                                url, headers, body = build(ti)
                                attempt -= 1
                                continue
                        if 0 < retry_after <= 60 and attempt < max_attempts:
                            await asyncio.sleep(retry_after)
                            continue
                    else:
                        log.warning("LLM trả mã %s: %s", r.status_code, r.text[:300])
                        raise LLMUnavailable(f"Dịch vụ AI trả mã lỗi {r.status_code}.", code="llm_bad_request")
                if attempt < max_attempts:
                    await asyncio.sleep(min(8, 0.8 * (2 ** (attempt - 1))) + random.random() * 0.2)
        log.warning("LLM không khả dụng sau %d lần thử: %s", max_attempts, last_err)
        if cloud and (last_err == "http_429" or last_err.startswith("http_5")) and self._local_fallback_ready():
            return await self._local_fallback(messages, json_mode, output_schema, max_tokens, on_progress, t0, last_err)
        code = {"http_429": "llm_rate_limited", "timeout": "llm_timeout", "invalid_response": "llm_invalid_response"}.get(last_err, "llm_unavailable")
        raise LLMUnavailable("Dịch vụ mô hình AI tạm thời không khả dụng.", code=code)

    def gpu_ready(self) -> bool:
        """Có cấu hình máy GPU riêng và máy không bị đánh dấu hỏng gần đây."""
        return bool(self.s.llm_gpu_host.strip()) and not self.s.offline_mode and time.monotonic() >= self._gpu_down_until

    def gpu_status(self) -> dict:
        if not self.s.llm_gpu_host.strip():
            return {"configured": False}
        return {"configured": True, "model": self.s.llm_gpu_model, "up": time.monotonic() >= self._gpu_down_until}

    async def _gpu_chat(self, messages: list[dict], json_mode: bool, output_schema: dict | None, temperature: float,
                        max_tokens: int, on_progress: Callable[[str], None] | None, t0: float) -> LLMResult | None:
        """Gọi Ollama trên máy GPU riêng. Lỗi kết nối, quá giờ hay đầu ra hỏng: trả None để dùng Groq/Gemini,
        và tạm không gọi lại máy này trong LLM_GPU_RETRY_S giây (máy Spot có thể bị thu hồi bất cứ lúc nào)."""
        model = self.s.llm_gpu_model.strip()
        body = {"model": model, "messages": messages, "stream": on_progress is not None, "keep_alive": "60m",
                "options": {"temperature": temperature, "num_predict": max_tokens, "num_ctx": self.s.llm_context_tokens}}
        if json_mode:
            body["format"] = output_schema or "json"
        if model.lower().startswith("qwen3"):
            body["think"] = False
        url = self.s.llm_gpu_host.rstrip("/") + "/api/chat"
        timeout = httpx.Timeout(self.s.llm_timeout_s, connect=self.s.llm_gpu_connect_timeout_s)
        content, packet = "", None
        try:
            # Ollama nghe 127.0.0.1 chỉ nhận Host là localhost (chống DNS rebinding): qua đường hầm, tên
            # "llm-tunnel" bị trả 403, nên gửi Host: localhost.
            async with httpx.AsyncClient(timeout=timeout, transport=self._transport, trust_env=False,
                                         headers={"Host": "localhost"}) as client:
                if on_progress is None:
                    r = await client.post(url, json=body)
                    if r.status_code != 200:
                        raise ValueError(f"Ollama GPU trả mã {r.status_code}")
                    packet = r.json()
                    content = packet["message"]["content"]
                else:
                    async with client.stream("POST", url, json=body) as r:
                        if r.status_code != 200:
                            raise ValueError(f"Ollama GPU trả mã {r.status_code}")
                        async for line in r.aiter_lines():
                            if not line.strip():
                                continue
                            packet = json.loads(line)
                            piece = (packet.get("message") or {}).get("content") or ""
                            if piece:
                                content += piece
                                on_progress(content)
                            if packet.get("done"):
                                break
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            self._gpu_down_until = time.monotonic() + self.s.llm_gpu_retry_s
            log.warning("Máy GPU không dùng được (%s) → dùng Groq/Gemini, thử lại sau %.0f s", exc, self.s.llm_gpu_retry_s)
            return None
        if not isinstance(content, str) or not content.strip():
            self._gpu_down_until = time.monotonic() + self.s.llm_gpu_retry_s
            log.warning("Máy GPU trả nội dung rỗng → dùng Groq/Gemini")
            return None
        used = GPU_USED.get()
        if used is not None:
            used.append(model)
        return LLMResult(content=content.strip(), model=f"gpu:{model}", elapsed_ms=int((time.perf_counter() - t0) * 1000),
                         attempts=1, thinking=None, usage=_usage(packet))

    def _local_fallback_ready(self) -> bool:
        return bool(self.s.llm_local_fallback_model.strip()) and self.s.local_llm

    async def _local_fallback(self, messages: list[dict], json_mode: bool, output_schema: dict | None, max_tokens: int,
                              on_progress: Callable[[str], None] | None, t0: float, reason: str) -> LLMResult:
        """Mọi model cloud hết hạn mức: gọi một lần model Ollama cục bộ (LLM_LOCAL_FALLBACK_MODEL) với cùng messages.

        Không stream; nếu bên gọi cần bản nháp thì nhận toàn văn một lần. Đầu ra vẫn đi qua bước kiểm nguồn
        của RAG như mọi câu trả lời khác. Lỗi ở đây trả về LLMUnavailable mã llm_rate_limited như trước.
        """
        model = self.s.llm_local_fallback_model.strip()
        log.info("Cloud hết hạn mức (%s) → chuyển sang Ollama cục bộ %s", reason, model)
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
        """Một lượt Groq/Gemini có tool (không response_format). Trả LLMResult với `message` = {content, tool_calls}.
        400 tool_use_failed: thử lại đúng một lần. 429: chuyển sang model cloud kế tiếp còn hạn mức, hết thì
        LLMUnavailable. Lỗi khác hay hết giờ: LLMUnavailable ngay (bên gọi bỏ pha tool)."""
        self._check_config()
        if not self.s.openai_compatible_llm:
            raise LLMUnavailable("Tool chỉ hỗ trợ Ollama Cloud/Groq/Gemini.", code="llm_tools_unsupported")
        targets = [t for t in self._cloud_targets() if self._usable(t.model, max_tokens)]
        if not targets:
            raise LLMUnavailable("Hết hạn mức.", code="llm_rate_limited")
        t0 = time.perf_counter()
        deadline = t0 + max(0.5, timeout_s)
        for target in targets:
            url, headers = self._endpoint(target.provider)
            body = self._cloud_body(target, messages, temperature=0, max_tokens=max_tokens,
                                    reasoning_effort=reasoning_effort, json_mode=False, stream=False)
            if target.provider == "groq":
                body["max_completion_tokens"] = max_tokens
            body.update(tools=tools, tool_choice=tool_choice)
            left = deadline - time.perf_counter()
            if left <= 0:
                raise LLMUnavailable("Hết thời gian.", code="llm_timeout")
            async with httpx.AsyncClient(timeout=left, transport=self._transport, trust_env=True) as client:
                for attempt in (1, 2):
                    try:
                        r = await asyncio.wait_for(client.post(url, headers=headers, json=body),
                                                   max(0.1, deadline - time.perf_counter()))
                    except (asyncio.TimeoutError, httpx.TimeoutException) as exc:
                        raise LLMUnavailable("Hết thời gian.", code="llm_timeout") from exc
                    except httpx.HTTPError as exc:
                        raise LLMUnavailable("Lỗi mạng.", code="llm_unavailable") from exc
                    if r.status_code == 400 and attempt == 1 and "tool_use_failed" in r.text:
                        continue
                    if r.status_code == 429:
                        self._note_429(target, r, _retry_after(r))
                        break  # sang model kế tiếp
                    if r.status_code == 402 and target.provider == "ollama_cloud":
                        self._note_no_credit()
                        break
                    if r.status_code >= 500:
                        self._note_overload(target)
                        break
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
                    return LLMResult(content=message["content"], model=target.model,
                                     elapsed_ms=int((time.perf_counter() - t0) * 1000), attempts=attempt,
                                     usage=_usage(packet), message=message)
                else:
                    raise LLMUnavailable("Model gọi tool sai.", code="llm_tool_use_failed")
        raise LLMUnavailable("Hết hạn mức hoặc máy chủ AI quá tải.", code="llm_rate_limited")

    async def quick_text(self, messages: list[dict], *, model: str, timeout_s: float, max_tokens: int = 96) -> str:
        """Một lần gọi ngắn, không JSON mode (dùng cho bước viết lại câu hỏi để truy xuất). `model` là model Groq;
        với Gemini dùng GEMINI_MODEL. 429 thì thử nhà cung cấp còn lại trong cùng hạn thời gian. Lỗi, mã khác 200,
        nội dung rỗng hay quá thời gian đều thành LLMUnavailable để bên gọi quay về cách cũ."""
        self._check_config()
        if not self.s.openai_compatible_llm:
            raise LLMUnavailable("Chỉ hỗ trợ Ollama Cloud/Groq/Gemini.", code="llm_unavailable")
        names = {"groq": model, "gemini": self.s.gemini_model, "ollama_cloud": self.s.ollama_cloud_small_model}
        targets = [_Target(p, names[p]) for p in self.s.cloud_providers()]
        targets = [t for t in targets if self._usable(t.model, max_tokens)]
        if not targets:
            raise LLMUnavailable("Hết hạn mức.", code="llm_rate_limited")
        deadline = time.perf_counter() + timeout_s
        for target in targets:
            url, headers = self._endpoint(target.provider)
            body = {"model": target.model, "messages": messages, "stream": False, "temperature": 0}
            if target.provider == "gemini":
                body["max_tokens"] = max_tokens + _GEMINI_THINKING_HEADROOM[self.s.gemini_reasoning_effort]
                body["reasoning_effort"] = self.s.gemini_reasoning_effort
            elif target.provider == "ollama_cloud":
                body["max_tokens"] = max_tokens + 512
                if target.model.lower().startswith("gpt-oss"):
                    body["reasoning_effort"] = "low"
            else:
                body["max_completion_tokens"] = max_tokens
                if target.model.lower().startswith("openai/gpt-oss"):
                    # gpt-oss luôn suy luận trước khi trả lời: giữ mức thấp và chừa token cho phần suy luận.
                    body["reasoning_effort"] = "low"
                    body["max_completion_tokens"] = max(max_tokens, 320)
            left = deadline - time.perf_counter()
            if left <= 0:
                raise LLMUnavailable("Hết thời gian.", code="llm_timeout")
            try:
                async with httpx.AsyncClient(timeout=left, transport=self._transport, trust_env=True) as client:
                    r = await asyncio.wait_for(client.post(url, headers=headers, json=body), left)
            except (asyncio.TimeoutError, httpx.TimeoutException) as exc:
                raise LLMUnavailable("Hết thời gian.", code="llm_timeout") from exc
            except httpx.HTTPError as exc:
                raise LLMUnavailable("Lỗi mạng.", code="llm_unavailable") from exc
            if r.status_code == 429:
                self._note_429(target, r, _retry_after(r))
                continue
            if r.status_code == 402 and target.provider == "ollama_cloud":
                self._note_no_credit()
                continue
            if r.status_code >= 500:
                self._note_overload(target)
                continue
            if r.status_code != 200:
                raise LLMUnavailable(f"Mã {r.status_code}.", code="llm_bad_request")
            try:
                content = r.json()["choices"][0]["message"]["content"]
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                raise LLMUnavailable("Phản hồi không hợp lệ.", code="llm_invalid_response") from exc
            if not isinstance(content, str) or not content.strip():
                raise LLMUnavailable("Phản hồi rỗng.", code="llm_invalid_response")
            return content.strip()
        raise LLMUnavailable("Hết hạn mức hoặc máy chủ AI quá tải.", code="llm_rate_limited")

    def _packet_message(self, packet) -> tuple:
        """(content, thinking) từ một phản hồi JSON trọn gói của Groq/Gemini hoặc Ollama."""
        msg = packet["choices"][0]["message"] if self.s.openai_compatible_llm else packet["message"]
        return msg["content"], msg.get("thinking")

    async def _stream(self, client: httpx.AsyncClient, url: str, headers: dict, body: dict,
                      on_progress: Callable[[str], None]) -> tuple[httpx.Response, tuple | None]:
        """Gửi một yêu cầu stream; trả (response, (content, thinking)), hoặc (response, None) khi mã khác 200
        hay gói JSON trọn vẹn không đọc được (thân đã được đọc để bên gọi xử lý như nhánh thường).

        Groq/Gemini gửi SSE (`data: {...}` … `data: [DONE]`), Ollama gửi NDJSON. Máy chủ bỏ qua stream và trả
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
                if self.s.openai_compatible_llm:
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


def _retry_after(r: httpx.Response) -> float:
    try:
        return float(r.headers.get("Retry-After") or 0)
    except ValueError:
        return 0.0


def _retry_delay(text: str) -> float:
    """Gemini 429: '"retryDelay": "37s"' (google.rpc.RetryInfo) hoặc 'retry in 37.2s' trong message -> giây."""
    m = re.search(r'"retryDelay"\s*:\s*"([\d.]+)s"', text or "") or re.search(r"retry in ([\d.]+)\s*s", text or "", re.I)
    return float(m.group(1)) if m else 0.0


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
