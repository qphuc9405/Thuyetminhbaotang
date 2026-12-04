"""CHAT_PREWARM: làm nóng cache câu trả lời bằng các câu gợi ý của từng khu khi khởi động.

Chạy nền, tuần tự, cách nhau CHAT_PREWARM_DELAY_S giây; dừng ngay khi model báo hết hạn mức (429).
Câu trả lời đi qua đúng rag.answer (kiểm nguồn, từ chối) và chỉ được cache nếu đủ điều kiện như câu thường.
Mỗi câu tốn một lời gọi Groq: tiếng Việt khoảng 25 câu, nên mặc định chỉ làm nóng CHAT_PREWARM_LANGS=vi.
"""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

from ..core.exceptions import AppError
from ..schemas import VisitContext

log = logging.getLogger(__name__)


def prewarm_plan(path: Path, languages: list[str]) -> list[tuple[str, str, VisitContext | None]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    plan: list[tuple[str, str, VisitContext | None]] = []
    for lang in languages:
        for zone, qs in data.get("zones", {}).items():
            ctx = None if zone == "home" else VisitContext(zone_id=zone)
            plan += [(q, lang, ctx) for q in qs.get(lang, [])]
        for topic, qs in data.get("topics", {}).items():
            ctx = VisitContext(zone_id="museum", topic_id=topic)
            plan += [(q, lang, ctx) for q in qs.get(lang, [])]
    return plan


async def prewarm(app, path: Path) -> dict:
    s = app.state.settings
    langs = [x.strip() for x in s.chat_prewarm_langs.split(",") if x.strip()]
    done = cached = 0
    for i, (question, lang, ctx) in enumerate(prewarm_plan(path, langs)):
        if i:
            await asyncio.sleep(s.chat_prewarm_delay_s)
        scope = app.state.visits.resolve(ctx, lang) if ctx else None
        if ctx is not None and scope is None:
            continue
        try:
            result = await app.state.rag.answer(question, lang, [], scope)
        except AppError as e:
            log.warning("Prewarm dừng: %s", e.code)
            break
        done += 1
        warnings = result.payload.get("warnings", [])
        if "llm_error:llm_rate_limited" in warnings or result.trace.get("llm_error") == "llm_rate_limited":
            log.warning("Prewarm dừng vì hết hạn mức sau %d câu", done)
            break
        cached += int(not result.payload.get("insufficient_evidence"))
    log.info("Prewarm xong: %d câu đã hỏi, %d câu có câu trả lời", done, cached)
    return {"asked": done, "answered": cached}
