"""Chạy bộ câu hỏi tests/evaluation/concierge_cases.json qua trợ lý THẬT (LLM đang cấu hình) và in báo cáo Markdown.

Chấm tự động (thô, để soi nhanh, người vẫn phải đọc câu trả lời):
  - expect: "concierge" = trợ lý hiểu bảo tàng tự trả lời; "archive" = luồng tư liệu có trích nguồn trả lời;
  - must: câu trả lời chứa ÍT NHẤT MỘT cụm trong danh sách; mustnot: không chứa cụm nào;
  - nav: có nút điều hướng bắt đầu bằng một trong các mã này.

Chạy trong container api (đã có model E5, Piper và kết nối LLM của server), từ /app/backend:
  python /app/scripts/eval_concierge_live.py [--only "6."] [--limit 20] > /tmp/eval.md
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
for root in (HERE.parents[1] / "backend", Path("/app/backend")):
    if (root / "app").is_dir():
        sys.path.insert(0, str(root))
        break

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas import VisitContext  # noqa: E402
from app.services import app_state  # noqa: E402

CASES = next(p for p in (HERE.parents[1] / "tests/evaluation/concierge_cases.json",
                         Path("/app/tests/evaluation/concierge_cases.json")) if p.is_file())


def verdict(case, payload):
    answer = payload.get("answer") or ""
    low = answer.casefold()
    mode = "concierge" if payload.get("mode") == "concierge" else "archive"
    problems = []
    expect = case.get("expect")
    if expect and mode not in (expect if isinstance(expect, list) else [expect]):
        problems.append(f"mode={payload.get('mode')} (mong đợi {case['expect']})")
    if case.get("must") and not any(m.casefold() in low for m in case["must"]):
        problems.append("thiếu: " + " / ".join(case["must"]))
    bad = [m for m in case.get("mustnot", []) if m.casefold() in low]
    if bad:
        problems.append("có cụm cấm: " + ", ".join(bad))
    keys = [n.get("key", "") for n in payload.get("navigation") or []]
    if case.get("nav") and not any(k.startswith(n) for k in keys for n in case["nav"]):
        problems.append("thiếu nút: " + ", ".join(case["nav"]))
    if payload.get("insufficient_evidence") and case.get("must"):
        problems.append("từ chối")
    return problems


async def run(app, cases):
    st = app.state
    rows = []
    for i, case in enumerate(cases, 1):
        lang = case.get("lang", "vi")
        scope = st.visits.resolve(VisitContext(**case["at"]), lang) if case.get("at") else None
        with st.runtime_sessions() as db:
            ctx = app_state.snapshot(db, None)
        history = []
        for turn in case.get("turns") or []:
            prev = await st.rag.answer(turn["q"], lang, list(history), scope, app_context=ctx)
            history += [{"role": "user", "content": turn["q"]},
                        {"role": "assistant", "content": prev.payload.get("answer", "")}]
        t0 = time.perf_counter()
        try:
            res = await st.rag.answer(case["q"], lang, history, scope, app_context=ctx)
            payload, trace = res.payload, res.trace
        except Exception as exc:  # ghi lỗi, chạy tiếp
            payload, trace = {"answer": f"LỖI: {type(exc).__name__}: {exc}", "mode": "error"}, {}
        ms = round((time.perf_counter() - t0) * 1000)
        problems = verdict(case, payload)
        rows.append((case, payload, trace, ms, problems))
        print(f"[{i}/{len(cases)}] {'OK ' if not problems else 'SAI'} {ms:>6} ms  {case['q'][:70]}", file=sys.stderr)
    return rows


def report(rows):
    out = ["# Kết quả bộ test trợ lý", ""]
    by = defaultdict(lambda: [0, 0])
    for case, _p, _t, _ms, problems in rows:
        by[case["group"]][0] += 1
        by[case["group"]][1] += not problems
    total_ok = sum(v[1] for v in by.values())
    times = sorted(r[3] for r in rows)
    out += [f"**Đạt {total_ok}/{len(rows)}** · thời gian trung vị {times[len(times) // 2] / 1000:.1f} s · "
            f"chậm nhất {times[-1] / 1000:.1f} s", "", "| Nhóm | Đạt |", "|---|---|"]
    out += [f"| {g} | {ok}/{n} |" for g, (n, ok) in by.items()]
    out.append("")
    for i, (case, p, t, ms, problems) in enumerate(rows, 1):
        nav = "; ".join(n.get("label", "") for n in p.get("navigation") or [])
        src = "; ".join(s.get("source_title") or s.get("label") or "" for s in p.get("sources") or [])[:300]
        intent = (t.get("concierge") or {}).get("intent") or t.get("reason") or ""
        at = f" _(đang ở {case['at']})_" if case.get("at") else ""
        prev = " → ".join(x["q"] for x in case.get("turns") or [])
        out += [f"### {i}. {'✅' if not problems else '❌'} {case['q']}{at}",
                *( [f"_Câu trước: {prev}_"] if prev else []),
                f"- mode: `{p.get('mode')}` · intent: `{intent}` · {ms / 1000:.1f} s",
                f"- Trả lời: {(p.get('answer') or '').strip()[:900]}",
                *( [f"- Nút: {nav}"] if nav else []), *( [f"- Nguồn: {src}"] if src else []),
                *( [f"- **Vấn đề:** {'; '.join(problems)}"] if problems else []), ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="chỉ chạy nhóm có tên bắt đầu bằng chuỗi này, vd '6.'")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--cases", help="số thứ tự câu (bắt đầu từ 1), vd 20,28,30")
    args = ap.parse_args()
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if args.only:
        cases = [c for c in cases if c["group"].startswith(args.only)]
    if args.cases:
        keep = {int(x) for x in args.cases.split(",") if x.strip()}
        cases = [c for i, c in enumerate(cases, 1) if i in keep]
    if args.limit:
        cases = cases[: args.limit]
    app = create_app(Settings())
    from fastapi.testclient import TestClient
    with TestClient(app):          # chạy startup (nạp chỉ mục, danh mục, kết nối LLM)
        rows = asyncio.run(run(app, cases))
    print(report(rows))


if __name__ == "__main__":
    main()
