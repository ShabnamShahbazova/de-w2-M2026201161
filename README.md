# de-w2-M2026201161 — Çirkli datanın təmizlənməsi

**Şəbnəm Şahbazova** · Tələbə ID: **2026201161** · Qrup: **656TR1**
AzTU · Python ilə Data Mühəndisliyi (magistratura) · Həftə 2 fərdi tapşırıq

---

## Nə var bu repoda

| Yol | Nə üçündür |
|---|---|
| `src/gen_w2.py` | Fərdi "çirkli" dataset generatoru (`python src/gen_w2.py 2026201161`) |
| `src/rules.py` | Təmizləmə qaydaları — **pandas və Polars üçün ortaq** |
| `src/01_profile.py` | Tanıma: `shape`, `info()`, `isna().sum()`, `value_counts()` |
| `src/02_clean.py` | Təmizləmə + `cleaning_log.csv` + keyfiyyət ölçüləri |
| `src/03_join.py` | `validate="many_to_one"` + `indicator=True` ilə birləşmə |
| `src/04_analytics.py` | 4(a) pivot, 4(b) median gün, 4(c) top ay/şəhər |
| `src/05_polars.py` | Aynı boru xətti **Polars lazy** API ilə + sürət müqayisəsi |
| `src/capture.py` | Ekran görüntüləri: real çıxışı tutub `screenshots/*.png` yazır |
| `src/regen_screenshots.py` | Bütün görüntüləri `.log`-lardakı əmrlərlə **yenidən** çəkir |
| `cleaning_log.csv` | Təmizləmənin **13 addımı** (addım, əvvəl, sonra, təsir, səbəb) |
| `out/` | Profillər, keyfiyyət ölçüləri, pivotlar, KPI, benchmark |
| `screenshots/` | `whoami`, `date` və ID görünən 6 ekran görüntüsü |
| `REPORT.md` `DECISIONS.md` `AI_USAGE.md` | Hesabat, qərar jurnalı, AI istifadəsi |

## Quraşdırma və işləmə

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/gen_w2.py 2026201161   # data/ yaranır (git-ə düşmür)
python src/01_profile.py          # → out/profile_before.json
python src/02_clean.py            # → cleaning_log.csv, out/*.parquet
python src/03_join.py             # → out/orders_joined.parquet
python src/04_analytics.py        # → out/pivot_city_month.csv, out/kpi.json
python src/05_polars.py           # → out/bench_pandas_polars.json
```

## Ekran görüntülərini yenidən çəkmək

```powershell
python src/regen_screenshots.py --dry-run   # yalnız plan: hansı addım, hansı əmrlər
python src/regen_screenshots.py             # hamısını yenidən çək
python src/regen_screenshots.py 02_clean    # yalnız seçilmiş addım
```

`screenshots/*.log`-dakı `PS> ...` sətirləri oxunur və `src/capture.py` eyni
adla yenidən işlədilir: banner-dəki `whoami`, `date`, `pip list`, `python
--version` **cari maşının** real nəticələri ilə yenilənir. Mətn əl ilə
dəyişdirilmir — PNG-də də həmin mətn təsvir olunub, ona görə həm log, həm
şəkil eyni icradan doğmalıdır.

> `02 → 03 → 04/05` ardıcıllığı **vacibdir**: törəmə fayllar (`out/*.parquet`)
> repoda saxlanmır, onlar əvvəlki addımların nəticəsidir.

## Əsas rəqəmlər

| Göstərici | Dəyər |
|---|---|
| `customers` sətir sayı | 2 185 → **2 161** |
| `orders` sətir sayı | 61 520 → **60 506** |
| Təmizləmə addımları | **13** (`cleaning_log.csv`) |
| Müştərisi tapılmayan sifariş | **803** (1.327%) — silinmədi, `(naməlum)` |
| Tamamlanmış sifariş gəliri | **2 571 470.01** |
| 1-ci → 2-ci sifariş medianası | **18.0 gün** |
| Top ay / top şəhər | **2026-09** / **Bakı** |
| Polars vs pandas | **0.071 s vs 0.149 s** → **2.11×** |

Tam təfərrüat: [`REPORT.md`](REPORT.md) · qərarlar: [`DECISIONS.md`](DECISIONS.md)

## Data haqqında

`data/` qovluğu repoda **yoxdur** (`.gitignore`-dadır). `python src/gen_w2.py 2026201161`
eyni ID ilə **həmişə eyni** iki faylı yaradır (`random.Random(sid)`):
`customers_2026201161.jsonl` (2 185 sətir) və `orders_2026201161.csv` (61 520 sətir).
