"""Həftə 2 — ümumi konfiqurasiya və yollar."""
from __future__ import annotations

import os
from pathlib import Path

STUDENT_ID_ENV = "STUDENT_ID"
DEFAULT_ID = "2026201161"
STUDENT_NAME = "Şəbnəm Şahbazova"
STUDENT_GROUP = "656TR1"

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "out"
SHOTS = ROOT / "screenshots"
for _p in (DATA, OUT, SHOTS):
    _p.mkdir(parents=True, exist_ok=True)


def student_id() -> int:
    return int(os.getenv(STUDENT_ID_ENV, DEFAULT_ID).lstrip("M"))


def sid_str() -> str:
    return str(student_id())


def customers_raw() -> Path:
    return DATA / f"customers_{sid_str()}.jsonl"


def orders_raw() -> Path:
    return DATA / f"orders_{sid_str()}.csv"


def out(name: str) -> Path:
    return OUT / name
