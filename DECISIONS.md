# Qərar jurnalı — Həftə 2

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

Hər qərar: nə seçdim → hansı alternativi rədd etdim → niyə (öz datamla).

---

## 1. `amount = 'N/A'` → **silmək** (doldurmaq yox)

* **Seçim:** 199 sətri silmək.
* **Rədd edilən alternativlər:** (a) *medianla doldurmaq*; (b) *0 yazmaq*;
  (c) *sütunun ortalaması ilə doldurmaq*.
* **Niyə:** sifarişin həqiqi məbləği **heç yerdə yoxdur** — nə `orders`-də, nə
  `customers`-də onu bərpa edəcək siqnal var. Medianla doldursam gəlirə 199 × ~33 ≈
  **6 500** uydurma pul əlavə edərdim; 0 yazsam 199 sifariş "pulsuz" görünərdi.
  Silmək yeganə **izlənilə bilən** yoldur: 199 rəqəmi `cleaning_log.csv`-də qalır,
  itki 199/61 520 = **0.32%**-dir — hesabatın cavabını dəyişmir.

## 2. Mənfi məbləğlər → **silmək** (qaytarılma kimi saxlamaq yox)

* **Seçim:** 326 sətri silmək.
* **Rədd edilən alternativ:** mənfi məbləği **qaytarılma** kimi saxlayıb gəlirdən
  çıxmaq.
* **Niyə:** qaytarılma ayrıca **hadisədir** (tarixi, səbəbi, `order_id`-si olur) və
  ayrıca cədvəl tələb edir. Onu eyni sütunda mənfi rəqəm kimi saxlamaq
  `revenue_completed` rəqəmini **səssizcə** azaldır: 326 sətirin cəmi mənfi olduğu
  üçün "gəlir" anlayışı bulanıqlaşır. Əgər biznes qaytarılmaları istəsə, bu
  **yeni cədvəl** (və yeni ETL) məsələsidir, məbləğ sütununun işarəsi deyil.

## 3. Kənar (outlier) məbləğlər → **saxlamaq + bayraq** (silmək yox)

* **Seçim:** `is_amount_outlier = amount > 10 000` bayrağı; sətirlər qalır.
* **Rədd edilən alternativ:** `amount > 10 000` olan 92 sətri silmək.
* **Niyə:** bu 92 sətir (0.15%) gəlirin **75.66%**-ni təşkil edir
  (2 571 470.01 → 1 463 870.01). Bu qədər böyük təsiri olan qərar **data
  mühəndisinin səlahiyyətində deyil** — silinsə məlumat **birdəfəlik** itər;
  bayraq qoyulsa hər iki rəqəm hesablanır və qərar biznesə qalır. Ona görə iki pivot
  faylı yazdım: `pivot_city_month.csv` və `pivot_city_month_no_outliers.csv`.
  Bu qərar hesabatın cavabını dəyişdiyi üçün xüsusilə vacibdir: ən gəlirli ay
  outlier-lərlə **2026-09**, outlier-siz **2026-02**-dir.

## 4. Müştərisi tapılmayan 803 sifariş → **saxlamaq**, `city = "(naməlum)"`

* **Seçim:** `left` join + `(naməlum)` kateqoriyası.
* **Rədd edilən alternativlər:** (a) *inner join* (803 sifarişi atmaq);
  (b) *`customer_id`-ni ən yaxın mövcud ID ilə əvəz etmək*.
* **Niyə:** (a) gəlirin **3.43%**-ini (190 756.71) silərdi və aylıq cəmlər
  səssizcə azalardı; (b) tamamilə **uydurma** olardı — 803 sifarişin hansı şəhərə
  aid olduğunu bilmirik. `(naməlum)` isə şəffafdır: pivotda ayrı sətir kimi görünür
  (99 577.55) və cəm sütunu **bütün** gəliri göstərir.

## 5. `phone` → **normallaşdırmaq** (silmək yox), `email` boş → **saxlamaq**

* **Seçim:** 1 450 telefonu `+994XXXXXXXXX`-ə salmaq; 89 boş emaili `email_valid =
  false` ilə saxlamaq.
* **Rədd edilən alternativlər:** (a) *3 formatı olduğu kimi saxlamaq*;
  (b) *boş email sətrini silmək*.
* **Niyə:** (a) — `+994 50 1234567` ilə `050-1234567` eyni nömrədir; normallaşdırmasaq
  **"eyni müştəri iki fərqli nömrə"** görünür və deduplikasiya sınardı.
  (b) — email **əlaqə kanalıdır**, sifarişin özü deyil; 89 müştərini silmək
  onların **3 500+-dən çox** sifarişini də itirərdi. Boşluğu **bayraqla** bildirmək
  marketinq komandasına kifayətdir.

## 6. Təmizləmə qaydaları **ortaq modulda** (`src/rules.py`)

* **Seçim:** `city`, `phone`, `status`, həddlər bir modulda; pandas və Polars hər
  ikisi oradan oxuyur.
* **Rədd edilən alternativ:** hər skriptdə qaydaları təkrar yazmaq.
* **Niyə:** tələb "nəticələr eyni olmalıdır"dır. Qayda iki yerdə yazılsa, biri
  dəyişəndə digəri köhnə qalır və fərq **səssiz** yaranır. Nəticə: maksimal fərq
  **0.000000**, `results_equal: true`.
