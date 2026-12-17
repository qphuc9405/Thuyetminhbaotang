#!/usr/bin/env python3
"""Xuất transcript các câu "vì sao/tại sao/why/为什么" của nhiều lượt đo để chấm tay (đúng chủ thể, đúng bên).

    python scripts/export_cause_transcripts.py --out /tmp/cause.md "v1=/tmp/g-v1" "v2=/tmp/g-v2"

Mỗi thư mục có thể chứa conv/turns.jsonl (run_conversation_eval) và/hoặc llm/traces.jsonl (run_llm_eval).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CAUSE = re.compile(r"\b(vì sao|tại sao|vì lý do gì|why|how come)\b|为什么|为何", re.I)


def load(run: Path) -> dict[str, dict]:
    out = {}
    for path, key, q, a in ((run / "conv/turns.jsonl", "id", "q", "answer"), (run / "llm/traces.jsonl", "test_id", "question", "answer"),
                            (run / "cause/traces.jsonl", "test_id", "question", "answer")):
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    out[r[key]] = {"q": r[q], "a": r.get(a) or "", "insufficient": r.get("insufficient"),
                                   "sources": r.get("sources") or []}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    runs = [(label, load(Path(path))) for label, _, path in (s.partition("=") for s in a.runs)]
    ids = list(dict.fromkeys(i for _, rows in runs for i, r in rows.items() if CAUSE.search(r["q"])))
    lines = ["# Transcript câu nguyên nhân để chấm tay", "",
             "Chấm mỗi câu trả lời: đúng chủ thể/đúng bên (Đ/S), có bối cảnh, có hành động từng bên, nguồn đúng.", ""]
    for i in ids:
        question = next(rows[i]["q"] for _, rows in runs if i in rows)
        lines += [f"## {i}: {question}", ""]
        for label, rows in runs:
            r = rows.get(i)
            if not r:
                continue
            src = ", ".join(s if isinstance(s, str) else f"{s.get('source_id')} tr.{s.get('printed_page')}" for s in r["sources"][:4])
            lines += [f"**{label}**{' (từ chối)' if r['insufficient'] else ''}: {r['a'].strip() or '—'}", "",
                      f"_Nguồn: {src or '—'}_", "", "Chấm: chủ thể __ / bối cảnh __ / hành động từng bên __ / nguồn __", ""]
    a.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(ids)} câu → {a.out}")


if __name__ == "__main__":
    main()
