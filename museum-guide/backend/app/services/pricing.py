"""Giá vé mô phỏng và thời lượng một lượt tham quan web, đọc từ bảng ticket_prices / app_settings."""
from sqlalchemy import select

PRICE = 30_000
# Demo prices. Staff check the age or student card at the gate; the QR carries no personal data.
DEFAULT_PRICES = {"adult": PRICE, "student": 15_000, "senior": 15_000, "child": 0}
DEFAULT_DURATION_SECONDS = 300


def current(db):
    from ..database.visitor_models import AppSetting, TicketPrice

    prices = dict(db.execute(select(TicketPrice.kind, TicketPrice.price_vnd)).all())
    duration = db.get(AppSetting, "visit_duration_seconds")
    return {"duration_seconds": duration.value if duration else DEFAULT_DURATION_SECONDS,
            "prices": {kind: prices.get(kind, price) for kind, price in DEFAULT_PRICES.items()}}


def save(db, duration_seconds, prices):
    from ..database.visitor_models import AppSetting, TicketPrice

    db.merge(AppSetting(key="visit_duration_seconds", value=duration_seconds))
    for kind, price in prices.items():
        db.merge(TicketPrice(kind=kind, price_vnd=price))
