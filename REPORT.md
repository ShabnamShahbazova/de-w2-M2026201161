# Həftə 2 — Hesabat: Çirkli datanın təmizlənməsi

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**
Data: 2026-12-15 · Repo: `de-w2-M2026201161`

---

## 1. Başlanğıc və son sətir sayı

| Cədvəl | Başlanğıc | Son | Atılan | Səbəb (qısa) |
|---|---|---|---|---|
| `customers` (JSONL) | **2 185** | **2 161** | 24 | tam dublikat sətir |
| `orders` (CSV) | **61 520** | **60 506** | 1 014 | ↓ aşağıdakı cədvəl |

### Hər atılan sətir qrupunun səbəbi (`cleaning_log.csv`, 13 addım)

| Addım | Əvvəl | Sonra | Təsir | Səbəb |
|---|---|---|---|---|
| customers: tam dublikat | 2 185 | 2 161 | **24** | generator 1% müştərini iki dəfə yazır |
| orders: tam dublikat | 61 520 | 61 161 | **359** | generator 0.6% sifarişi təkrar yazır |
| orders: `'N/A'` məbləğ | 61 161 | 60 962 | **199** | ədədi sütunda mətn; doldurmaq üçün siqnal yoxdur |
| orders: mənfi məbləğ | 60 962 | 60 636 | **326** | qaytarılma ayrıca cədvəl tələb edir |
| orders: gələcək tarix (>2026) | 60 636 | 60 506 | **130** | data 2026 ilini əhatə edir; `15.03.2027` məntiqsizdir |
| **Cəmi atılan (orders)** | | | **1 014** | |

**Satır atmayan, dəyəri düzəldən addımlar** (jurnalda `əvvəl = sonra`, `təsir` = dəyişən sətir):

| Addım | Təsir | Nə edildi |
|---|---|---|
| customers: `city` kanonikləşdirmə | **1 203** | 11 fərqli yazılış → 4 şəhər (`BAKU`, `baki`, ` Bakı ` → `Bakı`; `Gence`, `GANJA` → `Gəncə`; …) |
| customers: telefon | **1 450** | `+994 50 …`, `050-…`, `(055) …` → `+994XXXXXXXXX` |
| customers: email | 89 | aşağı registr + sintaksis yoxlaması (89-ı boşdur, 0-ı sintaksisə uyğunsuzdur) |
| orders: kənar məbləğlər | **92** | `amount > 10 000` bayraqlandı (`is_amount_outlier`), **silinmədi** |
| orders: `status` | **14 876** | `Completed` → `completed` |
| orders: tarix → `date` | 0 | parse xətası olan sətir tapılmadı |

---

## 2. Altı keyfiyyət ölçüsü — hər biri üçün tapılan problem

`out/quality_dimensions.csv`

| Ölçü | Problem | Say | Necə yoxladım |
|---|---|---|---|
| **tamlıq** | `customers.email` boş | **89** (4.1%) | `isna().sum()` |
| **tamlıq** | `orders.amount = 'N/A'` | **199** | `to_numeric(errors='coerce').isna()` |
| **unikallıq** | customers tam dublikat | **24** | `duplicated().sum()` |
| **unikallıq** | orders tam dublikat | **359** | `duplicated().sum()` |
| **düzgünlük** | `amount < 0` | **326** | `(amount < 0).sum()` |
| **düzgünlük** | `amount` ədədə çevrilmir | **199** | `to_numeric(errors='coerce')` |
| **ardıcıllıq** | `city` — 4 şəhər üçün **11** fərqli yazılış | **11** | `value_counts()` |
| **ardıcıllıq** | `status = 'Completed'` (böyük hərf) | **14 876** | `value_counts()` |
| **ardıcıllıq** | `phone` — **3** fərqli format | **3** | `phone.str[:5].value_counts()` |
| **vaxtında olma** | `order_date` 2027-ci ildə (`15.03.2027`) | **130** | `dt.year > 2026` |
| **dəqiqlik** | `amount` 500× şişirdilmiş | **92** | `amount > 10 000` |
| **dəqiqlik** | parse olunmayan tarix | **0** | `to_datetime(errors='coerce').isna()` |

**Altı ölçünün hamısı datada tapıldı** — "tapılmadı" deyilən ölçü yoxdur; yeganə
0 nəticə `datetime` parse xətasıdır (generator tarixi həmişə düzgün formatda yazır,
səhv olan tarix **məntiqsizdir**, formatı yox).

**İlk baxışda gördüyüm 3 şübhəli məqam** (`01_profile.py`):
1. `city` — eyni şəhər 2–4 fərqli yazılışda;
2. `amount` — `'N/A'` mətni, mənfi dəyərlər və normadan ~500× böyük dəyərlər;
3. `order_date` — `DD.MM.YYYY` mətni və gələcək tarix `15.03.2027`.

---

## 3. Birləşdirmə (`validate="many_to_one"`, `indicator=True`)

* 60 506 təmiz sifarişin **59 703**-ü müştəri ilə uyğunlaşdı, **803**-ü (**1.327%**) — yox.
* Uyğunsuz sifarişlərin məbləği **190 756.71** — ümumi gəlirin **3.43%**-i.
* **Onlarla nə etdim:** **silmədim**. `city = "(naməlum)"` kimi saxladım, çünki
  silsəm gəlir 3.43% azalardı və "hansı şəhər daha çox qazandı" cavabı dəyişərdi
  (bax: `out/join_summary.json`, `revenue_kept_percent = 96.571`).
* Nə üçün `validate="many_to_one"`: sifarişin ən çoxu **bir** müştərisi ola bilər.
  Əgər `customers`-də təkrar `customer_id` qalsaydı, merge **xəta atardı** — bu,
  təmizləmənin (24 dublikatın silinməsi) doğru işlədiyinin avtomatik sübutudur.
  `indicator=True` isə `_merge` sütununu verir: `both` (59 703) / `left_only` (803).

---

## 4. Analitik cədvəllər

**(a) Şəhər × ay gəlir pivotu** — yalnız `completed` (29 881 sifariş),
`out/pivot_city_month.csv`, 5 şəhər (+ `(naməlum)`) × 12 ay:

| Şəhər | 2026-01 | 2026-02 | … | 2026-11 | 2026-12 | CƏMİ |
|---|---|---|---|---|---|---|
| Bakı | 95 350.91 | 89 531.19 | … | 38 241.43 | 45 960.30 | **706 784.88** |
| Sumqayıt | 50 372.63 | 30 543.94 | … | 27 221.82 | 109 430.78 | **701 956.85** |
| Gəncə | 44 928.98 | 32 726.50 | … | 27 031.37 | 45 370.55 | **610 125.74** |
| Lənkəran | 31 113.88 | 28 187.12 | … | 81 428.93 | 29 601.82 | **453 024.99** |
| (naməlum) | 1 986.13 | 67 989.14 | … | 15 613.34 | 1 748.97 | **99 577.55** |
| **CƏMİ** | 223 752.53 | 248 977.89 | … | 189 536.89 | 232 112.42 | **2 571 470.01** |

**(b) 1-ci və 2-ci sifariş arası median: 18.0 gün** (orta 26.07 gün).
2 191 müştərinin 2-dən çox `completed` sifarişi var. Orta medianadan **8 gün böyükdür** —
paylanma sağa çəpdir: bəzi müştərilər aylarla sonra ikinci sifariş edir.

**(c) Ən gəlirli ay:** **2026-09** (321 581.61) · **Ən gəlirli şəhər:** **Bakı** (706 784.88).
İkinci yer Sumqayıt **4 828.03** geridədir — Bakı-nın liderliyi **0.7%**-lik fərqlə
gəlir, yəni "Bakı ən böyük bazardır" deyimi bu datada **zəif** əsaslıdır.

---

## 5. Outlier-ləri saxladım — niyə?

92 sətirdə `amount` lognormal paylanmadan ~500× böyükdür (`amount > 10 000`,
maksimum **190 425.00**). Bunları **silmədim**, yalnız `is_amount_outlier` bayrağı
qoydum və **hər iki rəqəmi** hesabatda verdim:

| | Bütün `completed` | Outlier-siz | Fərq |
|---|---|---|---|
| Gəlir | **2 571 470.01** | **1 463 870.01** | **1 107 600.00 (75.66%)** |

**Əsas:** (1) 92 sətir (0.15%) gəlirin **75.66%**-ni təşkil edir — bu, təsadüfi
səs-küy deyil, **sistemli** və "məbləğ səhvən 500× yazılıb" fərziyyəsini dəstəkləyir;
(2) amma silmək qərarı **biznes qərarıdır**, data mühəndisinin yox: həqiqətən
böyük sifarişlər də ola bilər. Ona görə hər iki cədvəli yazdım
(`pivot_city_month.csv` və `pivot_city_month_no_outliers.csv`) və qərarı rəhbərliyə
açıq saxladım. **Silmək** alternativi rədd edildi, çünki geri qaytarıla bilməzdi;
**heç nə deməmək** alternativi də rədd edildi, çünki 75.66% səhvini gizlədərdi.

Başlıca fərq: outlier-lərlə ən gəlirli ay **2026-09** (321 581.61), outlier-siz
**2026-02** (132 507.89) olur — yəni **qərar hesabatın cavabını dəyişir**.

---

## 6. pandas vs Polars (təmizləmə + 4(a))

Hər ikisi **eyni** qaydaları işlədir (`src/rules.py` ortaq moduldur), Polars
**lazy API** ilə yazılıb (`src/05_polars.py`). 3 ölçmənin ortası:

| | pandas 3.1.2 | Polars 2.2.0 (lazy) |
|---|---|---|
| Müddət (orta, 3 ölçmə) | **0.149 s** | **0.071 s** |
| Ölçmələr | 0.158 / 0.146 / 0.144 | 0.145* / 0.034 / 0.033 |
| Sürət fərqi | — | **2.11× sürətli** |
| Nəticə ölçüsü | 5 × 12 | 5 × 12 |
| Maksimal fərq | — | **0.000000** (`results_equal: true`) |

\* Polars-ın birinci ölçməsi **soyuq işə salmadır** (0.145 s) — sxem, thread pool və
plan qurulması buraya düşür; isti ölçmələr 0.033–0.034 s-dir. İsti ölçmə ilə
müqayisə **~4.5×** fayda verir, amma dürüst rəqəm ortadır: **2.11×**.

Nəticə həm pandas-ın öz nəticəsi ilə, həm də 4(a)-nın `out/pivot_city_month.csv`
faylı ilə tutuşduruldu — hər ikisində maksimal fərq **0.000000**.

`explain(optimized=True)` (`out/polars_explain.txt`) göstərir ki, optimallaşdırıcı
`status == "completed"` filtrini **join-dan əvvəl** `orders` tərəfinə itələyir və
`customers`-i yalnız `customer_id, city` 2 sütununa proyeksiya edir — yəni 4 sütunlu
müştəri cədvəli yaddaşa heç yüklənmir.

**Maraqlı sual — dublikat sətir hesabatı necə dəyişir?** Bir dublikat müştəri sətri
`customers`-də qalsaydı, `validate="many_to_one"` merge **xəta atardı** (bir sifariş
2 müştəriyə uyğun gələrdi). `validate` olmasaydı isə 803 uyğunsuz sifarişin bir hissəsi
səhv şəhərə düşərdi və gəlir **ikiqat** sayılırdı. Yəni dublikatın təsiri "1 sətir"
deyil, **bütöv pivot cədvəlinin pozulmasıdır** — buna görə `customers` təmizliyi
`orders`-dən **əvvəl** gəlir.
