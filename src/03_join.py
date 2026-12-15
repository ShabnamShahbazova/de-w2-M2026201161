"""3-cü addım — sifarişləri müştərilərlə birləşdirmə.

`merge(validate="many_to_one", indicator=True)` ilə:
  * hər sifarişin ən çoxu BİR müştərisi ola bilər (`many_to_one`) — pozulursa xəta;
  * `_merge` sütunu hansı sifarişin müştərisi tapılmadığını göstərir.

Tapılmayan müştərilər SİLİNMİR: `city` sütununda "(naməlum)" kimi saxlanılır ki,
gəlirin ümumi məbləği itməsin.

İstifadə:  python src/03_join.py
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from config import out
from rules import UNKNOWN_CITY

CUST_COLS = ["customer_id", "city", "phone", "email", "phone_valid", "email_valid"]


def main() -> int:
    cust = pd.read_parquet(out("customers_clean.parquet"))
    orders = pd.read_parquet(out("orders_clean.parquet"))

    use = [c for c in CUST_COLS if c in cust.columns]

    merged = orders.merge(
        cust[use], on="customer_id", how="left",
        validate="many_to_one", indicator=True,
    )
    merged = merged.rename(columns={"_merge": "customer_match"})

    unmatched = int((merged["customer_match"] == "left_only").sum())
    matched = int((merged["customer_match"] == "both").sum())
    merged["city"] = merged["city"].fillna(UNKNOWN_CITY)

    out_path = out("orders_joined.parquet")
    merged.to_parquet(out_path, index=False)

    orphan_share = unmatched / len(merged) if len(merged) else 0
    summary = {
        "orders_clean_rows": int(len(orders)),
        "customers_clean_rows": int(len(cust)),
        "matched": matched,
        "unmatched": unmatched,
        "unmatched_share": round(orphan_share, 5),
        "unmatched_amount_sum": round(float(
            merged.loc[merged["customer_match"] == "left_only", "amount"].sum()), 2),
        "handling": "silinmədi — city = '(naməlum)' kimi saxlanıldı",
        "revenue_kept_percent": round(100 * (1 - float(
            merged.loc[merged["customer_match"] == "left_only", "amount"].sum())
            / float(merged["amount"].sum())), 3),
    }
    with open(out("join_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\ncity paylanması (birləşmədən sonra):")
    print(merged["city"].value_counts().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
