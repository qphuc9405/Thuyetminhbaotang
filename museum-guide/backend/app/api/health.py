from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import models as M
from ..database.database import get_session

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(request: Request, db: Session = Depends(get_session)):
    st = request.app.state
    tts_languages = st.tts.languages
    return {
        "status": "ok", "version": "1.0.0", "offline_mode": st.settings.offline_mode,
        "operations": {"backend": st.settings.operations_backend, "ticket_access_required": st.settings.require_ticket_access,
                       "database": st.settings.mongodb_database if st.mongo is not None else 'runtime-sqlite'},
        "database": {"ok": True, "chunks": db.scalar(select(func.count()).select_from(M.Chunk)), "images": db.scalar(select(func.count()).select_from(M.Image)),
                     "pages": db.scalar(select(func.count()).select_from(M.Page)), "events": db.scalar(select(func.count()).select_from(M.Event))},
        "retrieval": {"backend": st.index.backend, "mode": st.index.mode if st.index.dense else "sparse",
                      "dense_ready": st.index.dense is not None, "reranker_ready": st.index.neural is not None,
                      "reranker_model": st.index.neural.name if st.index.neural else None,
                      "image_retrieval": "metadata-based (không có image embedding)"},
        "llm": {"chat_mode": st.settings.chat_mode, "configured": st.settings.llm_configured,
                "provider": st.settings.llm_provider,
                "model": st.settings.effective_llm_model, "host": st.settings.llm_host},
        "tts": {"configured": any(tts_languages.values()), "provider": st.settings.tts_provider, "languages": tts_languages,
                "cache_enabled": st.settings.tts_cache_enabled,
                "model": {"piper": "piper-onnx", "kokoro": st.settings.kokoro_model,
                          "elevenlabs": st.settings.elevenlabs_model, "edge": "edge-tts",
                          "azure": "azure-speech"}[st.settings.tts_provider]},
    }
