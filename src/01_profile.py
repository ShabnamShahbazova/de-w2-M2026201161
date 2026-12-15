"""1-ci addım — tanıma (profiling).

Hər iki xam faylı oxuyur, `shape` / `info()` / `isna().sum()` / `value_counts()`
nəticələrini ekrana verir və `out/profile_before.json` faylına yazır.

İstifadə:  python src/01_profile.py
"""
from __future__ import annotations

import io
import json
import sys

import pandas as pd

from config import customers_raw, orders_raw, out, sid_str

pd.set_option("display.width", 140)
pd.set_option("display.max_columns", 20)


def info_text(df: pd.DataFrame) -> str:
    buf = io.StringIO()
    df.info(buf=buf)
    return buf.getvalue()


def main() -> int:
    if not (customers_raw().exists() and orders_raw().exists()):
        print("XƏTA: xam data yoxdur. Əvvəlcə: python src/gen_w2.py " + sid_str())
        return 1

    customers = pd.read_json(customers_raw(), lines=True)
    orders = pd.read_csv(orders_raw(), dtype={"order_date": "string",
                                              "status": "string",
                                              "amount": "string"},
                         keep_default_na=False)

    print("=" * 78)
    print(f"CUSTOMERS — {customers_raw().name}")
    print("=" * 78)
    print("shape:", customers.shape)
    print(info_text(customers))
    print("\nisna().sum():\n", customers.isna().sum().to_string())
    print("\nduplicated (tam sətir):", int(customers.duplicated().sum()))
    print("\nduplicated (customer_id):", int(customers.duplicated("customer_id").sum()))
    print("\ncity value_counts():\n", customers["city"].value_counts(dropna=False).to_string())
    print("\nphone — ilk 3 simvol:\n",
          customers["phone"].str[:5].value_counts(dropna=False).to_string())
    print("\nemail boş:", int(customers["email"].isna().sum()))

    print()
    print("=" * 78)
    print(f"ORDERS — {orders_raw().name}")
    print("=" * 78)
    print("shape:", orders.shape)
    print(info_text(orders))
    print("\nisna().sum():\n", orders.isna().sum().to_string())
    print("\nduplicated (tam sətir):", int(orders.duplicated().sum()))
    print("\nduplicated (order_id):", int(orders.duplicated("order_id").sum()))
    print("\nstatus value_counts():\n", orders["status"].value_counts(dropna=False).to_string())

    amt_num = pd.to_numeric(orders["amount"], errors="coerce")
    non_numeric = orders["amount"][amt_num.isna()]
    print("\namount — ədədə çevrilməyən dəyərlər:\n",
          non_numeric.value_counts(dropna=False).to_string())
    print("\namount — mənfi dəyər sayı:", int((amt_num < 0).sum()))
    print("amount — >10 000 sayı:", int((amt_num > 10_000).sum()))
    print("amount — describe:\n", amt_num.describe().to_string())

    dates = pd.to_datetime(orders["order_date"], format="%d.%m.%Y", errors="coerce")
    print("\norder_date — parse olunmayan:", int(dates.isna().sum()))
    print("order_date — il paylanması:\n", dates.dt.year.value_counts(dropna=False).to_string())

    cust_ids = set(customers["customer_id"])
    orphan = int((~orders["customer_id"].isin(cust_ids)).sum())
    print("\nsifarişi olan, amma müştərisi tapılmayan sətir:", orphan,
          f"({orphan / len(orders):.2%})")

    profile = {
        "student_id": sid_str(),
        "customers": {
            "file": customers_raw().name,
            "shape": list(customers.shape),
            "isna": {k: int(v) for k, v in customers.isna().sum().items()},
            "dup_full_rows": int(customers.duplicated().sum()),
            "dup_customer_id": int(customers.duplicated("customer_id").sum()),
            "city_counts": {str(k): int(v) for k, v in
                            customers["city"].value_counts(dropna=False).items()},
            "email_missing": int(customers["email"].isna().sum()),
        },
        "orders": {
            "file": orders_raw().name,
            "shape": list(orders.shape),
            "isna": {k: int(v) for k, v in orders.isna().sum().items()},
            "dup_full_rows": int(orders.duplicated().sum()),
            "dup_order_id": int(orders.duplicated("order_id").sum()),
            "status_counts": {str(k): int(v) for k, v in
                              orders["status"].value_counts(dropna=False).items()},
            "amount_non_numeric": {str(k): int(v) for k, v in
                                   non_numeric.value_counts(dropna=False).items()},
            "amount_negative": int((amt_num < 0).sum()),
            "amount_gt_10000": int((amt_num > 10_000).sum()),
            "amount_describe": {k: (None if pd.isna(v) else float(v))
                                for k, v in amt_num.describe().items()},
            "date_unparsable": int(dates.isna().sum()),
            "year_counts": {str(k): int(v) for k, v in
                            dates.dt.year.value_counts(dropna=False).items()},
            "orphan_orders": orphan,
        },
        "first_look_suspicions": [
            "customers.city — eyni şəhər 2–4 fərqli yazılışda ('Bakı', 'BAKU', 'baki', ' Bakı ');",
            "orders.amount — 'N/A' mətn dəyəri, mənfi məbləğlər və normadan ~500 dəfə böyük dəyərlər;",
            "orders.order_date — DD.MM.YYYY mətni və 15.03.2027 (gələcək) tarixi;",
        ],
    }
    with open(out("profile_before.json"), "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)

    print("\n[ilk baxışda 3 şübhəli məqam]")
    for s in profile["first_look_suspicions"]:
        print("  -", s)
    print(f"\n[yazıldı] {out('profile_before.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
