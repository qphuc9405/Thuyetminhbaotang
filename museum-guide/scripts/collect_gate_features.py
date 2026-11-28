"""Thu đặc trưng cổng bằng chứng cho mọi câu có nhãn trả lời/từ chối. LLM bị thay bằng lỗi nên không gọi Ollama."""
import json, sys
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT = Path("/home/phuc/cnpm/Thuyetminhbaotang/museum-guide")
sys.path.insert(0, str(ROOT / "backend"))
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from app.config import Settings
from app.main import create_app
from app.services import rag_service
from app.core.exceptions import LLMUnavailable

def cases():
    ev = ROOT / "tests/evaluation"
    for it in json.loads((ev / "rag_test_dataset.json").read_text())["items"]:
        yield "rag", it["test_id"], it["question"], it["language"], {}, it["answerable"], None
    for it in json.loads((ev / "rag_test_dataset_supplement.json").read_text())["items"]:
        yield "sup", it["test_id"], it["question"], it["language"], {}, it["answerable"], None
    for it in json.loads((ev / "rag_test_dataset_bridge.json").read_text())["items"]:
        yield "bridge", it["test_id"], it["question"], it["language"], {k: it[k] for k in ("zone_id", "item_id") if k in it}, it["grading"]["mode"] == "answer", it.get("prior_question")
    for zone, items in json.loads((ev / "five_zones_cases.json").read_text()).items():
        for n, c in enumerate(items, 1):
            yield "five", f"{zone}-{n:02d}", c["q"], c.get("lang", "vi"), {"zone_id": zone, **(c.get("scope") or {})}, c["ask"], c.get("previous")

def main(out):
    s = Settings()
    archive = Path(make_url(s.database_url).database).resolve()
    with TemporaryDirectory() as tmp:
        vec = Path(tmp) / "chroma"; copytree(s.vector_db_path, vec)
        s = s.model_copy(update={"runtime_db_path": Path(tmp) / "st.db", "vector_db_path": vec,
                                 "database_url": f"sqlite:///{archive.as_uri()}?mode=ro&uri=true", "chat_cache_ttl_s": 0})
        app = create_app(s)
        rec = []
        orig = rag_service.evidence_ok
        def spy(hits, **kw):
            r = orig(hits, **kw)
            top = hits[:3]
            rec.append({"old_ok": r, "unknown": bool(kw.get("unknown_entities")),
                        "strong": any(h.gate.get("strong") for h in top),
                        "gcov": max((h.gate.get("group_cov", 0) for h in top), default=0),
                        "cov": max((h.coverage for h in top), default=0),
                        "phrase": max((h.gate.get("phrase", 0) for h in top), default=0),
                        "dense": max((h.components.get("dense", 0) for h in top), default=0),
                        "rerank": max((h.components.get("rerank", -99) for h in top), default=-99)})
            return r
        async def no_llm(*a, **k):
            raise LLMUnavailable("off", code="llm_unavailable")
        with TestClient(app) as client, patch.object(rag_service, "evidence_ok", spy), patch.object(app.state.llm, "chat", no_llm):
            with open(out, "w") as f:
                for ds, tid, q, lang, scope, ans, prev in cases():
                    sid = f"eval-gate-{ds}-{tid}".lower().replace("_","-")
                    if prev:
                        client.post("/api/chat", json={"message": prev, "language": lang, "session_id": sid, "context": scope or None})
                    rec.clear()
                    r = client.post("/api/chat", json={"message": q, "language": lang, "session_id": sid, "context": scope or None})
                    p = r.json()
                    row = {"ds": ds, "id": tid, "lang": lang, "answerable": ans, "q": q,
                           "status": r.status_code, "blocked": bool(p.get("insufficient_evidence")),
                           "gate_blocked": p.get("mode") == "abstain" and bool(rec) and not p.get("sources") ,
                           "features": rec[0] if rec else None, "n_calls": len(rec), "mode": p.get("mode")}
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
main(sys.argv[1])
