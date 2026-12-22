"""Kiểm chứng hệ thống và yêu cầu phi chức năng trên PostgreSQL thật, qua HTTP thật.

Script tự bật máy chủ (uvicorn) ở một cổng trống, nối PostgreSQL theo OPERATIONS_DATABASE_URL (hoặc --pg),
tạo một schema riêng "kiem_chung_<giờ>" để không đụng dữ liệu đang dùng, chạy các nhóm khẳng định, rồi xoá schema.
Không cần mô hình AI.

Các nhóm:
  1. Khởi động        /api/health báo PostgreSQL; đủ 18 bảng; giá vé mặc định đã nạp
  2. Phân quyền       thiếu đăng nhập -> 401; khách gọi API quản trị, soát vé -> 403; chưa có lượt -> 403
  3. Đơn vé           kiểm dữ liệu vào (422), tính tiền theo loại vé, thanh toán lặp lại chỉ ghi nhận 1 lần, không hủy đơn đã trả
  4. Tranh chấp lượt  20 yêu cầu "vào tham quan" cùng lúc khi chỉ có 1 lượt -> đúng 1 lượt bị trừ
  5. Soát vé          20 máy soát cùng quét 1 vé -> đúng 1 lần thành công; quét lại -> 409; báo cáo trong ngày khớp
  6. Hiệu năng        p50/p95 của các API chính; 20 luồng đồng thời x 2 yêu cầu
  7. Chống dò mật khẩu đăng nhập sai liên tục -> 429

Chạy từ museum-guide/backend khi PostgreSQL đang chạy (docker compose -f compose.postgres.yml up -d):
  ../../.venv/bin/python ../scripts/kiem_chung_he_thong.py --out ~/kiem_chung.json
"""
from __future__ import annotations

import argparse
import json
import logging
import socket
import statistics
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
import uvicorn  # noqa: E402
from pydantic import SecretStr  # noqa: E402
from sqlalchemy import create_engine, func, inspect, select, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.api.accounts import Credentials, add_account  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

ACTION = {"X-Museum-Action": "1"}
EXPECTED_TABLES = {"account_sessions", "accounts", "admin_audit_logs", "admin_setup_tokens", "app_settings", "chat_conversations", "chat_feedback", "chat_turns",
                   "chat_messages", "editorial_entries", "journey_zones", "journeys", "narrations", "ticket_events",
                   "ticket_items", "ticket_prices", "tickets", "visits"}


class Report:
    def __init__(self):
        self.groups: dict[str, list[dict]] = {}
        self.current = ""

    def group(self, name):
        self.current = name
        self.groups[name] = []
        print(f"\n== {name}")

    def check(self, what, ok, detail=""):
        self.groups[self.current].append({"check": what, "ok": bool(ok), "detail": str(detail)})
        print(f"  {'ĐẠT ' if ok else 'LỖI '} {what}" + (f"  ({detail})" if detail else ""))

    def summary(self):
        rows = {g: (sum(c["ok"] for c in cs), len(cs)) for g, cs in self.groups.items()}
        total = sum(a for a, _ in rows.values()), sum(b for _, b in rows.values())
        return rows, total


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pctl(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, round(q * (len(values) - 1)))]


def decode_qr(png: bytes) -> str:
    import cv2
    import numpy as np
    image = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    detector = cv2.QRCodeDetector()
    for candidate in (image, cv2.copyMakeBorder(image, 32, 32, 32, 32, cv2.BORDER_CONSTANT, value=255),
                      cv2.resize(image, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_LINEAR)):
        text_, _, _ = detector.detectAndDecode(candidate)
        if text_:
            return text_
    raise RuntimeError("không đọc được mã QR")


def new_visitor(base, tag):
    c = httpx.Client(base_url=base, timeout=30)
    body = {"email": f"{tag}-{uuid4().hex[:6]}@kiem-chung.test", "password": "kiem-chung-123", "display_name": f"Khách {tag}"}
    r = c.post("/api/account/register", json=body, headers=ACTION)
    r.raise_for_status()
    return c


def paid_order(c, items):
    from datetime import date
    order = c.post("/api/tickets", json={"visit_date": date.today().isoformat(), "items": items}, headers=ACTION).json()
    c.post(f"/api/tickets/{order['id']}/pay-demo", headers=ACTION).raise_for_status()
    return order


def run(base: str, app, schema_engine, rep: Report, perf: dict):
    from datetime import date, timedelta
    today = date.today().isoformat()

    rep.group("1. Khởi động")
    h = httpx.get(base + "/api/health", timeout=30)
    rep.check("GET /api/health trả 200", h.status_code == 200, h.status_code)
    rep.check("Dữ liệu vận hành đang ở PostgreSQL", h.json().get("operations", {}).get("database") == "postgresql",
              h.json().get("operations"))
    tables = set(inspect(schema_engine).get_table_names())
    rep.check(f"Tự tạo đủ {len(EXPECTED_TABLES)} bảng", EXPECTED_TABLES <= tables, f"{len(tables & EXPECTED_TABLES)}/{len(EXPECTED_TABLES)}")
    with schema_engine.connect() as cx:
        prices = dict(cx.execute(text("select kind, price_vnd from ticket_prices")).all())
    rep.check("Nạp sẵn giá vé người lớn 30.000 đ, học sinh 15.000 đ, trẻ em 0 đ",
              prices.get("adult") == 30000 and prices.get("student") == 15000 and prices.get("child") == 0, prices)

    rep.group("2. Phân quyền")
    anon = httpx.Client(base_url=base, timeout=30)
    for path in ("/api/account/me", "/api/topics"):
        r = anon.get(path)
        rep.check(f"Chưa đăng nhập gọi {path} -> 401", r.status_code == 401, r.status_code)
    r = anon.post("/api/chat", json={"message": "Cầu Hiền Lương dài bao nhiêu?", "language": "vi"})
    rep.check("Chưa đăng nhập hỏi trợ lý -> 401", r.status_code == 401, r.status_code)
    r = anon.post("/api/account/register", json={"email": "x@kiem-chung.test", "password": "kiem-chung-123", "display_name": "X"})
    rep.check("Thiếu tiêu đề xác nhận của ứng dụng khi ghi -> 403", r.status_code == 403, r.status_code)
    guest = new_visitor(base, "phanquyen")
    r = guest.get("/api/topics")
    rep.check("Đã đăng nhập nhưng chưa có vé, xem nội dung -> 403", r.status_code == 403, r.status_code)
    for method, path in (("get", "/api/admin/users"), ("get", "/api/admin/visits"), ("get", "/api/admin/audit"),
                         ("get", "/api/tickets/day")):
        r = getattr(guest, method)(path)
        rep.check(f"Khách gọi {path} -> 403", r.status_code == 403, r.status_code)
    r = guest.post("/api/tickets/check", json={"code": "museum-ticket:" + "a" * 32}, headers=ACTION)
    rep.check("Khách tự soát vé -> 403", r.status_code == 403, r.status_code)

    rep.group("3. Đơn vé và thanh toán")
    bad = [{"items": {"adult": 0}}, {"items": {"adult": 8, "child": 3}}, {"items": {"vip": 1}},
           {"items": {"adult": 1}, "visit_date": (date.today() - timedelta(days=1)).isoformat()},
           {"items": {"adult": 1}, "visit_date": (date.today() + timedelta(days=91)).isoformat()}]
    codes = [guest.post("/api/tickets", json={"visit_date": today, **b}, headers=ACTION).status_code for b in bad]
    rep.check("5 đơn sai (0 vé, 11 vé, loại lạ, ngày đã qua, quá 90 ngày) đều bị từ chối 422", codes == [422] * 5, codes)
    order = guest.post("/api/tickets", json={"visit_date": today, "items": {"adult": 2, "student": 1}}, headers=ACTION).json()
    rep.check("2 người lớn + 1 học sinh = 75.000 đ, trạng thái chờ thanh toán",
              order.get("total_vnd") == 75000 and order.get("status") == "pending", (order.get("total_vnd"), order.get("status")))
    p1 = guest.post(f"/api/tickets/{order['id']}/pay-demo", headers=ACTION)
    with ThreadPoolExecutor(10) as ex:
        again = list(ex.map(lambda _: guest.post(f"/api/tickets/{order['id']}/pay-demo", headers=ACTION).status_code, range(10)))
    with schema_engine.connect() as cx:
        paid_events = cx.execute(text("select count(*) from ticket_events where ticket_id=:t and type='paid'"), {"t": order["id"]}).scalar()
    rep.check("Thanh toán thành công", p1.status_code == 200 and p1.json()["status"] == "paid", p1.status_code)
    rep.check("Bấm thanh toán thêm 10 lần cùng lúc: chỉ 1 lần ghi nhận", all(c == 200 for c in again) and paid_events == 1,
              f"sự kiện paid = {paid_events}")
    r = guest.post(f"/api/tickets/{order['id']}/cancel", headers=ACTION)
    rep.check("Không hủy được đơn đã thanh toán -> 409", r.status_code == 409, r.status_code)
    r = guest.get("/api/topics")
    rep.check("Có vé hôm nay nhưng chưa bấm vào tham quan: nội dung vẫn bị chặn", r.status_code == 403, r.status_code)

    rep.group("4. Tranh chấp lượt tham quan")
    racer = new_visitor(base, "tranhchap")
    paid_order(racer, {"adult": 1})
    barrier = threading.Barrier(20)

    def start(_):
        barrier.wait()
        return racer.post("/api/account/visit/start", headers=ACTION)
    with ThreadPoolExecutor(20) as ex:
        res = list(ex.map(start, range(20)))
    ok = [r for r in res if r.status_code == 200]
    actives = {json.dumps(r.json().get("active"), sort_keys=True) for r in ok}
    with schema_engine.connect() as cx:
        acc = cx.execute(text("select id from accounts where email like 'tranhchap-%'")).scalar()
        n_visits = cx.execute(text("select count(*) from visits where account_id=:a"), {"a": acc}).scalar()
        used = cx.execute(text("select coalesce(sum(consumed_units),0) from tickets where account_id=:a"), {"a": acc}).scalar()
    rep.check("20 yêu cầu cùng lúc đều được phục vụ (200)", len(ok) == 20, f"{len(ok)}/20")
    rep.check("Cả 20 nhận cùng một lượt đang chạy", len(actives) == 1, f"{len(actives)} lượt khác nhau")
    rep.check("PostgreSQL chỉ có 1 lượt, chỉ trừ 1 đơn vị vé", n_visits == 1 and used == 1, f"visits={n_visits}, consumed={used}")
    r = racer.get("/api/topics")
    rep.check("Sau khi vào: xem nội dung được (200)", r.status_code == 200, r.status_code)

    rep.group("5. Soát vé tại cửa")
    admin_cred = Credentials(email=f"admin-{uuid4().hex[:6]}@kiem-chung.test", password="kiem-chung-admin-321")
    with app.state.runtime_sessions() as db:
        add_account(db, admin_cred, role="admin")
    workers = []
    for _ in range(20):
        w = httpx.Client(base_url=base, timeout=30)
        workers.append(w)
    rlogin = workers[0].post("/api/account/login", json=admin_cred.model_dump(), headers=ACTION)
    rep.check("Quản trị viên đăng nhập", rlogin.status_code == 200 and rlogin.json().get("role") == "admin", rlogin.status_code)
    for w in workers[1:]:
        w.cookies.update(workers[0].cookies)
    holder = new_visitor(base, "soatve")
    o = paid_order(holder, {"adult": 2, "child": 1})
    code = decode_qr(holder.get(f"/api/tickets/{o['id']}/qr").content)
    pre = workers[0].post("/api/tickets/check", json={"code": code}, headers=ACTION).json()
    rep.check("Quét kiểm tra trước: vé hợp lệ, không lộ thông tin tài khoản", pre.get("status") == "paid" and "account_id" not in pre,
              pre.get("status"))
    bar2 = threading.Barrier(20)

    def consume(w):
        bar2.wait()
        return w.post("/api/tickets/check", json={"code": code, "consume": True}, headers=ACTION).status_code
    with ThreadPoolExecutor(20) as ex:
        codes = list(ex.map(consume, workers))
    rep.check("20 máy soát cùng quét 1 vé: đúng 1 lần thành công, 19 lần báo đã dùng (409)",
              codes.count(200) == 1 and codes.count(409) == 19, f"200 x{codes.count(200)}, 409 x{codes.count(409)}")
    r = workers[0].post("/api/tickets/check", json={"code": code[:-1] + ("A" if code[-1] != "A" else "B")}, headers=ACTION)
    rep.check("Mã bị sửa 1 ký tự -> 404", r.status_code == 404, r.status_code)
    day = workers[0].get("/api/tickets/day").json()
    rep.check("Báo cáo trong ngày: vé đã soát được tính vào số khách vào cổng", day.get("admitted", 0) >= 3, day.get("admitted"))
    for w in workers:
        w.close()

    rep.group("6. Hiệu năng")
    targets = {"GET /api/health": (httpx.Client(base_url=base, timeout=30), "/api/health"),
               "GET /api/account/me": (racer, "/api/account/me"),
               "GET /api/tickets (lịch sử vé)": (racer, "/api/tickets"),
               "GET /api/topics (nội dung, qua kiểm tra lượt)": (racer, "/api/topics"),
               "GET /api/zones/bridge": (racer, "/api/zones/bridge")}
    for name, (cl, path) in targets.items():
        cl.get(path)
        times = []
        for _ in range(30):
            t0 = time.perf_counter(); r = cl.get(path); times.append((time.perf_counter() - t0) * 1000)
        perf[name] = {"p50_ms": round(pctl(times, .5), 1), "p95_ms": round(pctl(times, .95), 1), "n": 30, "status": r.status_code}
        rep.check(f"{name}: p95 < 300 ms", r.status_code == 200 and perf[name]["p95_ms"] < 300,
                  f"p50 {perf[name]['p50_ms']} ms, p95 {perf[name]['p95_ms']} ms")
    bar3 = threading.Barrier(20)
    clients = [httpx.Client(base_url=base, timeout=30, cookies=racer.cookies) for _ in range(20)]

    def burst(c):
        bar3.wait(); out = []
        for path in ("/api/topics", "/api/zones/flag"):
            t0 = time.perf_counter(); r = c.get(path); out.append(((time.perf_counter() - t0) * 1000, r.status_code))
        return out
    with ThreadPoolExecutor(20) as ex:
        flat = [x for part in ex.map(burst, clients) for x in part]
    lat = [t for t, _ in flat]; errs = sum(1 for _, s in flat if s != 200)
    perf["20 luồng đồng thời x 2 yêu cầu nội dung"] = {"p50_ms": round(pctl(lat, .5), 1), "p95_ms": round(pctl(lat, .95), 1),
                                                     "n": len(flat), "errors": errs}
    rep.check("20 luồng đồng thời, 40 yêu cầu: 0 lỗi, p95 ≤ 3 giây (NFR-08)", errs == 0 and pctl(lat, .95) <= 3000,
              f"p50 {pctl(lat, .5):.1f} ms, p95 {pctl(lat, .95):.1f} ms, lỗi {errs}")
    for c in clients:
        c.close()

    rep.group("7. Chống dò mật khẩu")
    att = httpx.Client(base_url=base, timeout=30)
    statuses = [att.post("/api/account/login", json={"email": "khong-ton-tai@kiem-chung.test", "password": "sai-mat-khau-1"},
                         headers=ACTION).status_code for _ in range(25)]
    first_429 = statuses.index(429) + 1 if 429 in statuses else None
    rep.check("Đăng nhập sai liên tục từ một máy bị chặn tạm thời (429)", first_429 is not None, f"bị chặn từ lần thử thứ {first_429}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pg", help="URL PostgreSQL; mặc định lấy OPERATIONS_DATABASE_URL trong .env")
    ap.add_argument("--out", type=Path, default=Path("kiem_chung.json"))
    args = ap.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)
    env = Settings()
    base_url = args.pg or (env.operations_database_url.get_secret_value() if env.operations_database_url else "")
    if not base_url.startswith("postgresql"):
        sys.exit("Cần URL PostgreSQL (--pg hoặc OPERATIONS_DATABASE_URL trong .env).")
    schema = "kiem_chung_" + time.strftime("%Y%m%d_%H%M%S")
    admin_engine = create_engine(base_url)
    with admin_engine.begin() as cx:
        cx.execute(text(f'CREATE SCHEMA "{schema}"'))
    url = make_url(base_url).update_query_dict({"options": f"-csearch_path={schema}"}).render_as_string(hide_password=False)
    schema_engine = create_engine(url)
    tmp = tempfile.mkdtemp(prefix="kc_")
    settings = env.model_copy(update={"operations_database_url": SecretStr(url), "require_ticket_access": True,
                                      "chat_prewarm": False, "runtime_db_path": Path(tmp) / "unused.db"})
    app = create_app(settings)
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    th = threading.Thread(target=server.run, daemon=True); th.start()
    base = f"http://127.0.0.1:{port}"
    for _ in range(300):
        try:
            if httpx.get(base + "/api/health", timeout=2).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    rep, perf = Report(), {}
    started = time.time()
    try:
        run(base, app, schema_engine, rep, perf)
    finally:
        server.should_exit = True; th.join(timeout=10)
        schema_engine.dispose()
        with admin_engine.begin() as cx:
            cx.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin_engine.dispose()
    rows, (ok, n) = rep.summary()
    with create_engine(base_url).connect() as cx:
        version = cx.execute(text("show server_version")).scalar()
    import os
    print(f"\n==== TỔNG: {ok}/{n} khẳng định đạt | PostgreSQL {version} | {os.cpu_count()} nhân CPU | {time.time() - started:.0f} giây")
    for g, (a, b) in rows.items():
        print(f"  {g:28} {a}/{b}")
    args.out.write_text(json.dumps({"date": time.strftime("%Y-%m-%d %H:%M"), "postgresql": version, "cpu_count": os.cpu_count(), "passed": ok, "total": n,
                                    "groups": rep.groups, "performance": perf}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {args.out.resolve()}")
    sys.exit(0 if ok == n else 1)


if __name__ == "__main__":
    main()
