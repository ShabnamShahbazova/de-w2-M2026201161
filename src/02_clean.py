"""2-ci addım — təmizləmə və `cleaning_log.csv`.

Hər addım ayrıca sətir kimi jurnala düşür:
    addım | əvvəl_sətir | sonra_sətir | təsir_edən_sətir | səbəb

İstifadə:  python src/02_clean.py
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from config import ROOT, customers_raw, orders_raw, out, sid_str
from rules import (AMOUNT_OUTLIER_THRESHOLD, DATA_YEAR, UNKNOWN_CITY, canon_city,
                   canon_status, norm_email, norm_phone, norm_text)

LOG_COLS = ["addım", "əvvəl_sətir", "sonra_sətir", "təsir_edən_sətir", "səbəb"]
log: list[dict] = []


def step(name: str, before: int, after: int, affected: int, reason: str) -> None:
    log.append({"addım": name, "əvvəl_sətir": before, "sonra_sətir": after,
                "təsir_edən_sətir": affected, "səbəb": reason})


# ---------------------------------------------------------------- customers
def clean_customers(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    n0 = len(df)
    print(f"[customers] başlanğıc: {n0:,} sətir")

    # pandas-ın NA skalyarlarını `None`-a çeviririk ki, qaydalar təmiz işləsin
    for c in ("city", "phone", "email"):
        df[c] = df[c].astype(object).where(df[c].notna(), None)

    # 1. tam dublikat sətirlər
    before = len(df)
    df = df.drop_duplicates(keep="first").reset_index(drop=True)
    step("customers: tam dublikat sətirlərin silinməsi", before, len(df),
         before - len(df), "unikallıq — generator 1% müştərini iki dəfə yazır")

    # 2. city — kanonik forma
    before = len(df)
    raw_city = df["city"]
    df["city"] = df["city"].map(canon_city)
    changed = int((raw_city.map(norm_text) != df["city"]).sum())
    step("customers: city kanonik formaya salındı", before, len(df), changed,
         "ardıcıllıq — eyni şəhər 'Bakı'/'BAKU'/'baki'/' Bakı ' kimi 2–4 yazılışda gəlir")

    # 3. phone — +994XXXXXXXXX
    before = len(df)
    parsed = df["phone"].map(norm_phone)
    df["phone"] = [p[0] for p in parsed]
    df["phone_valid"] = [p[1] for p in parsed]
    changed = int((~df["phone_valid"]).sum())
    step("customers: telefon +994XXXXXXXXX formatına salındı", before, len(df), changed,
         "ardıcıllıq — '+994 50 ', '050-', '(055) ' üç fərqli format; 9 rəqəm olmayanlar etibarsız")

    # 4. email
    before = len(df)
    parsed = df["email"].map(norm_email)
    df["email"] = [p[0] for p in parsed]
    df["email_valid"] = [p[1] for p in parsed]
    missing = int(df["email"].isna().sum())
    invalid = int(((~df["email_valid"]) & df["email"].notna()).sum())
    step("customers: email aşağı registrə salındı və yoxlanıldı", before, len(df),
         int((~df["email_valid"]).sum()),
         f"tamlıq/düzgünlük — {missing} email boşdur, {invalid} email sintaksisə uyğun deyil")

    # 5. təmizlikdən sonra customer_id təkrarı
    before = len(df)
    df = df.sort_values("customer_id").drop_duplicates("customer_id", keep="first")
    df = df.reset_index(drop=True)
    step("customers: customer_id üzrə təkrar sətirlərin silinməsi", before, len(df),
         before - len(df), "unikallıq — eyni customer_id bir neçə sətirdə")

    print(f"[customers] son: {len(df):,} sətir")
    return df


# ---------------------------------------------------------------- orders
def clean_orders() -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(orders_raw(), dtype={"order_date": "string", "status": "string",
                                          "amount": "string"},
                     keep_default_na=False)
    n0 = len(df)
    print(f"[orders] başlanğıc: {n0:,} sətir")
    facts: dict[str, int] = {}

    # 1. tam dublikat
    before = len(df)
    df = df.drop_duplicates(keep="first").reset_index(drop=True)
    facts["dup_full_rows"] = before - len(df)
    step("orders: tam dublikat sətirlərin silinməsi", before, len(df),
         before - len(df), "unikallıq — generator 0.6% sifarişi təkrar yazır")

    # 2. amount → ədəd
    before = len(df)
    amt = pd.to_numeric(df["amount"], errors="coerce")
    facts["amount_non_numeric"] = int(amt.isna().sum())
    facts["amount_na_text"] = int((df["amount"].astype(str).str.strip() == "N/A").sum())
    df["amount"] = amt
    df = df.dropna(subset=["amount"]).reset_index(drop=True)
    step("orders: 'N/A' və boş məbləğlərin silinməsi", before, len(df),
         before - len(df),
         "tamlıq/düzgünlük — 'N/A' mətni ədədi sütunda; doldurmaq üçün heç bir siqnal yoxdur")

    # 3. mənfi məbləğ
    before = len(df)
    facts["amount_negative"] = int((df["amount"] < 0).sum())
    df = df[df["amount"] >= 0].reset_index(drop=True)
    step("orders: mənfi məbləğli sətirlərin silinməsi", before, len(df),
         before - len(df), "düzgünlük — qaytarılma ayrıca cədvəl tələb edir; gəlirə mənfi yazmaq olmaz")

    # 4. kənar dəyərlər — SİLİNMİR, bayraq qoyulur
    before = len(df)
    df["is_amount_outlier"] = df["amount"] > AMOUNT_OUTLIER_THRESHOLD
    facts["amount_outlier"] = int(df["is_amount_outlier"].sum())
    step("orders: kənar məbləğlər bayraqlandı (silinmədi)", before, len(df),
         facts["amount_outlier"],
         f"dəqiqlik — >{AMOUNT_OUTLIER_THRESHOLD:,.0f} dəyərlər 500× şişirdilmiş səs-küydür; silinmir, hesabatda hər iki rəqəm verilir")

    # 5. tarix
    before = len(df)
    dt = pd.to_datetime(df["order_date"], format="%d.%m.%Y", errors="coerce")
    facts["date_unparsable"] = int(dt.isna().sum())
    df["order_date"] = dt
    df = df.dropna(subset=["order_date"]).reset_index(drop=True)
    step("orders: order_date DD.MM.YYYY → date", before, len(df), before - len(df),
         "dəqiqlik — mətn tarix; format xətası olan sətir tarixsiz qalır")

    # 6. gələcək tarix
    before = len(df)
    facts["date_future"] = int((df["order_date"].dt.year > DATA_YEAR).sum())
    df = df[df["order_date"].dt.year <= DATA_YEAR].reset_index(drop=True)
    step("orders: gələcək tarixli sətirlərin silinməsi", before, len(df),
         before - len(df),
         f"vaxtında olma — data {DATA_YEAR} ilini əhatə edir, 15.03.2027 kimi tarix məntiqsizdir")

    # 7. status
    before = len(df)
    raw_status = df["status"]
    facts["status_capital_completed"] = int((raw_status.str.strip() == "Completed").sum())
    df["status"] = df["status"].map(canon_status)
    changed = int((raw_status != df["status"]).sum())
    step("orders: status kanonik formaya salındı", before, len(df), changed,
         "ardıcıllıq — 'Completed'/'completed' eyni statusun iki yazılışıdır")

    # 8. order_id təkrarı
    before = len(df)
    df = df.drop_duplicates("order_id", keep="first").sort_values("order_id")
    df = df.reset_index(drop=True)
    step("orders: order_id üzrə təkrar sətirlərin silinməsi", before, len(df),
         before - len(df), "unikallıq — eyni order_id iki sətirdə")

    facts["raw_rows"] = n0
    facts["clean_rows"] = len(df)
    print(f"[orders] son: {len(df):,} sətir")
    return df, facts


# ---------------------------------------------------------------- ölçülər
def quality_dimensions(cust, orders, facts, raw_cust, raw_orders) -> pd.DataFrame:
    rows = [
        ("tamlıq", "customers.email boş", int(cust["email"].isna().sum()),
         "isna().sum()"),
        ("tamlıq", "orders.amount = 'N/A' (ədədi sütunda mətn)", facts["amount_na_text"],
         "value_counts() / to_numeric(errors='coerce')"),
        ("unikallıq", "customers: tam dublikat sətir", facts["cust_dup"],
         "duplicated().sum()"),
        ("unikallıq", "orders: tam dublikat sətir", facts["dup_full_rows"],
         "duplicated().sum()"),
        ("düzgünlük", "orders.amount mənfi", facts["amount_negative"],
         "(amount < 0).sum()"),
        ("düzgünlük", "orders.amount ədədə çevrilmir", facts["amount_non_numeric"],
         "to_numeric(errors='coerce').isna()"),
        ("ardıcıllıq", "customers.city — fərqli yazılış sayı (4 şəhər üçün)",
         int(raw_cust["city"].astype(str).nunique()),
         "value_counts() — kanonik formadan əvvəl"),
        ("ardıcıllıq", "orders.status 'Completed' (böyük hərflə)", facts["status_capital_completed"],
         "value_counts() — kanonik formadan əvvəl"),
        ("ardıcıllıq", "customers.phone — fərqli format sayı",
         int(raw_cust["phone"].astype(str).str.extract(r"^(\D*)")[0].nunique()),
         "phone.str[:5].value_counts()"),
        ("vaxtında olma", "orders: gələcək tarix (>2026)", facts["date_future"],
         "dt.year > 2026"),
        ("dəqiqlik", "orders: məbləğ 500× şişirdilmiş kənar dəyər",
         facts["amount_outlier"], "amount > 10 000"),
        ("dəqiqlik", "orders: parse olunmayan tarix", facts["date_unparsable"],
         "to_datetime(errors='coerce').isna()"),
    ]
    return pd.DataFrame(rows, columns=["ölçü", "problem", "say", "necə yoxladım"])


def main() -> int:
    if not (customers_raw().exists() and orders_raw().exists()):
        print("XƏTA: xam data yoxdur")
        return 1

    raw_cust = pd.read_json(customers_raw(), lines=True)
    raw_orders = pd.read_csv(orders_raw(), dtype={"order_date": "string",
                                                  "status": "string",
                                                  "amount": "string"},
                             keep_default_na=False)
    cust = clean_customers(raw_cust)
    facts = {"cust_dup": int(raw_cust.duplicated().sum())}
    orders, order_facts = clean_orders()
    facts.update(order_facts)

    cust.to_parquet(out("customers_clean.parquet"), index=False)
    orders.to_parquet(out("orders_clean.parquet"), index=False)

    df_log = pd.DataFrame(log, columns=LOG_COLS)
    df_log.to_csv(ROOT / "cleaning_log.csv", index=False, encoding="utf-8")

    qd = quality_dimensions(cust, orders, facts, raw_cust, raw_orders)
    qd.to_csv(out("quality_dimensions.csv"), index=False, encoding="utf-8")

    summary = {
        "student_id": sid_str(),
        "customers_rows": [int(len(raw_cust)), int(len(cust))],
        "orders_rows": [order_facts["raw_rows"], order_facts["clean_rows"]],
        "facts": facts,
        "log_steps": int(len(df_log)),
    }
    with open(out("clean_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n=== cleaning_log.csv ===")
    print(df_log.to_string(index=False, max_colwidth=52))
    print("\n=== keyfiyyət ölçüləri ===")
    print(qd.to_string(index=False, max_colwidth=48))
    print(f"\n[yazıldı] {ROOT / 'cleaning_log.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
