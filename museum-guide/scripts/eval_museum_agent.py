"""Đo agent biết danh mục bảo tàng trên tests/evaluation/museum_agent_cases.json.

Chế độ mặc định (offline, không gọi LLM): với mỗi câu hỏi đo
  - baseline: pipeline cũ có cho câu qua cổng bằng chứng không, top-5 có đoạn của đúng mục không;
  - trigger: chế độ first có gọi agent không và vì sao;
  - hint: bộ so khớp danh mục bằng code có đưa đúng mục vào gợi ý không;
  - rescue: nếu agent mở mục gợi ý đầu tiên (hoặc đúng mục vàng), bằng chứng có qua kiểm tra để được trả lời không.
Chế độ --live: gửi câu hỏi qua API với LLM thật đã cấu hình (.env), ghi câu trả lời và trace agent.

Chạy từ museum-guide/backend:
  python ../scripts/eval_museum_agent.py --db ../data/published/museum-guide.db
  python ../scripts/eval_museum_agent.py --db ../data/published/museum-guide.db --live --out /tmp/agent_live.json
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
from pydantic import SecretStr  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.schemas import VisitContext  # noqa: E402
from app.services.agent_tools import AgentTools, EvidenceRegistry  # noqa: E402
from app.services.query_plan import guide_answer_plan, prepare_question  # noqa: E402
from app.services.answer_profiles import classify, intent, local_profile  # noqa: E402


def offline(client, cases):
    st = client.app.state
    rag, cat = st.rag, st.catalog
    agent_settings = rag.s.model_copy(update={"llm_provider": "groq", "groq_api_key": SecretStr("offline-eval"),
                                              "offline_mode": False, "rag_guide_mode": True})
    rows = []
    for case in cases:
        scope = st.visits.resolve(VisitContext(**case["at"]), case["lang"]) if case["at"] else None
        result = asyncio.run(rag.answer(case["q"], case["lang"], [], scope))
        trace = result.trace
        gold = set(case["gold"])
        gold_anchors = set().union(*(cat.scope(cat.by_key[k])[1] for k in gold)) if gold else set()
        retrieved = [h["chunk_id"] for h in trace.get("retrieved", [])][:5]
        early = trace.get("mode") == "abstain"
        # Trigger được tính như khi có LLM cloud (ghi đè tạm thời cấu hình).
        saved, rag.s = rag.s, agent_settings
        try:
            plan = prepare_question(case["q"])
            q_intent = intent(plan.canonical)
            prof = local_profile(classify(plan.canonical), plan.canonical)
            hits, qp = rag.index.search(case["q"], k=6)
            trigger = None if trace.get("reason") == "live_data_outside_archive" else rag._agent_first_trigger(
                not early, guide_answer_plan(plan, q_intent), prof, plan, plan.canonical, scope, qp, retrieved)
        finally:
            rag.s = saved
        hints = [e.key for e, _ in cat.match(case["q"], k=4)]

        def rescue(key):
            if not key:
                return False
            tools = AgentTools(rag.index, EvidenceRegistry(8), visit=scope, catalog=cat, question=case["q"])
            tools.get_exhibit(key)
            chunks = [rag.index.chunk(cid) for cid in tools.registry.chunk_ids]
            info = {"verdict": "done", "opened": [key]}
            ok = rag._agent_rescue(trace.get("retrieval_query") or case["q"], case["q"], chunks, info, None)
            return ok and bool(set(tools.registry.chunk_ids) & gold_anchors) if gold else ok

        rows.append({
            "id": case["id"], "q": case["q"], "answerable": case["answerable"],
            "baseline_reaches_llm": not early, "baseline_reason": trace.get("reason"),
            "baseline_top5_has_gold": bool(gold_anchors & set(retrieved)),
            "trigger": trigger, "hints": hints, "hint_has_gold": bool(gold & set(hints)),
            "hint_top1_is_gold": bool(hints and hints[0] in gold),
            "rescue_via_top_hint": rescue(hints[0] if hints else None) if early else None,
            "rescue_via_gold": rescue(sorted(gold)[0] if gold else None) if early else None,
        })
    return rows


def summary(rows):
    ans = [r for r in rows if r["answerable"]]
    neg = [r for r in rows if not r["answerable"]]
    gated = [r for r in ans if not r["baseline_reaches_llm"]]
    out = {
        "answerable": len(ans), "should_refuse": len(neg),
        "baseline_gate_refusals": len(gated),
        "baseline_top5_has_gold": sum(r["baseline_top5_has_gold"] for r in ans),
        "hint_top4_has_gold": sum(r["hint_has_gold"] for r in ans),
        "hint_top1_is_gold": sum(r["hint_top1_is_gold"] for r in ans),
        "agent_called": sum(bool(r["trigger"]) for r in ans),
        "gated_rescued_via_top_hint": sum(bool(r["rescue_via_top_hint"]) for r in gated),
        "gated_rescued_via_gold": sum(bool(r["rescue_via_gold"]) for r in gated),
        "negatives_agent_called": sum(bool(r["trigger"]) for r in neg),
        "negatives_reaching_llm_baseline": sum(r["baseline_reaches_llm"] for r in neg),
    }
    return out


def live(client, cases):
    rows = []
    for case in cases:
        rag, traces = client.app.state.rag, []
        original = rag.answer

        async def spy(*a, **k):
            result = await original(*a, **k)
            traces.append(result.trace)
            return result
        rag.answer = spy
        t0 = time.perf_counter()
        body = client.post("/api/chat", json={"message": case["q"], "language": case["lang"],
                                              **({"context": case["at"]} if case["at"] else {})}).json()
        rag.answer = original
        trace = traces[-1] if traces else {}
        agent = trace.get("agent") or {}
        rows.append({"id": case["id"], "q": case["q"], "answerable": case["answerable"], "gold": case["gold"],
                     "refused": body.get("insufficient_evidence"), "answer": body.get("answer"),
                     "reason": trace.get("reason"), "agent_trigger": agent.get("trigger"),
                     "agent_calls": agent.get("tool_calls"), "agent_opened": agent.get("opened"),
                     "agent_verdict": agent.get("verdict"), "rescued": agent.get("rescued"),
                     "seconds": round(time.perf_counter() - t0, 2),
                     "sources": [s.get("chunk_id") for s in body.get("sources", [])]})
        print(rows[-1]["id"], "refused" if rows[-1]["refused"] else "answered", rows[-1]["agent_opened"], rows[-1]["seconds"], "s")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "data/published/museum-guide.db")
    ap.add_argument("--cases", type=Path, default=ROOT / "tests/evaluation/museum_agent_cases.json")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))["cases"]
    over = {"database_url": f"sqlite:///{args.db.resolve()}", "chat_prewarm": False}
    if not args.live:
        over.update(rag_agent_mode="off", llm_provider="ollama")   # đo pipeline cũ, không gọi mạng
    settings = Settings(**over)
    with TestClient(create_app(settings)) as client:
        rows = live(client, cases) if args.live else offline(client, cases)
    report = {"rows": rows} if args.live else {"summary": summary(rows), "rows": rows}
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(json.dumps(report.get("summary", {}), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
