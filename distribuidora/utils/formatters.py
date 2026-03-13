from __future__ import annotations


def parse_money(value: str | None) -> float | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None

    cleaned = cleaned.replace("R$", "").replace(".", "").replace(",", ".").strip()
    return float(cleaned)


def format_money(value: float | None) -> str:
    if value is None:
        return "-"
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"
