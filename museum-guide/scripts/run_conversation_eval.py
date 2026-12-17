#!/usr/bin/env python3
"""Đo hội thoại nhiều lượt và độ trễ qua backend đang chạy (POST /api/chat/stream).

    python scripts/run_conversation_eval.py --out /tmp/conv-eval [--only C01 C05] [--delay-seconds 3]

Mỗi hội thoại dùng một session_id; mỗi lượt gửi kèm context {zone_id, topic_id?, item_id?} như frontend.
Đo cho từng lượt:
  - ttft_s: thời gian tới sự kiện `delta`/`reset` đầu tiên (bản nháp đầu tiên khách thấy)
  - total_s: thời gian tới `done` (hoặc `error`)
  - server_timing: retrieval/rerank/llm/total (ms) trong payload `done`
Chấm tự động (proxy, không thay chấm tay):
  - expect_terms: mọi nhóm phải có ít nhất một cụm xuất hiện trong câu trả lời (so khớp sau fold)
  - forbid_terms: không cụm nào được xuất hiện
  - từ chối: answerable=false phải insufficient_evidence; answerable=true mà từ chối là từ chối nhầm
  - lỗi llm_rate_limited (429) được đếm riêng, không thử lại
Ghi turns.jsonl và summary.json vào --out (thư mục tạm, không ghi vào repo).
Token usage chỉ có trong trace nội bộ (không qua API công khai), nên script này không đọc được.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from app.services.text_utils import fold  # noqa: E402

CASES = ROOT / "tests/evaluation/conversation_cases.json"


_SPACES = re.compile(r"[\u00a0\u2000-\u200b\u202f\u205f\u3000]")
# Đuôi từ tiếng Anh được chấp nhận sau cụm Latin ('destroy' khớp 'destroyed').
_EN_SUFFIX = r"(?:s|es|ed|d|ing|ion)?"


def has_term(text: str, term: str) -> bool:
    """So khớp sau fold (khoảng trắng Unicode như U+202F coi là dấu cách); cụm chữ/số Latin cần ranh giới từ
    để '12' không khớp '1912', 'loa' không khớp 'loai'. Cụm kết thúc bằng chữ cái nhận thêm đuôi tiếng Anh."""
    t = _SPACES.sub(" ", fold(term))
    text = _SPACES.sub(" ", text)
    if re.fullmatch(r"[\w .,'-]+", t, flags=re.ASCII):
        suffix = _EN_SUFFIX if t[-1:].isalpha() else ""
        return re.search(r"(?<![\w])" + re.escape(t) + suffix + r"(?![\w])", text, flags=re.ASCII) is not None
    return t in text


def stream_turn(client: httpx.Client, body: dict) -> dict:
    t0 = time.perf_counter()
    ttft = None
    event = None
    out = {"error": None, "payload": None}
    with client.stream("POST", "/api/chat/stream", json=body) as r:
        if r.status_code != 200:
            r.read()
            try:
                err = r.json()
                code = (err.get("error") or {}).get("code") or f"http_{r.status_code}"
            except ValueError:
                code = f"http_{r.status_code}"
            out["error"] = code
            out["total_s"] = time.perf_counter() - t0
            out["ttft_s"] = None
            return out
        for line in r.iter_lines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:") and event:
                data = json.loads(line[5:].strip())
                if event in ("delta", "reset") and ttft is None:
                    ttft = time.perf_counter() - t0
                elif event == "done":
                    out["payload"] = data
                    break
                elif event == "error":
                    out["error"] = (data.get("error") or {}).get("code", "unknown")
                    break
                event = None
    out["total_s"] = time.perf_counter() - t0
    out["ttft_s"] = ttft
    return out


def score(turn: dict, res: dict) -> dict:
    p = res["payload"] or {}
    answer = p.get("answer", "") if p else ""
    text = fold(answer)
    insufficient = bool(p.get("insufficient_evidence")) if p else None
    missing = [g for g in turn["expect_terms"] if not any(has_term(text, x) for x in g)]
    forbidden = [x for x in turn["forbid_terms"] if has_term(text, x)]
    rec = {"answer": answer, "insufficient": insufficient, "missing_groups": missing, "forbidden_hits": forbidden,
           "mode": p.get("mode"), "warnings": p.get("warnings", []),
           "sources": [s.get("source_id") for s in p.get("sources", []) if s.get("cited")],
           "server_timing": p.get("server_timing")}
    if res["error"]:
        rec["ok"] = False
        rec["outcome"] = "error"
    elif not turn["answerable"]:
        rec["ok"] = insufficient
        rec["outcome"] = "abstain_ok" if insufficient else "answered_unanswerable"
    elif insufficient:
        rec["ok"] = False
        rec["outcome"] = "false_refusal"
    else:
        rec["ok"] = not missing and not forbidden
        rec["outcome"] = "ok" if rec["ok"] else ("forbidden" if forbidden else "missing_terms")
    return rec


def pct(xs, q):
    seq = sorted(x for x in xs if x is not None)
    if not seq:
        return None
    return round(seq[max(0, math.ceil(q * len(seq)) - 1)], 2)


def rate(rows):
    return f"{sum(r['ok'] for r in rows)}/{len(rows)}" if rows else "0/0"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8077")
    ap.add_argument("--only", nargs="+", help="ID hội thoại (C01…) hoặc ID lượt (C01-2), giữ thứ tự trong bộ")
    ap.add_argument("--delay-seconds", type=float, default=3.0, help="Nghỉ giữa hai lượt để tránh hạn mức Groq")
    ap.add_argument("--out", type=Path, required=True, help="Thư mục tạm cho turns.jsonl và summary.json")
    ap.add_argument("--label", default="", help="Nhãn ghi vào summary (vd. 'Mốc ban đầu')")
    ap.add_argument("--rescore", action="store_true",
                    help="Không gọi backend: chấm lại turns.jsonl có sẵn trong --out bằng bộ chấm hiện tại")
    a = ap.parse_args()
    if a.rescore:
        rescore(a.out)
        return
    if urlparse(a.base).hostname not in {"localhost", "127.0.0.1", "::1"}:
        ap.error("Chỉ đánh giá qua backend loopback.")
    convs = json.loads(CASES.read_text(encoding="utf-8"))["conversations"]
    if a.only:
        wanted = set(a.only)
        convs = [c for c in convs if c["id"] in wanted or any(t["id"] in wanted for t in c["turns"])]
    if not convs:
        ap.error("Không có hội thoại phù hợp.")
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    with httpx.Client(base_url=a.base, timeout=200, trust_env=False) as client, \
            (a.out / "turns.jsonl").open("w", encoding="utf-8") as f:
        try:
            h = client.get("/api/health", timeout=10).raise_for_status().json()
        except httpx.HTTPError as exc:
            sys.exit(f"Không gọi được backend {a.base} ({exc}). Hãy chạy ./run.sh run-online trước.")
        model = (h.get("llm") or {}).get("model")
        if (h.get("operations") or {}).get("ticket_access_required"):
            sys.exit("Backend đang bật REQUIRE_TICKET_ACCESS nên /api/chat cần đăng nhập và vé. Để đo, chạy backend riêng với "
                     "REQUIRE_TICKET_ACCESS=false (biến môi trường, không cần sửa .env).")
        first = True
        for conv in convs:
            session = f"conv-{conv['id'].lower()}-{uuid4().hex[:12]}"
            for turn in conv["turns"]:
                if not first and a.delay_seconds > 0:
                    time.sleep(a.delay_seconds)
                first = False
                body = {"message": turn["q"], "language": turn["language"], "session_id": session,
                        "context": turn["context"]}
                try:
                    res = stream_turn(client, body)
                except httpx.HTTPError as exc:
                    res = {"error": f"network:{type(exc).__name__}", "payload": None, "ttft_s": None, "total_s": None}
                rec = {"conv": conv["id"], "id": turn["id"], "turn": int(turn["id"].rsplit("-", 1)[1]),
                       "kind": turn["kind"], "language": turn["language"], "q": turn["q"], "context": turn["context"],
                       "answerable": turn["answerable"], "error": res["error"],
                       "ttft_s": None if res["ttft_s"] is None else round(res["ttft_s"], 2),
                       "total_s": None if res["total_s"] is None else round(res["total_s"], 2), **score(turn, res)}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                rows.append(rec)
                flag = "OK " if rec["ok"] else "SAI"
                print(f"{flag} {rec['id']:7} {rec['kind']:16} {rec['outcome']:22} "
                      f"ttft={rec['ttft_s']}s total={rec['total_s']}s {rec['error'] or ''}")

    write_summary(a.out, rows, a.label, model, len(convs), a.delay_seconds)


def write_summary(out: Path, rows: list[dict], label: str, model, n_convs: int, delay: float) -> None:
    followups = [r for r in rows if r["turn"] > 1 and r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    answerable = [r for r in rows if r["answerable"]]
    st = [r["server_timing"] for r in rows if r["server_timing"]]
    summary = {
        "label": label, "model": model, "n_conversations": n_convs, "n_turns": len(rows),
        "delay_seconds": delay,
        "turn_ok": rate(rows),
        "first_turn_ok": rate([r for r in rows if r["turn"] == 1]),
        "followup_ok": rate(followups),
        "by_kind": {k: rate([r for r in rows if r["kind"] == k]) for k in sorted({r["kind"] for r in rows})},
        "by_language": {k: rate([r for r in rows if r["language"] == k]) for k in sorted({r["language"] for r in rows})},
        "abstain_correct": f"{sum(bool(r['insufficient']) for r in unanswerable if not r['error'])}/{len(unanswerable)}",
        "false_refusal": f"{sum(r['outcome'] == 'false_refusal' for r in answerable)}/{len(answerable)}",
        "outcomes": dict(Counter(r["outcome"] for r in rows)),
        "errors": dict(Counter(r["error"] for r in rows if r["error"])),
        "rate_limited_429": sum(r["error"] == "llm_rate_limited" or "llm_error:llm_rate_limited" in r["warnings"]
                                for r in rows),
        "ttft_s": {"p50": pct([r["ttft_s"] for r in rows], .5), "p95": pct([r["ttft_s"] for r in rows], .95),
                   "n": sum(r["ttft_s"] is not None for r in rows)},
        "total_s": {"p50": pct([r["total_s"] for r in rows], .5), "p95": pct([r["total_s"] for r in rows], .95)},
        "server_timing_ms": {k: {"p50": pct([t.get(k) for t in st], .5), "p95": pct([t.get(k) for t in st], .95)}
                             for k in ("retrieval", "rerank", "llm", "total", "rewrite", "agent", "tokens")},
        "tokens_sum": sum(t.get("tokens") or 0 for t in st),
        "agent_turns": sum(1 for t in st if t.get("agent_rounds")),
        "agent_rounds_sum": sum(t.get("agent_rounds") or 0 for t in st),
        "rewrite_runs": sum(1 for t in st if t.get("rewrite") is not None),
        "failed_turns": [r["id"] for r in rows if not r["ok"]],
        "note": "Chấm tự động theo cụm từ; cần đọc turns.jsonl để xác nhận lượt sai.",
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n| Chỉ số | Giá trị |\n|---|---|")
    for k, v in [("Lượt đúng", summary["turn_ok"]), ("Lượt đầu đúng", summary["first_turn_ok"]),
                 ("Lượt nối tiếp đúng", summary["followup_ok"]), ("Từ chối đúng (câu ngoài kho)", summary["abstain_correct"]),
                 ("Từ chối nhầm", summary["false_refusal"]), ("TTFT p50/p95 (s)", f"{summary['ttft_s']['p50']} / {summary['ttft_s']['p95']}"),
                 ("Tổng p50/p95 (s)", f"{summary['total_s']['p50']} / {summary['total_s']['p95']}"),
                 ("Số 429", summary["rate_limited_429"])]:
        print(f"| {k} | {v} |")
    print("Theo loại lượt:", json.dumps(summary["by_kind"], ensure_ascii=False))
    print("Lượt sai:", ", ".join(summary["failed_turns"]) or "không có")


def rescore(out: Path) -> None:
    turns = {t["id"]: t for c in json.loads(CASES.read_text(encoding="utf-8"))["conversations"] for t in c["turns"]}
    old = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    rows = []
    for line in (out / "turns.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        payload = {"answer": r["answer"], "insufficient_evidence": r["insufficient"], "mode": r["mode"],
                   "warnings": r["warnings"], "sources": [], "server_timing": r["server_timing"]}
        new = score(turns[r["id"]], {"error": r["error"], "payload": None if r["error"] and not r["answer"] else payload})
        new["sources"] = r["sources"]
        rows.append({**r, **new})
    (out / "turns.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    write_summary(out, rows, old.get("label", ""), old.get("model"), old.get("n_conversations", 0), old.get("delay_seconds", 0))


if __name__ == "__main__":
    main()
