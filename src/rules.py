"""Təmizləmə qaydaları — pandas və Polars hər ikisi BU modulu işlədir.

Qaydalar bir yerdə saxlanılır ki, iki implementasiya arasında sürüşmə olmasın.
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------- şəhər
# Datada 4 şəhərin hər biri 2–4 fərqli yazılışda gəlir.
CITY_CANON = "Bakı|Gəncə|Sumqayıt|Lənkəran"

_CITY_VARIANTS = {
    "Bakı": ["Bakı", "BAKU", "baki", " Bakı "],
    "Gəncə": ["Gəncə", "Gence", "GANJA"],
    "Sumqayıt": ["Sumqayıt", "Sumgait"],
    "Lənkəran": ["Lənkəran", "Lankaran"],
}

CITY_MAP: dict[str, str] = {}
for _canon, _variants in _CITY_VARIANTS.items():
    for _v in _variants:
        CITY_MAP[_v] = _canon

UNKNOWN_CITY = "(naməlum)"

# ---------------------------------------------------------------- status
STATUS_MAP = {"completed": "completed", "cancelled": "cancelled", "new": "new"}

# ---------------------------------------------------------------- telefon
PHONE_RE = re.compile(r"\D+")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")

# ---------------------------------------------------------------- həddlər
AMOUNT_OUTLIER_THRESHOLD = 10_000.0     # ×500 səs-küyü bunun üstünə düşür
DATA_YEAR = 2026                        # datanın əhatə etdiyi il


def norm_text(value: str | None) -> str | None:
    """NFC + kənar boşluqların silinməsi (boş / NaN → None)."""
    if value is None:
        return None
    if isinstance(value, float) and value != value:      # NaN
        return None
    s = unicodedata.normalize("NFC", str(value)).strip()
    return s or None


def canon_city(value: str | None) -> str:
    """Şəhər adını kanonik formaya gətirir."""
    s = norm_text(value)
    if s is None:
        return UNKNOWN_CITY
    if s in CITY_MAP:
        return CITY_MAP[s]
    folded = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    for canon, variants in _CITY_VARIANTS.items():
        if any(unicodedata.normalize("NFKD", v).encode("ascii", "ignore")
               .decode().lower().strip() == folded for v in variants):
            return canon
    return UNKNOWN_CITY


def norm_phone(value: str | None) -> tuple[str | None, bool]:
    """Telefonu +994XXXXXXXXX formatına gətirir.

    Qaytarır: (normallaşmış, etibarlıdır_mı).  Etibarsız → (None, False).
    """
    s = norm_text(value)
    if s is None:
        return None, False
    digits = PHONE_RE.sub("", s)
    if len(digits) == 12 and digits.startswith("994"):
        digits = digits[3:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) != 9:
        return None, False
    return f"+994{digits}", True


def norm_email(value: str | None) -> tuple[str | None, bool]:
    s = norm_text(value)
    if s is None:
        return None, False
    s = s.lower()
    return s, bool(EMAIL_RE.match(s))


def canon_status(value: str | None) -> str:
    s = norm_text(value) or ""
    return STATUS_MAP.get(s.lower(), s.lower())


def is_amount_outlier(amount: float) -> bool:
    return amount is not None and amount > AMOUNT_OUTLIER_THRESHOLD
