"""Cổng thanh toán VNPAY (API 2.1.0): tạo link thanh toán có chữ ký và kiểm chữ ký kết quả trả về.

Cách ký theo mã mẫu của VNPAY: tham số xếp theo tên, mã hóa URL kiểu PHP (dấu cách thành '+'),
bỏ giá trị rỗng, rồi HMAC-SHA512 bằng VNPAY_HASH_SECRET.
"""
from datetime import datetime, timedelta
import hashlib
import hmac
from ipaddress import ip_address
import re
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

EXPIRE_MINUTES = 15
REF = re.compile(r"[0-9a-f]{32}\d{10}")


def enabled(settings):
    """Chỉ bật khi có đủ mã website và khóa ký; thiếu một trong hai thì giữ thanh toán mô phỏng."""
    return bool(settings.vnpay_tmn_code and settings.vnpay_hash_secret.get_secret_value())


def query(params):
    def encode(text):
        return quote_plus(str(text)).replace("~", "%7E")
    return "&".join(f"{encode(k)}={encode(v)}" for k, v in sorted(params.items()) if v not in ("", None))


def sign(params, secret):
    return hmac.new(secret.encode(), query(params).encode(), hashlib.sha512).hexdigest()


def verify(params, secret):
    """Khóa rỗng thì ai cũng tự ký được, nên luôn coi là không hợp lệ."""
    data = {k: v for k, v in params.items() if k not in ("vnp_SecureHash", "vnp_SecureHashType")}
    received = params.get("vnp_SecureHash", "").lower()
    return bool(secret) and hmac.compare_digest(received.encode(), sign(data, secret).encode())


def return_url(settings):
    return settings.vnpay_return_url or settings.cors_origins.split(",")[0].strip().rstrip("/") + "/payment-result"


def client_ip(request):
    """IP khách (sau Caddy và nginx). Chỉ để VNPAY ghi nhận, không dùng để phân quyền."""
    raw = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "")
    try:
        return str(ip_address(raw))
    except ValueError:
        return "127.0.0.1"


def payment_url(settings, ticket_id, amount_vnd, ip, now=None):
    """Mỗi lần tạo link dùng một vnp_TxnRef mới (mã đơn + thời điểm), vì VNPAY không nhận lại mã đã dùng."""
    now = now or datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
    params = {
        "vnp_Version": "2.1.0", "vnp_Command": "pay", "vnp_TmnCode": settings.vnpay_tmn_code,
        "vnp_Amount": amount_vnd * 100, "vnp_CurrCode": "VND",
        "vnp_TxnRef": f"{ticket_id}{int(now.timestamp()):010d}",
        "vnp_OrderInfo": f"Thanh toan ve bao tang {ticket_id[-8:]}", "vnp_OrderType": "other", "vnp_Locale": "vn",
        "vnp_ReturnUrl": return_url(settings), "vnp_IpAddr": ip,
        "vnp_CreateDate": now.strftime("%Y%m%d%H%M%S"),
        "vnp_ExpireDate": (now + timedelta(minutes=EXPIRE_MINUTES)).strftime("%Y%m%d%H%M%S"),
    }
    secret = settings.vnpay_hash_secret.get_secret_value()
    return f"{settings.vnpay_payment_url}?{query(params)}&vnp_SecureHash={sign(params, secret)}"


def ticket_id_from(params):
    ref = params.get("vnp_TxnRef", "")
    return ref[:32] if REF.fullmatch(ref) else ""


def succeeded(params):
    return params.get("vnp_ResponseCode") == "00" and params.get("vnp_TransactionStatus") == "00"
