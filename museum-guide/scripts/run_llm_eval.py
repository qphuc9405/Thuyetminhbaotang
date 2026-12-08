#!/usr/bin/env python3
"""Đánh giá câu trả lời từ Ollama cục bộ qua backend đang chạy.

    python scripts/run_llm_eval.py [--limit 10] [--out /tmp/llm-eval]

In kết quả ra terminal. Chỉ ghi traces.jsonl, summary.json và phiếu chấm tay khi có --out.
Chỉ số tự động (proxy, không phải chân lý):
  - citation_page_accuracy: tỉ lệ nguồn được trích có trang/chunk thuộc kỳ vọng (câu trả lời được)
  - completeness_keywords: tỉ lệ must_include xuất hiện trong câu trả lời
  - abstention_accuracy: câu không có đáp án -> insufficient_evidence; câu có đáp án -> không từ chối
  - language_match: ngôn ngữ câu trả lời = ngôn ngữ câu hỏi
  - words theo hồ sơ câu hỏi; tỉ lệ có cảnh báo (ungrounded_years, no_valid_citations, short_answer)
Faithfulness / Naturalness / Readability / must_not_guess: chấm TAY trong human_rating.csv (thang 1–5).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
import time
from pathlib import Path
from contextlib import nullcontext
from urllib.parse import urlparse
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from app.services.text_utils import detect_language, fold  # noqa: E402

_SPACES = re.compile(r"[\u00a0\u2000-\u200b\u202f\u205f\u3000]")
_DASHES = re.compile(r"[\u2010-\u2015\u2212]")


def kw_fold(text: str) -> str:
    """fold() và coi dấu cách hẹp/không ngắt (U+202F…) là dấu cách, gạch nối Unicode (U+2011…) là '-', rồi bỏ khoảng trắng."""
    # Bỏ hẳn khoảng trắng để '89 m' khớp '89m', '24 / 24' khớp '24/24'.
    return re.sub(r"\s+", "", _DASHES.sub("-", _SPACES.sub(" ", fold(text))))


def page_ok(s: dict, it: dict) -> bool:
    if s["chunk_id"] in it["expected_chunk_ids"]:
        return True
    if s["source_id"] == "SRC001" and it["expected_pages"] and s["printed_page"] is not None:
        a, b = s["printed_page"], s["printed_page_end"] or s["printed_page"]
        return any(a - 1 <= p <= b + 1 for p in it["expected_pages"])
    return s["source_id"] in it["expected_source_ids"] and not it["expected_chunk_ids"] and s["source_id"] != "SRC001"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8077")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", nargs="+", help="ID câu hỏi, giữ thứ tự trong bộ đánh giá")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--allow-cloud", action="store_true", help="Cho phép đo backend dùng LLM cloud (Groq) thay vì Ollama offline")
    ap.add_argument("--delay-seconds", type=float, default=0.0, help="Nghỉ giữa hai câu để tránh hạn mức Groq (429)")
    a = ap.parse_args()
    if urlparse(a.base).hostname not in {"localhost", "127.0.0.1", "::1"}:
        ap.error("Chỉ đánh giá qua backend loopback.")
    items = json.loads((ROOT / "tests/evaluation/rag_test_dataset.json").read_text(encoding="utf-8"))["items"]
    if a.only:
        items = [it for it in items if it["test_id"] in a.only]
    if a.limit: items = items[: a.limit]
    if not items: ap.error("Không có câu hỏi phù hợp.")
    out = a.out
    if out: out.mkdir(parents=True, exist_ok=True)
    rows = []
    with httpx.Client(base_url=a.base, timeout=200, trust_env=False) as client, (
        (out / "traces.jsonl").open("w", encoding="utf-8") if out else nullcontext()
    ) as f:
        h = client.get("/api/health", timeout=10).raise_for_status().json()
        if not h["llm"]["configured"] or not (h.get("offline_mode") or a.allow_cloud):
            sys.exit("Backend cần bật chế độ offline và cấu hình Ollama cục bộ để đánh giá.")
        for n, it in enumerate(items):
            if n and a.delay_seconds > 0:
                time.sleep(a.delay_seconds)
            t0 = time.perf_counter()
            response = client.post("/api/chat", json={"message": it["question"], "language": it["language"],
                                                      "session_id": f"eval-{uuid4().hex}"}).raise_for_status()
            timing = {key: float(value) for key, value in re.findall(r"(\w+);dur=([\d.]+)", response.headers.get("Server-Timing", ""))}
            r = response.json()
            dt = time.perf_counter() - t0
            ans = r.get("answer", "")
            rec = {"test_id": it["test_id"], "question": it["question"], "category": it["category"], "answerable": it["answerable"], "latency_s": round(dt, 2), "model": h["llm"]["model"],
                   "mode": r.get("mode"), "profile": r.get("retrieval", {}).get("profile"), "answer": ans, "sources": r.get("sources", []), "warnings": r.get("warnings", []),
                   "insufficient": r.get("insufficient_evidence"), "words": len(re.findall(r"\w+", ans)), "timing_ms": timing}
            if f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            cited = [s for s in rec["sources"] if s.get("cited")]
            rec["cit_acc"] = (sum(page_ok(s, it) for s in cited) / len(cited)) if (cited and it["answerable"]) else None
            mi = it.get("must_include") or []
            rec["kw"] = (sum(1 for k in mi if kw_fold(k) in kw_fold(ans)) / len(mi)) if mi else None
            rec["abst_ok"] = (bool(rec["insufficient"]) == (not it["answerable"]))
            rec["lang_ok"] = detect_language(ans) == it["language"] if ans else False
            rows.append(rec)
            print(it["test_id"], rec["mode"], rec["profile"], rec["words"], "w", f"{dt:.1f}s", rec["warnings"][:2])
    def mean(xs): xs = [x for x in xs if x is not None]; return round(statistics.mean(xs), 3) if xs else None
    def timing_stats(xs):
        seq = sorted(xs)
        return {"n": len(seq), "median": round(statistics.median(seq), 2), "p95": round(seq[math.ceil(0.95 * len(seq)) - 1], 2)} if seq else None
    ans_rows = [x for x in rows if x["answerable"]]
    summary = {"n": len(rows), "model": h["llm"]["model"], "citation_page_accuracy": mean([x["cit_acc"] for x in ans_rows]), "completeness_keywords": mean([x["kw"] for x in ans_rows]),
               "abstention_accuracy": mean([float(x["abst_ok"]) for x in rows]), "language_match": mean([float(x["lang_ok"]) for x in rows]), "latency_s_mean": mean([x["latency_s"] for x in rows]),
               "words_by_profile": {p: mean([x["words"] for x in ans_rows if x["profile"] == p]) for p in {x["profile"] for x in ans_rows}},
               "warning_rate": mean([float(bool([w for w in x["warnings"] if not w.startswith("llm_error")])) for x in rows]),
               "n_answerable": len(ans_rows),
               "abstention_unanswerable": mean([float(x["abst_ok"]) for x in rows if not x["answerable"]]),
               "valid_label_rate": mean([float(not any(w.startswith("removed_unknown_citation_labels") for w in x["warnings"]))
                                          for x in rows if x["mode"] == "llm" and x["sources"]]),
               "timing_ms": {k: timing_stats(x["timing_ms"][k] for x in rows if k in x["timing_ms"] and
                                            (k not in {"llm", "rerank"} or x["timing_ms"][k] > 0))
                             for k in ("retrieval", "rerank", "llm", "total")},
               "note": "Điểm tự động đối chiếu nhãn/nguồn. Độ trung thực từng mệnh đề và độ tự nhiên cần người chấm."}
    if out:
        (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
        with (out / "human_rating.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["test_id", "question", "answer", "faithfulness_1_5", "relevance_1_5", "completeness_1_5", "naturalness_1_5", "readability_1_5", "violated_must_not_guess(y/n)", "notes"])
            for x in rows: writer.writerow([x["test_id"], x["question"], x["answer"], "", "", "", "", "", "", ""])
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
