"""Đo khả năng hiểu câu hỏi về bảo tàng (luật + bước hiểu bằng LLM) với model thật trong .env (vd. Ollama qwen3:4b).

Hai bộ câu:
  tests/evaluation/museum_router_dev.json      35 câu dùng khi viết prompt (kết quả lạc quan)
  tests/evaluation/museum_router_heldout.json  30 câu soạn trước lần đo đầu (đã xem kết quả lần 1)
  tests/evaluation/museum_router_heldout2.json 30 câu soạn sau lần đo 1, trước khi sửa lần 2 (kết quả trung thực)

Chấm mỗi câu theo nhóm loại: overview, route, content (inventory/find/recommend: trả lời bằng danh mục) và
history/out_of_scope (KHÔNG được trả lời bằng danh mục). Câu content còn phải có ít nhất một nút đúng (any_of).

Chạy từ museum-guide/backend, khi Ollama đang chạy (không cần bật máy chủ web):
  python ../scripts/eval_museum_router.py
  python ../scripts/eval_museum_router.py --router off      # so với khi chỉ dùng luật
  python ../scripts/eval_museum_router.py --out /tmp/router.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas import VisitContext  # noqa: E402

GROUP = {"overview": "overview", "route": "route", "inventory": "content", "find": "content", "recommend": "content",
         "locate": "content", "history": "history", "out_of_scope": "history"}


def answered_as(mode: str | None, reason: str) -> str:
    """Nhóm loại câu mà trợ lý đã chọn. mode=catalog: mẫu câu danh mục; mode=concierge: LLM tự viết (10 loại câu)."""
    if mode == "catalog":
        return GROUP.get(reason.removeprefix("museum_"), "content")
    if mode == "concierge":  # museum_state, conversation, smalltalk, out_of_scope: không phải lịch sử, cũng không phải danh mục
        return GROUP.get(reason.removeprefix("concierge_"), "other") if reason != "concierge_out_of_scope" else "other"
    return "history"


def is_ok(kind: str, got: str) -> bool:
    return got in ("history", "other") if kind == "out_of_scope" else got == GROUP[kind]


def run_set(client, path: Path):
    st = client.app.state
    rows = []
    for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
        visit = st.visits.resolve(VisitContext(**case["at"]), case["lang"]) if case["at"] else None
        t0 = time.perf_counter()
        result = asyncio.run(st.rag.answer(case["q"], case["lang"], [], visit))
        seconds = time.perf_counter() - t0
        trace, body = result.trace, result.payload
        catalog = body.get("mode") in ("catalog", "concierge")
        got = answered_as(body.get("mode"), trace.get("reason", ""))
        nav = [n["key"] for n in body.get("navigation", [])]
        nav_ok = not case["any_of"] or not catalog or any(k in nav for k in case["any_of"])
        router = trace.get("concierge") or trace.get("museum_router") or {}
        rows.append({"id": case["id"], "q": case["q"], "want": case["kind"], "got": got, "ok": is_ok(case["kind"], got) and nav_ok,
                     "nav": nav[:4], "router_kind": router.get("intent") or router.get("kind"), "router_entries": router.get("entries"),
                     "router_ms": router.get("ms"), "router_error": router.get("error"), "seconds": round(seconds, 2)})
    return rows


def report(name: str, rows: list[dict]):
    ok = sum(r["ok"] for r in rows)
    print(f"\n== {name}: {ok}/{len(rows)} đúng ({100 * ok / len(rows):.0f}%)")
    for group in ("overview", "route", "content", "history"):
        part = [r for r in rows if GROUP[r["want"]] == group]
        if part:
            print(f"   {group:9} {sum(r['ok'] for r in part)}/{len(part)}")
    wrong_history = [r for r in rows if GROUP[r["want"]] == "history" and r["got"] not in ("history", "other")]
    print(f"   câu lịch sử/ngoài phạm vi bị trả lời bằng danh mục: {len(wrong_history)}")
    times = [r["router_ms"] for r in rows if r["router_ms"]]
    if times:
        times.sort()
        print(f"   thời gian bước hiểu câu hỏi: trung vị {times[len(times) // 2] / 1000:.1f}s, chậm nhất {times[-1] / 1000:.1f}s")
    errors = [r for r in rows if r["router_error"]]
    if errors:
        print(f"   lỗi/quá giờ ở bước hiểu câu hỏi: {len(errors)} ({errors[0]['router_error']})")
    for r in rows:
        if not r["ok"]:
            print(f"   XX {r['id']} muốn {r['want']}, ra {r['got']} {r['nav']} | {r['q']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--router", choices=["on", "off"], default="on")
    ap.add_argument("--db", type=Path, default=None, help="mặc định theo DATABASE_URL trong .env")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    over = {"museum_router": args.router, "chat_prewarm": False, "rag_agent_mode": "off"}
    if args.db:
        over["database_url"] = f"sqlite:///{args.db.resolve()}"
    settings = Settings(**over)
    print(f"Model: {settings.llm_provider} {settings.ollama_model if settings.llm_provider == 'ollama' else getattr(settings, settings.llm_provider + '_model')} "
          f"| bước hiểu câu hỏi: {args.router}")
    out = {}
    with TestClient(create_app(settings)) as client:
        for name in ("museum_router_dev", "museum_router_heldout", "museum_router_heldout2"):
            rows = run_set(client, ROOT / f"tests/evaluation/{name}.json")
            report(name, rows)
            out[name] = rows
    if args.out:
        args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
