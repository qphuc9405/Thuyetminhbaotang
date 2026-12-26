"""VNPAY: chữ ký, link thanh toán, IPN lũy đẳng và trang kết quả. Không gọi mạng."""
from urllib.parse import parse_qsl, urlparse
from base64 import b64decode

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import tickets
from app.api.tickets import qr_bytes, today
from app.services import vnpay
from tests.test_visitor_operations import ACTION, VISITOR, app_for, login_admin

SECRET = "SECRETKEY"
# Giá trị đối chiếu độc lập (cùng bộ mẫu với repo tham khảo).
SAMPLE = {"vnp_TxnRef": "DV-0001", "vnp_Amount": "4000000", "vnp_OrderInfo": "Thanh toan don DV-0001", "vnp_BankCode": ""}
SAMPLE_HASH = ("c058e6bb4cedfcb7ea18d23ef81afcf410764d75a0f8a4e24a7073afb516fe36"
               "299a1e680834222328a22e451f830095144f90db2b3a86fa7e44067358a30bf6")


@pytest.mark.unit
def test_signature_matches_reference_and_rejects_tampering():
    assert vnpay.query(SAMPLE) == "vnp_Amount=4000000&vnp_OrderInfo=Thanh+toan+don+DV-0001&vnp_TxnRef=DV-0001"
    assert vnpay.sign(SAMPLE, SECRET) == SAMPLE_HASH
    signed = {**SAMPLE, "vnp_SecureHashType": "HmacSHA512", "vnp_SecureHash": SAMPLE_HASH.upper()}
    assert vnpay.verify(signed, SECRET)
    assert not vnpay.verify({**signed, "vnp_Amount": "1000"}, SECRET)
    assert not vnpay.verify(signed, "KHOA_KHAC")
    assert not vnpay.verify(SAMPLE, SECRET)
    assert not vnpay.verify({**SAMPLE, "vnp_SecureHash": vnpay.sign(SAMPLE, "")}, "")
    assert not vnpay.verify({**SAMPLE, "vnp_SecureHash": "chữ ký"}, SECRET)


def vnpay_app(settings, tmp_path, **extra):
    return app_for(settings.model_copy(update={
        "vnpay_tmn_code": "TESTCODE", "vnpay_hash_secret": SecretStr(SECRET), **extra}), tmp_path)


def book(client, **items):
    response = client.post("/api/tickets", json={"visit_date": today().isoformat(), "items": items or {"adult": 2}}, headers=ACTION)
    assert response.status_code == 201
    return response.json()


def start(client, order):
    response = client.post(f"/api/tickets/{order['id']}/vnpay", headers=ACTION)
    assert response.status_code == 200, response.text
    return response.json()


def result(url, code="00", transaction="14500001", **changes):
    """Kết quả VNPAY gửi về cho link thanh toán `url`."""
    sent = dict(parse_qsl(urlparse(url).query))
    params = {key: sent[key] for key in ("vnp_TmnCode", "vnp_Amount", "vnp_TxnRef", "vnp_OrderInfo")}
    params |= {"vnp_ResponseCode": code, "vnp_TransactionStatus": code, "vnp_TransactionNo": transaction, **changes}
    return {**params, "vnp_SecureHash": vnpay.sign(params, SECRET)}


def ipn(client, params):
    response = client.get("/api/tickets/vnpay/ipn", params=params)
    assert response.status_code == 200
    return response.json()["RspCode"]


def test_payment_link_qr_and_idempotent_ipn(settings, tmp_path, monkeypatch):
    # Bộ đọc của OpenCV hay trượt mã dày (hơn 500 ký tự) dù mã hợp lệ, nên kiểm nội dung lúc tạo mã.
    encoded = []
    monkeypatch.setattr(tickets, "qr_bytes", lambda text, scale: encoded.append(text) or qr_bytes(text, scale))
    app = vnpay_app(settings, tmp_path, require_ticket_access=True)
    with TestClient(app) as user, TestClient(app) as bank, TestClient(app) as admin:
        user.post("/api/account/register", json=VISITOR, headers=ACTION)
        login_admin(app, admin)
        assert user.get("/api/tickets/offer").json()["payment"] == "vnpay"
        order = book(user)
        assert admin.post(f"/api/tickets/{order['id']}/vnpay", headers=ACTION).status_code == 404
        payment = start(user, order)
        sent = dict(parse_qsl(urlparse(payment["url"]).query))
        assert payment["url"].startswith("https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?")
        assert vnpay.verify(sent, SECRET)
        assert sent["vnp_Amount"] == str(order["total_vnd"] * 100)
        assert sent["vnp_ReturnUrl"] == "http://localhost:5173/payment-result"
        assert b64decode(payment["qr"].split(",", 1)[1]).startswith(b"\x89PNG")
        assert encoded == [payment["url"]]

        # Không còn đường tự xác nhận mô phỏng cho đơn có tiền.
        assert user.post(f"/api/tickets/{order['id']}/pay-demo", headers=ACTION).status_code == 409
        token = order["payment_path"].split("token=")[1]
        assert user.post("/api/tickets/payment/scan", json={"code": "museum-payment:" + token}, headers=ACTION).status_code == 409

        good = result(payment["url"])
        assert ipn(bank, {**good, "vnp_SecureHash": "0" * 128}) == "97"
        assert ipn(bank, result(payment["url"], vnp_Amount="100")) == "04"
        assert ipn(bank, result(payment["url"], vnp_TxnRef="f" * 32 + "1700000000")) == "01"
        assert ipn(bank, result(payment["url"], vnp_TxnRef="linh tinh")) == "01"
        assert ipn(bank, result(payment["url"], code="24")) == "00"  # Khách hủy: đơn vẫn chờ.
        assert user.get("/api/tickets").json()["items"][0]["status"] == "pending"

        assert ipn(bank, good) == "00"
        assert ipn(bank, good) == "02"
        row = user.get("/api/tickets").json()["items"][0]
        assert (row["status"], row["payment"], row["payment_ref"]) == ("paid", "vnpay", "14500001")
        assert user.get(f"/api/tickets/{order['id']}/qr").status_code == 200
        ledger = admin.get("/api/tickets/orders").json()["items"][0]
        assert (ledger["payment"], ledger["payment_ref"]) == ("vnpay", "14500001")
        assert user.post(f"/api/tickets/{order['id']}/vnpay", headers=ACTION).status_code == 409


def test_cancelled_or_twice_paid_order_is_logged_for_refund(settings, tmp_path, caplog):
    app = vnpay_app(settings, tmp_path)
    with TestClient(app) as user:
        user.post("/api/account/register", json=VISITOR, headers=ACTION)
        order = book(user)
        url = start(user, order)["url"]
        user.post(f"/api/tickets/{order['id']}/cancel", headers=ACTION).raise_for_status()
        assert ipn(user, result(url)) == "02"
        assert user.get("/api/tickets").json()["items"][0]["status"] == "cancelled"
        assert sum("Cần hoàn tiền" in r.getMessage() for r in caplog.records) == 1
        caplog.clear()
        url = start(user, book(user))["url"]
        assert ipn(user, result(url)) == "00"
        assert ipn(user, result(url)) == "02"
        assert not any("Cần hoàn tiền" in r.getMessage() for r in caplog.records)
        assert ipn(user, result(url, transaction="14500002")) == "02"
        assert any("Cần hoàn tiền" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("confirm", [False, True])
def test_return_page_needs_signature_and_confirms_only_when_configured(settings, tmp_path, confirm):
    app = vnpay_app(settings, tmp_path, vnpay_confirm_on_return=confirm)
    with TestClient(app) as user, TestClient(app) as phone:
        user.post("/api/account/register", json=VISITOR, headers=ACTION)
        order = book(user)
        good = result(start(user, order)["url"])
        assert phone.get("/api/tickets/vnpay/return", params={**good, "vnp_Amount": "1"}).status_code == 400
        body = phone.get("/api/tickets/vnpay/return", params=good).json()
        assert body == {"order": order["id"][-8:], "status": "paid" if confirm else "pending",
                        "total_vnd": order["total_vnd"], "quantity": 2, "success": True}


def test_free_order_skips_vnpay_and_missing_keys_keep_demo(settings, tmp_path):
    app = vnpay_app(settings, tmp_path)
    with TestClient(app) as user:
        user.post("/api/account/register", json=VISITOR, headers=ACTION)
        free = book(user, child=1)
        assert free["total_vnd"] == 0
        assert user.post(f"/api/tickets/{free['id']}/vnpay", headers=ACTION).status_code == 409
        assert user.post(f"/api/tickets/{free['id']}/pay-demo", headers=ACTION).json()["status"] == "paid"
    demo = app_for(settings, tmp_path)
    with TestClient(demo) as user:
        user.post("/api/account/login", json=VISITOR, headers=ACTION)
        assert user.get("/api/tickets/offer").json()["payment"] == "demo"
        order = book(user)
        assert user.post(f"/api/tickets/{order['id']}/vnpay", headers=ACTION).status_code == 409
        assert ipn(user, {**SAMPLE, "vnp_SecureHash": vnpay.sign(SAMPLE, "")}) == "97"
