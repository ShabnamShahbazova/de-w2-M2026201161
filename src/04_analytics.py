"""4-cü addım — analitik cədvəllər.

(a) Şəhər × ay gəlir pivotu (yalnız `completed` sifarişlər)
    — kənar (outlier) dəyərlərlə və onlarsız iki variant.
(b) Müştərinin 1-ci və 2-ci sifarişi arasındakı günlərin medianası.
(c) Gəlirin ən çox olduğu ay və şəhər.

İstifadə:  python src/04_analytics.py
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from config import out


def main() -> int:
    df = pd.read_parquet(out("orders_joined.parquet"))
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["year_month"] = df["order_date"].dt.strftime("%Y-%m")

    completed = df[df["status"] == "completed"]
    clean_comp = completed[~completed["is_amount_outlier"]]

    def pivot(src: pd.DataFrame) -> pd.DataFrame:
        p = src.pivot_table(index="city", columns="year_month", values="amount",
                            aggfunc="sum", fill_value=0.0)
        p.loc["CƏMİ"] = p.sum(numeric_only=True)
        p["CƏMİ"] = p.sum(axis=1, numeric_only=True)
        return p.round(2)

    p_all = pivot(completed)
    p_clean = pivot(clean_comp)

    p_all.to_csv(out("pivot_city_month.csv"), encoding="utf-8")
    p_clean.to_csv(out("pivot_city_month_no_outliers.csv"), encoding="utf-8")

    # ---------------------------------------------------------------- (b)
    oc = df[df["status"] == "completed"].sort_values(["customer_id", "order_date",
                                                      "order_id"]).copy()
    oc["rn"] = oc.groupby("customer_id").cumcount()
    first = oc.loc[oc["rn"] == 0, ["customer_id", "order_date"]]
    second = oc.loc[oc["rn"] == 1, ["customer_id", "order_date"]]
    pair = first.merge(second, on="customer_id", suffixes=("_1", "_2"))
    pair["gap_days"] = (pair["order_date_2"] - pair["order_date_1"]).dt.days
    median_gap = float(pair["gap_days"].median()) if len(pair) else None
    mean_gap = round(float(pair["gap_days"].mean()), 2) if len(pair) else None

    # ---------------------------------------------------------------- (c)
    month_rev = completed.groupby("year_month")["amount"].sum().sort_values(ascending=False)
    city_rev = completed.groupby("city")["amount"].sum().sort_values(ascending=False)

    kpi = {
        "orders_total": int(len(df)),
        "orders_completed": int(len(completed)),
        "revenue_completed": round(float(completed["amount"].sum()), 2),
        "revenue_completed_no_outliers": round(float(clean_comp["amount"].sum()), 2),
        "revenue_outlier_delta": round(float(completed["amount"].sum()
                                            - clean_comp["amount"].sum()), 2),
        "revenue_outlier_delta_percent": round(100 * float(
            completed["amount"].sum() - clean_comp["amount"].sum())
            / float(clean_comp["amount"].sum()), 2),
        "pivot_rows": int(p_all.shape[0]),
        "pivot_cols": int(p_all.shape[1]),
        "median_days_1st_2nd_order": median_gap,
        "mean_days_1st_2nd_order": mean_gap,
        "customers_with_2plus_orders": int(len(pair)),
        "top_month_by_revenue": {"month": str(month_rev.index[0]),
                                 "revenue": round(float(month_rev.iloc[0]), 2)},
        "top_city_by_revenue": {"city": str(city_rev.index[0]),
                                "revenue": round(float(city_rev.iloc[0]), 2)},
        "monthly_revenue": {str(k): round(float(v), 2) for k, v in month_rev.items()},
        "city_revenue": {str(k): round(float(v), 2) for k, v in city_rev.items()},
    }
    with open(out("kpi.json"), "w", encoding="utf-8") as f:
        json.dump(kpi, f, ensure_ascii=False, indent=2)

    pd.set_option("display.width", 200)
    print("(a) Şəhər × ay gəlir pivotu (kənar dəyərlərlə):")
    print(p_all.to_string())
    print("\n(a') Eyni pivot, kənar dəyərlər çıxarılmış:")
    print(p_clean.to_string())
    print(f"\n(b) 1-ci və 2-ci sifariş arası median: {median_gap} gün "
          f"(orta: {mean_gap}; {len(pair):,} müştəri 2+ sifariş edib)")
    print(f"(c) Ən gəlirli ay: {kpi['top_month_by_revenue']}")
    print(f"    Ən gəlirli şəhər: {kpi['top_city_by_revenue']}")
    print(f"\n    Kənar dəyərlərin gəlirə təsiri: {kpi['revenue_outlier_delta']:,.2f} "
          f"({kpi['revenue_outlier_delta_percent']}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
