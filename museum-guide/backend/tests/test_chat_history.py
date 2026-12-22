"""Lịch sử trò chuyện theo tài khoản: lưu, xem lại, hỏi tiếp, xoá; khách khác không đọc được;
tin nhắn cũ không gắn với tài khoản nào bị xoá một lần khi nâng cấp; vé trả kèm lịch sử lượt tham quan."""
import httpx
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.database.models import ChatMessage
from app.database.visitor_models import AppSetting, ChatConversation, ChatTurn
from app.main import create_app
from app.services import visit_wallet
from app.services.llm_service import LLMService
from app.services.tts_service import TTSService
from tests.conftest import llm_json
from tests.test_visitor_operations import ACTION, VISITOR

Q1 = "Ngày 8-10-1954 phía Bắc dựng cột cờ đầu tiên cao bao nhiêu mét?"
Q2 = "Cột cờ đó làm bằng gỗ gì?"
OTHER = {"email": "other@example.test", "password": "other-demo-12345", "display_name": "Khách Khác"}


def register(client, who=VISITOR):
    # db_copy dùng chung cả phiên test (chế độ SQLite): mỗi lần đăng ký một email mới.
    from uuid import uuid4
    who = {**who, "email": f"{uuid4().hex[:10]}-{who['email']}"}
    client.post("/api/account/register", json=who, headers=ACTION).raise_for_status()


def ask(client, message, **extra):
    r = client.post("/api/chat", json={"message": message, "language": "vi", "session_id": "tab-1", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def count(app, model, *where):
    with app.state.runtime_sessions() as db:
        return db.scalar(select(func.count()).select_from(model).where(*where))


def test_chat_is_saved_per_account_listed_and_reopened_with_sources(client):
    register(client)
    client.fake.llm_script.append(llm_json("Cột cờ cao 12 m [S1]."))
    first = ask(client, Q1)
    conv = first["conversation_id"]
    assert len(conv) == 24

    items = client.get("/api/account/chats").json()["items"]
    assert [(c["id"], c["title"], c["turns"]) for c in items] == [(conv, Q1, 1)]

    detail = client.get(f"/api/account/chats/{conv}").json()
    turn = detail["turns"][0]
    assert turn["question"] == Q1 and turn["answer"] == first["answer"]
    assert [s["label"] for s in turn["sources"]] == [s["label"] for s in first["sources"]]
    assert "content" not in (turn["sources"][0] if turn["sources"] else {})  # không lưu lại toàn văn đoạn tư liệu


def test_resuming_a_conversation_sends_its_history_to_the_llm(client):
    register(client)
    client.fake.llm_script.append(llm_json("Cột cờ cao 12 m [S1]."))
    conv = ask(client, Q1)["conversation_id"]
    client.fake.llm_calls.clear()
    client.fake.llm_script.extend([llm_json("Cột cờ làm bằng cây phi lao [S1].")] * 3)
    # Tab mới (mã phiên khác) nhưng mở lại cuộc cũ: vẫn cùng cuộc trò chuyện, LLM thấy câu hỏi trước.
    again = client.post("/api/chat", json={"message": Q2, "language": "vi", "session_id": "tab-2", "conversation_id": conv}).json()
    assert again["conversation_id"] == conv
    assert any(Q1 in str(call["body"]) for call in client.fake.llm_calls)
    assert client.get("/api/account/chats").json()["items"][0]["turns"] == 2


def test_other_accounts_cannot_read_resume_or_delete(client):
    register(client)
    client.fake.llm_script.append(llm_json("Cột cờ cao 12 m [S1]."))
    conv = ask(client, Q1)["conversation_id"]
    client.post("/api/account/logout", headers=ACTION)

    register(client, OTHER)
    assert client.get("/api/account/chats").json()["items"] == []
    assert client.get(f"/api/account/chats/{conv}").status_code == 404
    assert client.post(f"/api/account/chats/{conv}/delete", headers=ACTION).status_code == 404
    client.fake.llm_calls.clear()
    client.fake.llm_script.extend([llm_json("Cột cờ làm bằng cây phi lao [S1].")] * 3)
    # Gửi mã cuộc của người khác: không dùng được, thành cuộc mới của chính mình, không lộ câu hỏi cũ.
    mine = client.post("/api/chat", json={"message": Q2, "language": "vi", "session_id": "tab-1", "conversation_id": conv}).json()
    assert mine["conversation_id"] != conv
    assert not any(Q1 in str(call["body"]) for call in client.fake.llm_calls)
    client.post("/api/account/logout", headers=ACTION)
    assert client.get("/api/account/chats").status_code == 401


def test_delete_one_and_all_also_remove_llm_context(client):
    register(client)
    client.fake.llm_script.extend([llm_json("Cột cờ cao 12 m [S1].")] * 2)
    a = ask(client, Q1)["conversation_id"]
    b = ask(client, Q1, session_id="tab-9")["conversation_id"]
    assert a != b
    assert client.post(f"/api/account/chats/{a}/delete").status_code == 403  # thiếu tiêu đề xác nhận
    assert client.post(f"/api/account/chats/{a}/delete", headers=ACTION).json() == {"deleted": 1}
    app = client.app
    with app.state.runtime_sessions() as db:
        session_a = db.scalar(select(ChatConversation.session_id).where(ChatConversation.id == b))
    assert count(app, ChatConversation, ChatConversation.id == a) == 0
    assert count(app, ChatTurn, ChatTurn.conversation_id == a) == 0
    assert count(app, ChatMessage, ChatMessage.session_id == session_a) == 2
    assert client.post("/api/account/chats/delete-all", headers=ACTION).json() == {"deleted": 1}
    assert count(app, ChatMessage, ChatMessage.session_id == session_a) == 0
    assert client.get("/api/account/chats").json()["items"] == []


def test_anonymous_messages_are_purged_once_on_upgrade(settings, fake, tmp_path):
    cfg = settings.model_copy(update={"runtime_db_path": tmp_path / "run.db"})

    def make():
        llm = LLMService(cfg, transport=httpx.MockTransport(fake.llm_handler))
        tts = TTSService(cfg, transport=httpx.MockTransport(fake.tts_handler))
        return create_app(cfg, llm=llm, tts=tts)

    app = make()
    with TestClient(app):
        with app.state.runtime_sessions() as db:
            db.add_all([ChatMessage(session_id="old", role="user", content="câu cũ"),
                        ChatMessage(session_id="old", role="assistant", content="đáp cũ")])
            db.delete(db.get(AppSetting, "chat_history_v1"))  # giả lập dữ liệu có từ trước khi nâng cấp
            db.commit()
    app = make()
    with TestClient(app):
        assert count(app, ChatMessage, ChatMessage.session_id == "old") == 0
        with app.state.runtime_sessions() as db:
            assert db.get(AppSetting, "chat_history_v1").value == 1
            db.add(ChatMessage(session_id="later", role="user", content="sau nâng cấp"))
            db.commit()
    app = make()
    with TestClient(app):  # lần khởi động sau không xoá nữa
        assert count(app, ChatMessage, ChatMessage.session_id == "later") == 1


def test_ticket_list_includes_visit_history(settings, tmp_path):
    from tests.test_visitor_operations import app_for
    app = app_for(settings.model_copy(update={"require_ticket_access": True}), tmp_path)
    with TestClient(app) as user:
        register(user)
        order = user.post("/api/tickets", json={"visit_date": visit_wallet.date_today(), "quantity": 2}, headers=ACTION).json()
        user.post(f"/api/tickets/{order['id']}/pay-demo", headers=ACTION).raise_for_status()
        assert user.get("/api/tickets").json()["items"][0]["visits"] == []
        user.post("/api/account/visit/start", headers=ACTION).raise_for_status()
        row = user.get("/api/tickets").json()["items"][0]
        assert len(row["visits"]) == 1 and row["web_consumed"] == 1
        v = row["visits"][0]
        assert v["expires_at"] - v["started_at"] == v["duration_seconds"] and v["ended_at"] is None
