from __future__ import annotations

from datetime import date, datetime, timedelta


BR_DATE_FMT = "%d/%m/%Y"
BR_DATETIME_FMT = "%d/%m/%Y %H:%M"
ISO_DATETIME_FMT = "%Y-%m-%d %H:%M:%S"


def now_local() -> datetime:
    return datetime.now().replace(second=0, microsecond=0)


def to_iso_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.strftime(ISO_DATETIME_FMT)


def parse_br_datetime(date_text: str, time_text: str) -> datetime | None:
    date_text = normalize_date_text(date_text)
    time_text = normalize_time_text(time_text)
    if not date_text and not time_text:
        return None

    if not date_text:
        return None

    if not time_text:
        time_text = "00:00"

    return datetime.strptime(f"{date_text} {time_text}", BR_DATETIME_FMT)


def normalize_date_text(date_text: str | None) -> str:
    raw = (date_text or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())[:8]
    if not digits:
        return ""
    if len(digits) <= 2:
        return digits
    if len(digits) <= 4:
        return f"{digits[:2]}/{digits[2:]}"
    return f"{digits[:2]}/{digits[2:4]}/{digits[4:]}"


def normalize_time_text(time_text: str | None) -> str:
    raw = (time_text or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())[:4]
    if not digits:
        return ""
    if len(digits) <= 2:
        return digits
    return f"{digits[:2]}:{digits[2:]}"


def parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.strptime(value, ISO_DATETIME_FMT)


def format_br_datetime(value: str | datetime | None) -> str:
    if value is None:
        return "-"
    if isinstance(value, str):
        parsed = parse_iso_datetime(value)
        return parsed.strftime(BR_DATETIME_FMT) if parsed else "-"
    return value.strftime(BR_DATETIME_FMT)


def format_br_date(value: str | date | None) -> str:
    if value is None:
        return "-"
    if isinstance(value, str):
        parsed = parse_iso_datetime(value)
        return parsed.strftime(BR_DATE_FMT) if parsed else "-"
    return value.strftime(BR_DATE_FMT)


def day_key(target: date | None = None) -> str:
    target = target or date.today()
    return target.isoformat()


def week_key(target: date | None = None) -> str:
    target = target or date.today()
    iso = target.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def next_day(target: date | None = None) -> date:
    target = target or date.today()
    return target + timedelta(days=1)


def next_week_start(target: date | None = None) -> date:
    target = target or date.today()
    monday = target - timedelta(days=target.weekday())
    return monday + timedelta(days=7)
