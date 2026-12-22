#!/usr/bin/env python3
"""Đánh giá bộ 200 câu hỏi thuyết minh (tests/evaluation/rag_q200_dataset.json).

    # Truy hồi ngoại tuyến (không gọi LLM): chỉ mục toàn kho và chỉ mục giới hạn theo context khu/chủ đề/hiện vật
    python scripts/run_q200_eval.py --mode retrieval --out data/imports/eval-runs/<ngày>-q200

    # Cổng bằng chứng qua pipeline thật (/api/chat, ContextManager, RagService) với LLM giả, không tốn quota
    python scripts/run_q200_eval.py --mode gate --out data/imports/eval-runs/<ngày>-q200

    # Câu trả lời thật qua backend đang chạy (Groq/Ollama). Dùng --subset llm cho 50 câu đại diện.
    python scripts/run_q200_eval.py --mode llm --subset llm --allow-cloud --delay-seconds 20 --out ...

Chỉ số:
  - Recall@K: tỉ lệ expected_chunk_ids nằm trong top K. Hit@K/MRR tính cả also_relevant_chunk_ids.
  - retrieval: "global" = index.search toàn kho; "scoped" = restrict_ids theo phạm vi ContextManager (như
    RagService._search_visit, không có focus theo ý định); "pipeline" = scoped nếu câu có context, ngược lại global.
    gate_pass = evidence_ok trên top hit (cùng ngưỡng RagService).
  - gate: llm_called (qua cổng tới model), reason khi bị chặn, recall trên danh sách retrieved của trace,
    ctx_expected (một expected chunk có trong ngữ cảnh gửi model), ctx_keywords (mọi expected_keywords có trong ngữ cảnh).
  - llm: chấm giống run_llm_eval.py (kw_fold, trích dẫn đúng chunk, từ chối đúng/nhầm, ngôn ngữ) + thời gian tới chữ
    đầu khi dùng --stream.
Không ghi file nào khi thiếu --out. Không ghi đè docs/retrieval_eval_results.json hay bộ gold.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import sys
import tempfile
import time
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
CALLER_CWD = Path.cwd()
os.chdir(ROOT / "backend")  # .env dùng đường dẫn tương đối theo thư mục backend
DATASET = ROOT / "tests/evaluation/rag_q200_dataset.json"
KS = (1, 3, 5, 10)

_SPACES = re.compile(r"[  -​  　]")
_DASHES = re.compile(r"[‐-―−]")


def kw_fold(text: str) -> str:
    """Giống run_llm_eval.kw_fold: fold(), chuẩn hóa dấu cách/gạch nối Unicode rồi bỏ khoảng trắng."""
    from app.services.text_utils import fold
    return re.sub(r"\s+", "", _DASHES.sub("-", _SPACES.sub(" ", fold(text))))


def load_items(path: Path, subset: str | None, only: list[str] | None, limit: int) -> list[dict]:
    items = json.loads(path.read_text(encoding="utf-8"))["items"]
    if subset == "llm":
        items = [it for it in items if it.get("llm_subset")]
    if only:
        items = [it for it in items if it["test_id"] in only]
    return items[:limit] if limit else items


def rank_metrics(ids: list[str], it: dict) -> dict:
    exp = it["expected_chunk_ids"]
    rel = set(exp) | set(it.get("also_relevant_chunk_ids") or [])
    out = {}
    for k in KS:
        top = ids[:k]
        out[f"recall@{k}"] = sum(c in top for c in exp) / len(exp)
        out[f"hit@{k}"] = float(any(c in rel for c in top))
    first = next((i for i, c in enumerate(ids[:10]) if c in rel), None)
    out["rr"] = 1 / (first + 1) if first is not None else 0.0
    out["first_rank"] = None if first is None else first + 1
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 3) if xs else None


def breakdown(rows: list[dict], prefix: str, keys=("recall@5", "recall@10", "hit@5", "rr")) -> dict:
    out = {}
    for dim in ("language", "zone", "qtype"):
        groups = defaultdict(list)
        for r in rows:
            groups[r[dim]].append(r)
        out[dim] = {g: {"n": len(rs), **{k: mean([r[prefix][k] for r in rs]) for k in keys}}
                    for g, rs in sorted(groups.items())}
    return out


def build_index():
    from app.config import Settings
    from app.database import repository as R
    from app.database.database import get_engine, session_scope
    from app.services.retrieval_service import create_retrieval
    from app.services.visit_context import ContextManager
    settings = Settings()
    get_engine(settings.database_url)
    with session_scope() as db:
        chunks, links, events = R.load_chunks(db), R.chunk_image_links(db), R.event_chunk_links(db)
    index = create_retrieval(settings, chunks)
    visits = ContextManager(Path(settings.images_root) / "knowledge_base/zones.json", chunks, links, events)
    return settings, chunks, index, visits


def run_retrieval(items: list[dict], out: Path | None) -> None:
    from app.schemas import VisitContext
    from app.services.rag_service import evidence_ok
    settings, chunks, index, visits = build_index()
    if settings.rag_retrieval_mode != "sparse" and index.dense is None:
        sys.exit("Chưa có chỉ mục dense (Chroma). Chạy ./run.sh build-index hoặc đặt RAG_RETRIEVAL_MODE=sparse.")
    status = {c["chunk_id"]: c["verification_status"] for c in chunks}
    rows, lat = [], []

    def gate(hits, qp):
        return evidence_ok(hits, min_cov=0.5, min_cos=0.06, unknown_entities=qp.get("unknown_entities"),
                           dense_min=settings.rag_gate_dense_min if qp.get("mode") != "sparse" else None,
                           dense_cov=settings.rag_gate_dense_cov)

    for it in items:
        t0 = time.perf_counter()
        g_hits, g_qp = index.search(it["question"], k=10)
        lat.append((time.perf_counter() - t0) * 1000)
        row = {k: it[k] for k in ("test_id", "question", "language", "zone", "qtype", "should_refuse")}
        row["context"] = it.get("context")
        row["global_top"] = [h.chunk_id for h in g_hits]
        row["global_gate"] = gate(g_hits, g_qp)
        scope = visits.resolve(VisitContext(**it["context"]), it["language"]) if it.get("context") else None
        row["scope_ok"] = scope is not None if it.get("context") else None
        if scope is not None:
            s_hits, s_qp = index.search(it["question"], k=10, restrict_ids=scope.chunk_ids)
            row["scoped_top"] = [h.chunk_id for h in s_hits]
            row["scoped_gate"] = gate(s_hits, s_qp)
            row["expected_in_scope"] = all(c in scope.chunk_ids for c in it["expected_chunk_ids"]) if it["expected_chunk_ids"] else None
        p_ids = row.get("scoped_top", row["global_top"])
        row["pipeline_gate"] = row.get("scoped_gate", row["global_gate"])
        if not it["should_refuse"]:
            missing = [c for c in it["expected_chunk_ids"] if status.get(c) != "reviewed_verified"]
            row["missing_or_unverified_gold"] = missing
            row["global"] = rank_metrics(row["global_top"], it)
            row["pipeline"] = rank_metrics(p_ids, it)
            if "scoped_top" in row:
                row["scoped"] = rank_metrics(row["scoped_top"], it)
            row["expected"] = it["expected_chunk_ids"]
        rows.append(row)
        print(f"{row['test_id']} {row['language']} {row['zone']:9} {row['qtype']:12} "
              + (f"g@5={row['global']['recall@5']:.2f} p@5={row['pipeline']['recall@5']:.2f} rank={row['pipeline']['first_rank']}"
                 if not it["should_refuse"] else f"refuse gate_pass={row['pipeline_gate']}"))
    ans = [r for r in rows if not r["should_refuse"]]
    un = [r for r in rows if r["should_refuse"]]
    ctx_rows = [r for r in ans if "scoped" in r]
    summary = {
        "config": {"retrieval_mode": settings.rag_retrieval_mode, "backend": index.backend, "rerank": settings.rag_rerank_enabled,
                   "n_chunks": len(chunks), "database": settings.database_url.rsplit("/", 1)[-1], "n_items": len(rows)},
        "pipeline": {k: mean([r["pipeline"][k] for r in ans]) for k in ("recall@1", "recall@3", "recall@5", "recall@10", "hit@5", "hit@10", "rr")},
        "global": {k: mean([r["global"][k] for r in ans]) for k in ("recall@1", "recall@3", "recall@5", "recall@10", "hit@5", "hit@10", "rr")},
        "context_items": {"n": len(ctx_rows),
                          "global_recall@5": mean([r["global"]["recall@5"] for r in ctx_rows]),
                          "scoped_recall@5": mean([r["scoped"]["recall@5"] for r in ctx_rows]),
                          "expected_in_scope": f"{sum(bool(r['expected_in_scope']) for r in ctx_rows)}/{len(ctx_rows)}"},
        "gate": {"answerable_pass": f"{sum(r['pipeline_gate'] for r in ans)}/{len(ans)}",
                 "refuse_blocked": f"{sum(not r['pipeline_gate'] for r in un)}/{len(un)}",
                 "refuse_passed_ids": [r["test_id"] for r in un if r["pipeline_gate"]],
                 "answerable_blocked_ids": [r["test_id"] for r in ans if not r["pipeline_gate"]]},
        "by_pipeline": breakdown(ans, "pipeline"),
        "latency_ms": {"median": round(statistics.median(lat), 1), "p95": round(sorted(lat)[math.ceil(0.95 * len(lat)) - 1], 1)},
        "scope_unresolved": [r["test_id"] for r in rows if r["scope_ok"] is False],
        "gold_problems": [r["test_id"] for r in ans if r["missing_or_unverified_gold"]],
    }
    summary["worst"] = [{"test_id": r["test_id"], "question": r["question"], "language": r["language"], "zone": r["zone"],
                         "qtype": r["qtype"], "pipeline_recall@10": r["pipeline"]["recall@10"], "first_rank": r["pipeline"]["first_rank"],
                         "expected": r["expected"], "top3": r.get("scoped_top", r["global_top"])[:3]}
                        for r in sorted(ans, key=lambda r: (r["pipeline"]["rr"], r["pipeline"]["recall@10"], r["global"]["rr"]))[:15]]
    print(json.dumps({k: v for k, v in summary.items() if k not in ("by_pipeline", "worst")}, ensure_ascii=False, indent=1))
    if out:
        out.mkdir(parents=True, exist_ok=True)
        (out / "retrieval_rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        (out / "retrieval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


def run_gate(items: list[dict], out: Path | None, env: list[str]) -> None:
    import httpx
    for kv in env:
        key, _, value = kv.partition("=")
        os.environ[key] = value
    os.environ["REQUIRE_TICKET_ACCESS"] = "false"
    from fastapi.testclient import TestClient
    from app.config import Settings
    from app.main import create_app
    from app.services.llm_service import LLMService
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body)
        content = json.dumps({"statements": [], "used_images": []})
        if body.get("stream"):
            text = "data: " + json.dumps({"choices": [{"delta": {"content": content}}]}) + "\n\ndata: [DONE]\n\n"
            return httpx.Response(200, text=text, headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}], "message": {"content": content}})

    tmp = Path(tempfile.mkdtemp(prefix="q200-gate-"))
    settings = Settings(runtime_db_path=tmp / "runtime.db", require_ticket_access=False, operations_database_url=None,
                        chat_prewarm=False, chat_cache_ttl_s=0)
    app = create_app(settings, llm=LLMService(settings, transport=httpx.MockTransport(handler)))
    rows = []
    with TestClient(app) as client:
        rag, index = app.state.rag, app.state.index
        original = rag.answer
        last: dict = {}

        async def traced(*args, **kwargs):
            result = await original(*args, **kwargs)
            last.clear(); last.update(result.trace)
            return result

        rag.answer = traced
        for it in items:
            calls.clear(); last.clear()
            payload = {"message": it["question"], "language": it["language"], "session_id": f"q200-{uuid4().hex[:12]}"}
            if it.get("context"):
                payload["context"] = it["context"]
            r = client.post("/api/chat", json=payload)
            # Lượt chính tới model là lượt có CONTEXT; lượt viết lại truy vấn (nếu bật) không tính là qua cổng.
            answer_calls = [c for c in calls if "CONTEXT" in (c.get("messages") or [{}])[-1].get("content", "")]
            retrieved = [h["chunk_id"] for h in last.get("retrieved", [])]
            passages = []
            try:
                passages = [p["content"] for p in json.loads(last.get("llm_context") or "{}").get("passages", [])]
            except ValueError:
                passages = [last.get("llm_context") or ""]
            ctx_text = kw_fold(" ".join(passages))
            prefixes = [kw_fold(index.chunk(c)["content"][:60]) for c in it["expected_chunk_ids"] if index.chunk(c)]
            row = {k: it[k] for k in ("test_id", "question", "language", "zone", "qtype", "should_refuse")}
            row.update(status=r.status_code, llm_called=bool(answer_calls), mode=last.get("mode"), reason=last.get("reason"),
                       retrieved=retrieved[:10], n_context=len(passages),
                       retrieval_ms=last.get("retrieval_ms"))
            if not it["should_refuse"]:
                row["retrieved_metrics"] = rank_metrics(retrieved, it)
                row["ctx_expected"] = any(p in ctx_text for p in prefixes) if passages else False
                row["ctx_keywords"] = all(kw_fold(k) in ctx_text for k in it["expected_keywords"]) if passages else False
            rows.append(row)
            print(f"{row['test_id']} {row['language']} {row['zone']:9} {row['qtype']:12} llm={str(row['llm_called']):5} "
                  f"reason={row['reason'] or ''} ctx_exp={row.get('ctx_expected')}")
    ans = [r for r in rows if not r["should_refuse"]]
    un = [r for r in rows if r["should_refuse"]]
    reasons = defaultdict(int)
    for r in rows:
        if not r["llm_called"]:
            reasons[str(r["reason"])] += 1
    summary = {
        "n": len(rows),
        "answerable_reach_llm": f"{sum(r['llm_called'] for r in ans)}/{len(ans)}",
        "answerable_ctx_expected": f"{sum(bool(r['ctx_expected']) for r in ans)}/{len(ans)}",
        "answerable_ctx_keywords": f"{sum(bool(r['ctx_keywords']) for r in ans)}/{len(ans)}",
        "refuse_blocked_before_llm": f"{sum(not r['llm_called'] for r in un)}/{len(un)}",
        "refuse_reaching_llm": [r["test_id"] for r in un if r["llm_called"]],
        "answerable_blocked": [{"id": r["test_id"], "reason": r["reason"]} for r in ans if not r["llm_called"]],
        "retrieved_recall@5": mean([r["retrieved_metrics"]["recall@5"] for r in ans]),
        "retrieved_mrr": mean([r["retrieved_metrics"]["rr"] for r in ans]),
        "blocked_reasons": dict(reasons),
        "by_language_ctx_expected": {lang: f"{sum(bool(r['ctx_expected']) for r in ans if r['language'] == lang)}/"
                                           f"{sum(r['language'] == lang for r in ans)}" for lang in ("vi", "en", "zh")},
        "missing_ctx_expected": [r["test_id"] for r in ans if not r["ctx_expected"]],
        "note": "LLM giả trả statements rỗng; chỉ đo truy hồi + cổng + ngữ cảnh gửi model, không đo câu trả lời.",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if out:
        out.mkdir(parents=True, exist_ok=True)
        (out / "gate_rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        (out / "gate_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


def run_llm(items: list[dict], a) -> None:
    import httpx
    from app.services.text_utils import detect_language
    if urlparse(a.base).hostname not in {"localhost", "127.0.0.1", "::1"}:
        sys.exit("Chỉ đánh giá qua backend loopback.")
    out = a.out
    if out:
        out.mkdir(parents=True, exist_ok=True)
    rows = []
    with httpx.Client(base_url=a.base, timeout=200, trust_env=False) as client, (
        (out / "traces.jsonl").open("w", encoding="utf-8") if out else nullcontext()
    ) as f:
        h = client.get("/api/health", timeout=10).raise_for_status().json()
        if not h["llm"]["configured"] or not (h.get("offline_mode") or a.allow_cloud):
            sys.exit("Backend chưa cấu hình LLM offline; với Groq thêm --allow-cloud.")
        for n, it in enumerate(items):
            if n and a.delay_seconds > 0:
                time.sleep(a.delay_seconds)
            payload = {"message": it["question"], "language": it["language"], "session_id": f"q200-{uuid4().hex}"}
            if it.get("context"):
                payload["context"] = it["context"]
            t0 = time.perf_counter()
            first_token = None
            if a.stream:
                # api/chat.py gửi "event: status|delta|reset|done|error" rồi "data: <json>".
                r, event = {}, ""
                with client.stream("POST", "/api/chat/stream", json=payload) as resp:
                    if resp.status_code == 429:
                        print(it["test_id"], "429 – dừng để tránh vượt hạn mức"); break
                    resp.raise_for_status()
                    for line in resp.iter_lines():
                        if line.startswith("event:"):
                            event = line[6:].strip()
                            if event in ("delta", "reset") and first_token is None:
                                first_token = time.perf_counter() - t0
                        elif line.startswith("data:") and event in ("done", "error"):
                            try:
                                r = json.loads(line[5:].strip())
                            except ValueError:
                                r = {}
                timing = {}
            else:
                response = client.post("/api/chat", json=payload)
                if response.status_code == 429:
                    print(it["test_id"], "429 – dừng để tránh vượt hạn mức"); break
                response.raise_for_status()
                timing = {k: float(v) for k, v in re.findall(r"(\w+);dur=([\d.]+)", response.headers.get("Server-Timing", ""))}
                r = response.json()
            dt = time.perf_counter() - t0
            ans = r.get("answer", "")
            rec = {"test_id": it["test_id"], "question": it["question"], "language": it["language"], "zone": it["zone"],
                   "qtype": it["qtype"], "should_refuse": it["should_refuse"], "latency_s": round(dt, 2),
                   "first_token_s": round(first_token, 2) if first_token is not None else None, "model": h["llm"]["model"],
                   "mode": r.get("mode"), "answer": ans, "sources": r.get("sources", []), "warnings": r.get("warnings", []),
                   "insufficient": r.get("insufficient_evidence"), "timing_ms": timing}
            if f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            rel = set(it["expected_chunk_ids"]) | set(it.get("also_relevant_chunk_ids") or [])
            cited = [s for s in rec["sources"] if s.get("cited")]
            rec["cit_acc"] = (sum(s.get("chunk_id") in rel for s in cited) / len(cited)) if (cited and not it["should_refuse"]) else None
            rec["cit_hit"] = any(s.get("chunk_id") in rel for s in cited) if not it["should_refuse"] else None
            groups = it.get("answer_keywords") or []
            rec["kw"] = (sum(any(kw_fold(k) in kw_fold(ans) for k in g) for g in groups) / len(groups)) if groups else None
            refused = bool(rec["insufficient"])
            rec["refuse_ok"] = refused == it["should_refuse"]
            rec["false_refusal"] = refused and not it["should_refuse"]
            rec["lang_ok"] = detect_language(ans) == it["language"] if ans else False
            rows.append(rec)
            print(it["test_id"], it["language"], rec["mode"], f"{dt:.1f}s", "refused" if refused else "", rec["warnings"][:2])
    ans_rows = [x for x in rows if not x["should_refuse"]]
    un_rows = [x for x in rows if x["should_refuse"]]
    def stats(xs):
        xs = sorted(x for x in xs if x is not None)
        return {"n": len(xs), "median": round(statistics.median(xs), 2), "p95": round(xs[math.ceil(0.95 * len(xs)) - 1], 2)} if xs else None
    summary = {
        "n": len(rows), "model": rows[0]["model"] if rows else None,
        "answerable_correct_refusal_free": f"{sum(not x['false_refusal'] for x in ans_rows)}/{len(ans_rows)}",
        "false_refusals": [x["test_id"] for x in ans_rows if x["false_refusal"]],
        "refuse_correct": f"{sum(x['refuse_ok'] for x in un_rows)}/{len(un_rows)}",
        "refuse_missed": [x["test_id"] for x in un_rows if not x["refuse_ok"]],
        "completeness_keywords": mean([x["kw"] for x in ans_rows if not x["false_refusal"]]),
        "full_keyword_answers": f"{sum(x['kw'] == 1.0 for x in ans_rows)}/{sum(x['kw'] is not None for x in ans_rows)}",
        "citation_accuracy": mean([x["cit_acc"] for x in ans_rows]),
        "citation_hit": mean([float(x["cit_hit"]) for x in ans_rows if x["cit_hit"] is not None]),
        "language_match": mean([float(x["lang_ok"]) for x in rows]),
        "latency_s": stats([x["latency_s"] for x in rows]), "first_token_s": stats([x["first_token_s"] for x in rows]),
        "by_language_kw": {lang: mean([x["kw"] for x in ans_rows if x["language"] == lang]) for lang in ("vi", "en", "zh")},
        "note": "Điểm tự động; độ trung thực từng mệnh đề cần người chấm trong human_rating.csv.",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if out:
        import csv
        (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
        with (out / "human_rating.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["test_id", "question", "answer", "faithfulness_1_5", "relevance_1_5", "completeness_1_5", "naturalness_1_5", "notes"])
            for x in rows:
                w.writerow([x["test_id"], x["question"], x["answer"], "", "", "", "", ""])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("retrieval", "gate", "llm"), required=True)
    ap.add_argument("--dataset", type=Path, default=DATASET)
    ap.add_argument("--subset", choices=("all", "llm"), default="all")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--env", nargs="*", default=[], help="(gate) ghi đè cấu hình, vd. RAG_RETRIEVAL_MODE=sparse")
    ap.add_argument("--base", default="http://127.0.0.1:8077", help="(llm) backend loopback")
    ap.add_argument("--allow-cloud", action="store_true", help="(llm) cho phép backend dùng Groq")
    ap.add_argument("--delay-seconds", type=float, default=0.0, help="(llm) nghỉ giữa hai câu để tránh 429")
    ap.add_argument("--stream", action="store_true", help="(llm) gọi /api/chat/stream để đo thời gian tới chữ đầu")
    a = ap.parse_args()
    if a.out:
        a.out = (CALLER_CWD / a.out).resolve()
    dataset = a.dataset if a.dataset.is_absolute() else (CALLER_CWD / a.dataset).resolve()
    items = load_items(dataset, a.subset if a.subset != "all" else None, a.only, a.limit)
    if not items:
        ap.error("Không có câu hỏi phù hợp.")
    if a.mode == "retrieval":
        run_retrieval(items, a.out)
    elif a.mode == "gate":
        run_gate(items, a.out, a.env)
    else:
        run_llm(items, a)


if __name__ == "__main__":
    main()
