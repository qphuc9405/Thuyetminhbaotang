"""P2.3: 👍/👎 cho câu trả lời chat."""
from fastapi.testclient import TestClient

from .test_visitor_operations import ACTION, VISITOR, app_for, login_admin

VOTE = {"vote": "down", "language": "vi", "session_id": "tm-abc", "question": "Cầu xây năm nào?", "answer": "Năm 1952. [S1]",
        "mode": "llm", "context": {"zone_id": "bridge", "item_id": "cau-hai-mau"}}


def test_feedback_needs_action_header_and_validates(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as client:
        assert client.post("/api/chat/feedback", json=VOTE).status_code == 403
        assert client.post("/api/chat/feedback", json={**VOTE, "vote": "meh"}, headers=ACTION).status_code == 422
        assert client.post("/api/chat/feedback", json={**VOTE, "question": "x" * 801}, headers=ACTION).status_code == 422
        response = client.post("/api/chat/feedback", json=VOTE, headers=ACTION)
        assert response.status_code == 201 and response.json()["vote"] == "down"


def test_admin_lists_latest_down_votes_only(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as guest, TestClient(app) as admin:
        for i in range(3):
            guest.post("/api/chat/feedback", json={**VOTE, "question": f"Câu {i}"}, headers=ACTION)
        guest.post("/api/chat/feedback", json={**VOTE, "vote": "up", "question": "Câu tốt"}, headers=ACTION)
        assert guest.get("/api/admin/feedback").status_code == 401
        guest.post("/api/account/register", json=VISITOR, headers=ACTION)
        assert guest.get("/api/admin/feedback").status_code == 403
        login_admin(app, admin)
        items = admin.get("/api/admin/feedback").json()["items"]
        assert sorted(row["question"] for row in items) == ["Câu 0", "Câu 1", "Câu 2"]  # chỉ câu 👎, không có "Câu tốt"
        assert all(row["vote"] == "down" and row["zone_id"] == "bridge" for row in items)
        assert len(admin.get("/api/admin/feedback?limit=2").json()["items"]) == 2


def test_feedback_columns_are_nullable_for_old_runtime_files(settings, tmp_path):
    from sqlalchemy import inspect
    app = app_for(settings, tmp_path)
    with TestClient(app):
        columns = inspect(app.state.runtime_sessions.kw["bind"]).get_columns("chat_feedback")
        primary = inspect(app.state.runtime_sessions.kw["bind"]).get_pk_constraint("chat_feedback")
    assert primary["constrained_columns"] == ["id"]  # khoá chính
    assert all(column["nullable"] for column in columns if column["name"] != "id")
