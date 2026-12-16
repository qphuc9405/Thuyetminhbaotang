#!/usr/bin/env python3
"""Đo truy xuất và câu trả lời của bảo tàng qua model cục bộ đã cài.

Chạy từ repo bằng .venv/bin/python. Lịch sử thử nghiệm nằm trong thư mục tạm.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

MODEL = "qwen3:4b-instruct-2507-q4_K_M"


@dataclass(frozen=True)
class Question:
    zone: str
    text: str
    chunks: tuple[str, ...]
    facts: tuple[str, ...] = ()
    previous: str = ""
    language: str = "vi"

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(f"V17-{chunk}-{self.language}" for chunk in self.chunks)


QUESTIONS = (
    Question("bridge", "Cầu Hiền Lương được xây lần đầu khi nào?", ("cau-dau-tien",), ("1928",)),
    Question("flag", "Ở Kỳ đài Hiền Lương, ai may cờ và ai vá cờ?", ("me-va-co",),
             ("Nguyễn Đức Lãng", "Nguyễn Thị Diệm")),
    Question("monument", "Tượng làm bằng gì?", ("vat-lieu",), ("đá xanh", "Thanh Hóa")),
    Question("monument", "Còn được tạc bằng gì?", ("vat-lieu",), ("đá xanh", "Thanh Hóa"),
             previous="Tượng đài Khát vọng thống nhất có ý nghĩa gì?"),
    Question("union", "Muốn qua giới tuyến thời đó cần điều kiện gì?", ("qua-gioi-tuyen",), ("Ban Liên hợp",)),
    Question("museum", "Khu phi quân sự rộng bao nhiêu?", ("gioi-tuyen",), ("5 km",)),
    Question("bridge", "When was Hien Luong Bridge first built?", ("cau-dau-tien",), ("1928",), language="en"),
    Question("bridge", "贤良桥最早是什么时候建造的？", ("cau-dau-tien",), ("1928",), language="zh"),
    Question("flag", "Chuyện gì xảy ra với cột cờ năm 1967?", ()),
)


class CaptureOnly:
    async def chat(self, messages, **kwargs):
        return SimpleNamespace(content='{"answer":"","used_sources":[],"explanation":""}',
                               model="retrieval-test", elapsed_ms=0, usage=None)


def cli() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Thư mục Thuyetminhbaotang")
    parser.add_argument("--archive", type=Path, help="Thư mục kho-moi đã giải nén")
    parser.add_argument("--report", type=Path, default=Path.cwd() / "ket_qua_bao_tang.json")
    parser.add_argument("--model", default=MODEL, help="Tag model Ollama có sẵn")
    parser.add_argument("--port", type=int, default=11434, help="Cổng Ollama trên 127.0.0.1")
    parser.add_argument("--sparse", action="store_true", help="Dùng chế độ từ khóa")
    parser.add_argument("--retrieval-only", action="store_true", help="Chỉ đo đoạn tư liệu, bỏ qua sinh câu")
    return parser.parse_args()


async def measure(st, settings, *, retrieval_only: bool, sparse: bool) -> dict:
    from app.core.exceptions import AppError
    from app.schemas import VisitContext
    from app.services.llm_service import LLMService
    from app.services.text_utils import fold

    missing = sorted({cid for question in QUESTIONS for cid in question.ids if cid not in st.index.by_id})
    if missing:
        raise ValueError("Kho khác phiên bản kiểm thử. Thiếu đoạn " + ", ".join(missing))
    guide = st.rag
    model = LLMService(settings)
    search = st.index.search
    search_modes: list[str] = []

    def record_search(*args, **kwargs):
        hits, query_plan = search(*args, **kwargs)
        search_modes.append(query_plan.get("mode", "unknown"))
        return hits, query_plan

    async def retrieve(question):
        ids = VisitContext(zone_id=question.zone)
        scope = st.visits.resolve(ids, question.language)
        if scope is None:
            raise ValueError(f"Không tìm thấy khu {question.zone} trong danh mục.")
        history = [{"role": "user", "content": question.previous, "ctx": ids.model_dump(exclude_none=True)}] if question.previous else []
        return await guide.answer(question.text, question.language, history, scope)

    def metrics(result, question):
        contexts = result.trace["context_chunk_ids"]
        first_expected = next((pos for pos, cid in enumerate(contexts, 1) if cid in question.ids), None)
        return {
            "context_ids": contexts,
            "expected_rank": first_expected,
            "archive_pass": bool(first_expected) if question.ids else not contexts,
            "search_modes": list(search_modes),
            "retrieval_ms": round(result.trace["retrieval_ms"], 1),
        }

    def judgement(result, question):
        payload = result.payload
        answer = payload["answer"]
        labels = [row["chunk_id"] for row in payload.get("sources", [])]
        folded = fold(answer)
        missing_facts = []
        for fact in question.facts:
            pattern = re.escape(fold(fact)).replace(r"\ ", r"\s+")
            if fact == "5 km":
                pattern = r"(?<![\d.,])5\s*(?:km|ki[- ]?lo[- ]?met)\b"
            if not re.search(pattern, folded):
                missing_facts.append(fact)
        if not question.ids:
            status = "chưa gắn nguồn sai" if not labels else "kiểm tra nguồn"
        else:
            status = ("đạt dữ kiện và nguồn" if not missing_facts and set(labels) & set(question.ids)
                      and not payload.get("insufficient_evidence") else "cần xem lại")
        return {
            "answer": answer,
            "citations": labels,
            "missing_fact_cues": missing_facts,
            "insufficient_evidence": payload.get("insufficient_evidence"),
            "warnings": payload.get("warnings", []),
            "generation_ms": round(result.trace["generation_ms"], 1),
            "check": status,
        }

    report = {"backend": st.index.backend, "model": None if retrieval_only else settings.ollama_model,
              "archive_records": len(st.index.chunks), "questions": []}
    with patch.object(st.index, "search", side_effect=record_search):
        for question in QUESTIONS:
            search_modes.clear()
            result = await retrieve(question)
            entry = {"question": question.text, "zone": question.zone, "previous_question": question.previous or None,
                     "expected_chunks": list(question.ids), **metrics(result, question)}
            report["questions"].append(entry)
            rank = entry["expected_rank"]
            label = f"đoạn chuẩn ở vị trí {rank}" if rank else (
                "đúng, kho chưa có đoạn cho mốc này" if entry["archive_pass"] else "cần xem lại truy xuất")
            print(f"[Truy xuất] {question.text} — {label}", flush=True)

        report["any_dense_fallback"] = not sparse and any(
            "hybrid" not in entry["search_modes"] or "sparse" in entry["search_modes"]
            for entry in report["questions"]
        )
        if retrieval_only:
            return report
        guide.llm = model
        for question, entry in zip(QUESTIONS, report["questions"]):
            try:
                result = await retrieve(question)
                entry["qwen_rag"] = judgement(result, question)
                if question.ids:
                    oracle = [st.index.chunk(cid) for cid in question.ids]
                    with patch("app.services.rag_service.reference_chunks", return_value=oracle):
                        result = await retrieve(question)
                    entry["qwen_given_evidence"] = judgement(result, question)
                rag = entry["qwen_rag"]["check"]
                oracle_result = entry.get("qwen_given_evidence", {}).get("check")
                detail = f" | Tư liệu chọn sẵn {oracle_result}" if oracle_result else ""
                print(f"[Qwen] {question.text} — RAG {rag}{detail}", flush=True)
            except AppError as error:
                report["model_error"] = {"code": error.code, "message": error.message, "question": question.text}
                print(f"[Qwen] {error.message}", file=sys.stderr, flush=True)
                break

    return report


async def run(args: argparse.Namespace) -> int:
    repo = args.repo.expanduser().resolve()
    backend = repo / "museum-guide/backend"
    archive = (args.archive or repo.parent / "kho_bao_tang_vi_tuyen_17/kho-moi").expanduser().resolve()
    sqlite_path = archive / "data/published/museum-guide.db"
    if not (backend / "app/services/reference_retrieval.py").is_file():
        raise ValueError("Hãy chạy trong repo Thuyetminhbaotang đã cài bản sửa truy xuất.")
    if not sqlite_path.is_file():
        raise ValueError(f"Không thấy kho SQLite tại {sqlite_path}. Chỉ thư mục kho-moi bằng --archive.")
    sys.path.insert(0, str(backend))
    from app.config import Settings
    from app.main import create_app

    with TemporaryDirectory(prefix="kiem-thu-bao-tang-") as tmp:
        work = Path(tmp)
        settings = Settings(
            _env_file=backend / ".env",
            database_url=f"sqlite:///{sqlite_path.as_uri()}?mode=ro&uri=true",
            runtime_db_path=work / "runtime.db", audio_cache_dir=str(work / "audio"),
            operations_backend="sqlite", require_ticket_access=False, images_root=str(archive),
            vector_db_path=archive / "data/chroma", embedding_backend="tfidf" if args.sparse else "onnx",
            rag_retrieval_mode="sparse" if args.sparse else "hybrid",
            llm_provider="ollama", ollama_host=f"http://127.0.0.1:{args.port}", ollama_model=args.model,
            offline_mode=True, chat_mode="rag_reference", chat_prewarm=False,
        )
        app = create_app(settings, llm=CaptureOnly())
        async with app.router.lifespan_context(app):
            st = app.state
            if not args.sparse and st.index.dense is None:
                raise ValueError("Chưa nạp được E5/Chroma. Chạy dự án kho mới ở chế độ hybrid để dựng chỉ mục. "
                                 "Dùng --sparse nếu chỉ muốn đo từ khóa và Qwen.")
            print(f"Đang đo trên {st.index.backend} với {len(st.index.chunks)} đoạn.", flush=True)
            report = await measure(st, settings, retrieval_only=args.retrieval_only, sparse=args.sparse)

    path = args.report.expanduser().resolve()
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    count = sum(item["archive_pass"] for item in report["questions"])
    print(f"Truy xuất đạt {count}/{len(QUESTIONS)}. Kết quả chi tiết lưu ở {path}", flush=True)
    if report["any_dense_fallback"]:
        print("Chroma có lượt rơi về từ khóa. Xem search_modes trong báo cáo.", file=sys.stderr)
    if report.get("model_error") or report["any_dense_fallback"]:
        return 2
    needs_review = any(item.get(key, {}).get("check") in {"cần xem lại", "kiểm tra nguồn"}
                       for item in report["questions"] for key in ("qwen_rag", "qwen_given_evidence"))
    return int(count != len(QUESTIONS) or needs_review)


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(run(cli())))
    except (ValueError, OSError, ImportError) as exc:
        raise SystemExit(str(exc)) from None
