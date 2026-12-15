"""5-ci addım — təmizləmə + 4(a) pivotu Polars **lazy** API ilə.

Eyni boru xətti pandas ilə də yazılır ki, müddətlər müqayisə olunsun.
Nəticələr tutuşdurulur (`pl.allclose` səviyyəsində), 3 ölçmənin ortası götürülür
və optimallaşdırılmış plan `out/polars_explain.txt` faylına yazılır.

İstifadə:  python src/05_polars.py
"""
from __future__ import annotations

import json
import sys
import time
from statistics import mean

import pandas as pd
import polars as pl

from config import customers_raw, orders_raw, out
from rules import (AMOUNT_OUTLIER_THRESHOLD, CITY_MAP, DATA_YEAR, UNKNOWN_CITY,
                   canon_city, canon_status, norm_phone)

RUNS = 3
PAD = "\u200b"


# ---------------------------------------------------------------- polars
def polars_pipeline() -> tuple[pl.DataFrame, str]:
    cust = (
        pl.scan_ndjson(customers_raw())
        .unique(maintain_order=True)
        .with_columns(
            pl.col("city").str.strip_chars()
            .replace_strict(CITY_MAP, default=UNKNOWN_CITY).alias("city"),
            pl.col("phone").cast(pl.Utf8, strict=False)
            .str.replace_all(r"\D", "").str.slice(-9).alias("phone9"),
        )
        .unique(subset=["customer_id"], keep="first")
        .select("customer_id", "city")
    )

    orders = (
        pl.scan_csv(
            orders_raw(),
            schema_overrides={"order_id": pl.Int64, "customer_id": pl.Int64,
                              "order_date": pl.Utf8, "status": pl.Utf8,
                              "amount": pl.Utf8},
        )
        .unique(maintain_order=True)
        .with_columns(pl.col("amount").cast(pl.Float64, strict=False))
        .filter(pl.col("amount").is_not_null(), pl.col("amount") >= 0)
        .with_columns(
            pl.col("order_date").str.strptime(pl.Date, "%d.%m.%Y", strict=False)
            .alias("order_date")
        )
        .filter(pl.col("order_date").is_not_null(),
                pl.col("order_date").dt.year() <= DATA_YEAR)
        .with_columns(
            pl.col("status").str.strip_chars().str.to_lowercase(),
            (pl.col("amount") > AMOUNT_OUTLIER_THRESHOLD).alias("is_amount_outlier"),
        )
        .unique(subset=["order_id"], keep="first")
    )

    joined = (
        orders.join(cust, on="customer_id", how="left", validate="m:1")
        .with_columns(
            pl.col("city").fill_null(UNKNOWN_CITY),
            pl.col("order_date").dt.strftime("%Y-%m").alias("year_month"),
        )
        .filter(pl.col("status") == "completed")
        .group_by("city", "year_month")
        .agg(pl.col("amount").sum())
    )

    explain = joined.explain(optimized=True)
    df = joined.collect()
    wide = df.pivot(on="year_month", index="city", values="amount",
                    aggregate_function="sum").sort("city")
    wide = wide.with_columns(pl.exclude("city").fill_null(0.0))
    return wide, explain


# ---------------------------------------------------------------- pandas
def pandas_pipeline() -> pd.DataFrame:
    cust = pd.read_json(customers_raw(), lines=True).drop_duplicates()
    cust["city"] = cust["city"].map(canon_city)
    cust["phone"] = cust["phone"].map(lambda v: norm_phone(v)[0])
    cust = cust.sort_values("customer_id").drop_duplicates("customer_id")

    o = pd.read_csv(orders_raw(), dtype={"order_date": "string", "status": "string",
                                         "amount": "string"})
    o = o.drop_duplicates()
    o["amount"] = pd.to_numeric(o["amount"], errors="coerce")
    o = o.dropna(subset=["amount"])
    o = o[o["amount"] >= 0]
    o["order_date"] = pd.to_datetime(o["order_date"], format="%d.%m.%Y", errors="coerce")
    o = o.dropna(subset=["order_date"])
    o = o[o["order_date"].dt.year <= DATA_YEAR]
    o["status"] = o["status"].map(canon_status)
    o["is_amount_outlier"] = o["amount"] > AMOUNT_OUTLIER_THRESHOLD
    o = o.drop_duplicates("order_id")

    m = o.merge(cust[["customer_id", "city"]], on="customer_id", how="left",
                validate="many_to_one")
    m["city"] = m["city"].fillna(UNKNOWN_CITY)
    m["year_month"] = m["order_date"].dt.strftime("%Y-%m")
    m = m[(m["status"] == "completed")]
    return m.pivot_table(index="city", columns="year_month", values="amount",
                         aggfunc="sum", fill_value=0.0).round(6)


def main() -> int:
    if not (customers_raw().exists() and orders_raw().exists()):
        print("XƏTA: xam data yoxdur")
        return 1

    print(f"polars  {pl.__version__} / pandas {pd.__version__}")

    pol_times, pandas_times = [], []
    wide = explain = None
    for i in range(RUNS):
        t0 = time.perf_counter()
        wide, explain = polars_pipeline()
        pol_times.append(time.perf_counter() - t0)
        print(f"  polars run {i + 1}: {pol_times[-1]:.3f}s")

        t0 = time.perf_counter()
        pd_res = pandas_pipeline()
        pandas_times.append(time.perf_counter() - t0)
        print(f"  pandas run {i + 1}: {pandas_times[-1]:.3f}s")

    # ---------------------------------------------------------------- tutuşdurma
    pl_df = wide.to_pandas().set_index("city").sort_index()
    pl_df.columns = [str(c) for c in pl_df.columns]
    pd_df = pd_res.sort_index()
    pd_df.columns = [str(c) for c in pd_df.columns]

    cols = sorted(set(pl_df.columns) & set(pd_df.columns))
    rows = sorted(set(pl_df.index) & set(pd_df.index))
    diff = (pl_df.loc[rows, cols] - pd_df.loc[rows, cols]).abs()
    max_diff = float(diff.to_numpy().max()) if diff.size else 0.0
    same_shape = pl_df.shape == pd_df.shape

    # 4(a) addımının nəticəsi ilə də tutuşdururuq (ayrı boru xətti, ayrıca fayl)
    ref_path = out("pivot_city_month.csv")
    ref_check = {"checked": False}
    if ref_path.exists():
        ref = pd.read_csv(ref_path, index_col=0).drop(index="CƏMİ", errors="ignore")
        ref = ref.drop(columns=["CƏMİ"], errors="ignore")
        ref = ref.loc[[r for r in rows if r in ref.index],
                      [c for c in cols if c in ref.columns]]
        d2 = (pl_df.loc[ref.index, ref.columns] - ref).abs()
        ref_check = {
            "checked": True,
            "ref_file": ref_path.name,
            "max_abs_diff_vs_step4": round(float(d2.to_numpy().max()), 6),
            "equal": bool(float(d2.to_numpy().max()) < 0.01),
        }

    result = {
        "runs": RUNS,
        "polars_sec": [round(x, 3) for x in pol_times],
        "polars_mean_sec": round(mean(pol_times), 3),
        "pandas_sec": [round(x, 3) for x in pandas_times],
        "pandas_mean_sec": round(mean(pandas_times), 3),
        "speedup_polars_vs_pandas": round(mean(pandas_times) / mean(pol_times), 2),
        "same_shape": same_shape,
        "polars_shape": list(pl_df.shape),
        "pandas_shape": list(pd_df.shape),
        "max_abs_diff": round(max_diff, 6),
        "results_equal": bool(same_shape and max_diff < 0.01),
        "vs_step4_pivot": ref_check,
        "polars_version": pl.__version__,
        "pandas_version": pd.__version__,
    }
    with open(out("bench_pandas_polars.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with open(out("polars_explain.txt"), "w", encoding="utf-8") as f:
        f.write(explain)
    pl_df.round(2).to_csv(out("polars_pivot.csv"), encoding="utf-8")

    print("\n--- optimallaşdırılmış Polars planı ---")
    print(explain)
    print("\n--- nəticə ---")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    assert result["results_equal"], "Polars və pandas nəticələri uyğun gəlmir!"
    return 0


if __name__ == "__main__":
    sys.exit(main())
