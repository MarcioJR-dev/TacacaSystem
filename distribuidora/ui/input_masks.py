from __future__ import annotations


def _date_mask_from_digits(digits: str) -> str:
    digits = digits[:8]
    if len(digits) <= 2:
        return digits
    if len(digits) <= 4:
        return f"{digits[:2]}/{digits[2:]}"
    return f"{digits[:2]}/{digits[2:4]}/{digits[4:]}"


def _time_mask_from_digits(digits: str) -> str:
    digits = digits[:4]
    if len(digits) <= 2:
        return digits
    return f"{digits[:2]}:{digits[2:]}"


def attach_date_mask(entry) -> None:
    def _on_key_release(_event=None):
        digits = "".join(ch for ch in entry.get() if ch.isdigit())
        masked = _date_mask_from_digits(digits)
        if entry.get() != masked:
            entry.delete(0, "end")
            entry.insert(0, masked)
            entry.icursor(len(masked))

    entry.bind("<KeyRelease>", _on_key_release, add="+")


def attach_time_mask(entry) -> None:
    def _on_key_release(_event=None):
        digits = "".join(ch for ch in entry.get() if ch.isdigit())
        masked = _time_mask_from_digits(digits)
        if entry.get() != masked:
            entry.delete(0, "end")
            entry.insert(0, masked)
            entry.icursor(len(masked))

    entry.bind("<KeyRelease>", _on_key_release, add="+")
