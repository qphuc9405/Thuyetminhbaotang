#!/usr/bin/env python3
"""So sánh nhiều lượt chạy run_conversation_eval.py thành một bảng markdown.

    python scripts/compare_conversation_runs.py "Mốc ban đầu=/tmp/a" "Sau B=/tmp/b" [--changed]

--changed: liệt kê các lượt đổi kết quả giữa lượt đầu và lượt cuối.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path) -> tuple[dict, dict]:
    summary = json.loads((path / "summary.json").read_text(encoding="utf-8"))
    rows = {}
    for line in (path / "turns.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["id"]] = r
    return summary, rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="Nhãn=thư_mục")
    ap.add_argument("--changed", action="store_true")
    a = ap.parse_args()
    runs = []
    for spec in a.runs:
        label, _, path = spec.partition("=")
        runs.append((label, *load(Path(path))))
    metrics = [
        ("Lượt đúng", lambda s: s["turn_ok"]),
        ("Lượt đầu đúng", lambda s: s["first_turn_ok"]),
        ("Lượt nối tiếp đúng", lambda s: s["followup_ok"]),
        ("Đổi hiện vật cùng khu", lambda s: s["by_kind"].get("same_zone_switch", "-")),
        ("Đổi khu/chủ đề", lambda s: s["by_kind"].get("topic_change", "-")),
        ("Đại từ", lambda s: s["by_kind"].get("pronoun", "-")),
        ("Từ chối đúng (ngoài kho)", lambda s: s["abstain_correct"]),
        ("Từ chối nhầm", lambda s: s["false_refusal"]),
        ("Số 429 (lỗi tới khách)", lambda s: s["rate_limited_429"]),
        ("TTFT p50/p95 (s)", lambda s: f"{s['ttft_s']['p50']} / {s['ttft_s']['p95']}"),
        ("Tổng p50/p95 (s)", lambda s: f"{s['total_s']['p50']} / {s['total_s']['p95']}"),
        ("LLM máy chủ p50 (ms)", lambda s: s["server_timing_ms"]["llm"]["p50"]),
    ]
    print("| Chỉ số | " + " | ".join(label for label, *_ in runs) + " |")
    print("|---|" + "---|" * len(runs))
    for name, fn in metrics:
        print(f"| {name} | " + " | ".join(str(fn(s)) for _, s, _ in runs) + " |")
    if a.changed and len(runs) > 1:
        first, last = runs[0][2], runs[-1][2]
        print()
        for tid in first:
            if tid in last and first[tid]["outcome"] != last[tid]["outcome"]:
                print(f"- {tid} ({first[tid]['kind']}): {first[tid]['outcome']} → {last[tid]['outcome']}")


if __name__ == "__main__":
    main()
