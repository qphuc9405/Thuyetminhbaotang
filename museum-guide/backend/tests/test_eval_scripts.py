"""Phần chấm của hai script đo trợ lý phải hiểu kiểu trả lời của phiên bản hiện tại (mode=concierge)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import bench_assistant as bench  # noqa: E402
import eval_museum_router as router  # noqa: E402


def test_concierge_refusal_counts_as_refusal():
    body = {"mode": "concierge", "answer": "Xin lỗi, tôi không có thông tin về số lượt khách tham quan năm 2023."}
    assert bench.is_refusal(body, "abstain")
    assert not bench.is_refusal(body, "answer")
    assert not bench.is_refusal({"mode": "concierge", "answer": "Năm 2023 có 50.000 lượt khách."}, "abstain")
    assert not bench.is_refusal({"mode": "llm", "answer": "Cuộc Tổng tiến công diễn ra đầu năm 1968."}, "abstain")


def test_router_groups_for_both_versions():
    assert router.answered_as("catalog", "museum_find") == "content"
    assert router.answered_as("concierge", "concierge_overview") == "overview"
    assert router.answered_as("concierge", "concierge_smalltalk") == "other"
    assert router.answered_as("llm", "answered") == "history"
    assert router.is_ok("out_of_scope", "other") and not router.is_ok("history", "other")
    assert not router.is_ok("find", "history")
