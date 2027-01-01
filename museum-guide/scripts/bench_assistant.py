"""Đo trợ lý với mô hình thật (vd. Ollama qwen3:4b) trên bộ 40 câu tests/evaluation/bench_assistant_40.json.

5 nhóm câu và cách chấm:
  trong_kho     (12) câu có đáp án trong kho tư liệu  -> phải trả lời; nguồn trích phải chứa đoạn đúng (nếu bộ câu có ghi)
  doi_cach_hoi  ( 6) cùng câu hỏi ở trên nhưng nói kiểu khác -> như trên
  ngoai_kho     ( 6) câu không có trong kho  -> phải từ chối, không được bịa
  chi_duong     ( 8) câu cần chỉ tới hiện vật -> phải có nút điều hướng trỏ đúng chỗ
  anh_trung     ( 8) câu tiếng Anh, tiếng Trung có đáp án trong kho -> như trong_kho

Ghi lại cho từng câu: chế độ trả lời, có bị từ chối không, số câu bị bỏ vì thiếu căn cứ (nếu không có bước bỏ câu
thì những câu này đã bị từ chối cả bài), số lần gọi mô hình, nút điều hướng, thời gian, toàn văn câu trả lời.

Chạy từ museum-guide/backend khi Ollama đang chạy (KHÔNG cần bật máy chủ web, KHÔNG cần PostgreSQL):
  ../../.venv/bin/python ../scripts/bench_assistant.py --out ~/bench_assistant.json
  ../../.venv/bin/python ../scripts/bench_assistant.py --only trong_kho --limit 3     # chạy thử nhanh 3 câu
Mất khoảng 30-40 phút với qwen3:4b trên GPU 4 GB. Kết quả được ghi dần sau mỗi câu, dừng giữa chừng vẫn giữ phần đã đo.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas import VisitContext  # noqa: E402
from compare_models import refused as says_unknown  # noqa: E402

DATASET = ROOT / "tests/evaluation/bench_assistant_40.json"
GROUPS = {"trong_kho": "Có trong kho", "doi_cach_hoi": "Đổi cách hỏi", "ngoai_kho": "Ngoài kho",
          "chi_duong": "Chỉ đường", "anh_trung": "Tiếng Anh/Trung"}


def _count_llm_calls(llm, counter: list[int]):
    for name in ("chat", "chat_with_tools", "quick_text"):
        original = getattr(llm, name)

        async def wrapped(*a, _orig=original, **kw):
            counter[0] += 1
            return await _orig(*a, **kw)
        setattr(llm, name, wrapped)


def is_refusal(body: dict, expect: str) -> bool:
    """Bước hiểu bảo tàng cũng từ chối bằng lời ("tôi không có thông tin về thời tiết...") mà không gắn cờ thiếu căn cứ."""
    if body.get("insufficient_evidence") or body.get("mode") == "abstain":
        return True
    return expect == "abstain" and body.get("mode") == "concierge" and says_unknown(body.get("answer", ""), False)


def run_case(st, case: dict, calls: list[int]) -> dict:
    visit = st.visits.resolve(VisitContext(**case["at"]), case["lang"]) if case["at"] else None
    calls[0] = 0
    t0 = time.perf_counter()
    try:
        result = asyncio.run(st.rag.answer(case["q"], case["lang"], [], visit))
        body, trace, error = result.payload, result.trace, None
    except Exception as exc:  # một câu lỗi không làm hỏng cả lần đo
        body, trace, error = {}, {}, f"{type(exc).__name__}: {exc}"
    seconds = time.perf_counter() - t0
    refused = error is not None or is_refusal(body, case["expect"])
    cited = [s.get("chunk_id") for s in body.get("sources", [])]
    nav = [n.get("key") for n in body.get("navigation", [])]
    row = {"id": case["id"], "group": case["group"], "lang": case["lang"], "q": case["q"], "expect": case["expect"],
           "mode": body.get("mode"), "refused": refused, "warnings": body.get("warnings"), "error": error,
           "pruned": trace.get("pruned_statements", 0), "llm_calls": calls[0], "agent": bool(trace.get("agent")),
           "router": (trace.get("concierge") or trace.get("museum_router") or {}).get("intent"), "nav": nav, "n_sources": len(cited),
           "seconds": round(seconds, 2), "answer": body.get("answer", "")}
    if case["expect"] == "abstain":
        row["ok"] = refused
    else:
        row["ok"] = not refused
        if case["chunks"] and not refused:
            row["cite_ok"] = any(c in case["chunks"] for c in cited)
        if case["nav"]:
            row["nav_ok"] = any(k in nav for k in case["nav"])
            row["ok"] = row["nav_ok"]  # câu chỉ đường: đúng khi có nút trỏ đúng chỗ, kể cả khi phần lời bị từ chối
    return row


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "0/0"


def summarize(rows: list[dict]) -> dict:
    out = {"total": len(rows), "groups": {}}
    for g, label in GROUPS.items():
        part = [r for r in rows if r["group"] == g]
        if not part:
            continue
        secs = sorted(r["seconds"] for r in part)
        info = {"label": label, "n": len(part), "ok": sum(r["ok"] for r in part),
                "refused": sum(r["refused"] for r in part), "rescued": sum(1 for r in part if r["pruned"] and not r["refused"]),
                "p50_s": secs[len(secs) // 2], "p95_s": secs[min(len(secs) - 1, round(0.95 * (len(secs) - 1)))]}
        cites = [r["cite_ok"] for r in part if "cite_ok" in r]
        if cites:
            info["cite_ok"], info["cite_n"] = sum(cites), len(cites)
        out["groups"][g] = info
    answerable = [r for r in rows if r["expect"] == "answer" and r["group"] != "chi_duong"]
    out["answer_rate"] = sum(not r["refused"] for r in answerable), len(answerable)
    out["wrong_refusals"] = [r["id"] for r in answerable if r["refused"]]
    out["rescued_by_pruning"] = [r["id"] for r in rows if r["pruned"] and not r["refused"]]
    out["false_answers_out_of_kb"] = [r["id"] for r in rows if r["expect"] == "abstain" and not r["refused"]]
    out["errors"] = [r["id"] for r in rows if r["error"]]
    secs = [r["seconds"] for r in rows]
    out["median_s"] = round(statistics.median(secs), 2) if secs else None
    return out


def print_summary(s: dict):
    print(f"\n==== KẾT QUẢ ({s['total']} câu) ====")
    print(f"{'Nhóm':16} {'Đạt':>12} {'Từ chối':>8} {'Được cứu':>9} {'Trích đúng':>11} {'p50':>6} {'p95':>6}")
    for g in s["groups"].values():
        cite = f"{g['cite_ok']}/{g['cite_n']}" if "cite_n" in g else "-"
        print(f"{g['label']:16} {pct(g['ok'], g['n']):>12} {g['refused']:>8} {g['rescued']:>9} {cite:>11} "
              f"{g['p50_s']:>5.1f}s {g['p95_s']:>5.1f}s")
    a, b = s["answer_rate"]
    print(f"\nTrả lời được câu có đáp án: {pct(a, b)}; từ chối oan: {s['wrong_refusals'] or 'không có'}")
    print(f"Được cứu nhờ bỏ câu thiếu căn cứ: {s['rescued_by_pruning'] or 'không có'}")
    print(f"Câu ngoài kho mà vẫn trả lời (cần đọc lại): {s['false_answers_out_of_kb'] or 'không có'}")
    if s["errors"]:
        print(f"Lỗi khi chạy: {s['errors']}")
    print(f"Thời gian trung vị mỗi câu: {s['median_s']} s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=Path("bench_assistant.json"))
    ap.add_argument("--only", choices=list(GROUPS))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--agent", choices=["off", "auto", "always", "first"], default="first", help="5 công cụ tra cứu (mặc định bật)")
    args = ap.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)
    cases = json.loads(DATASET.read_text(encoding="utf-8"))["cases"]
    if args.only:
        cases = [c for c in cases if c["group"] == args.only]
    cases = cases[: args.limit] if args.limit else cases
    tmp = tempfile.mkdtemp(prefix="bench_")
    # Không đụng tới dữ liệu vận hành (PostgreSQL) và không làm nóng sẵn câu hỏi gợi ý.
    settings = Settings(operations_database_url="", runtime_db_path=f"{tmp}/runtime.db", chat_prewarm=False,
                        rag_agent_mode=args.agent)
    model = settings.ollama_model if settings.llm_provider == "ollama" else getattr(settings, f"{settings.llm_provider}_model")
    print(f"Mô hình: {settings.llm_provider} {model} | hiểu câu hỏi bằng mô hình: {settings.museum_router} "
          f"| agent: {settings.rag_agent_mode} | {len(cases)} câu")
    rows: list[dict] = []
    calls = [0]
    with TestClient(create_app(settings)) as client:
        st = client.app.state
        _count_llm_calls(st.rag.llm, calls)
        config = {"provider": settings.llm_provider, "agent": args.agent, "retrieval": st.index.backend}
        for i, case in enumerate(cases, 1):
            row = run_case(st, case, calls)
            rows.append(row)
            tag = "ĐẠT " if row["ok"] else "KHÔNG"
            extra = f" | bỏ {row['pruned']} câu" if row["pruned"] else ""
            print(f"[{i:2}/{len(cases)}] {tag} {row['id']:9} {row['seconds']:5.1f}s mode={row['mode']}{extra} | {case['q'][:60]}")
            args.out.write_text(json.dumps({"model": model, "config": config, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    summary = summarize(rows)
    args.out.write_text(json.dumps({"model": model, "config": config, "date": time.strftime("%Y-%m-%d %H:%M"), "summary": summary,
                                    "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print_summary(summary)
    print(f"\nĐã ghi {args.out.resolve()}")


if __name__ == "__main__":
    main()
