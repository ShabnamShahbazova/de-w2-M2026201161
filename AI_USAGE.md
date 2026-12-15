# AI istifadəsi — Həftə 2

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

## Harada istifadə olundu

| Harada | Nə üçün |
|---|---|
| `src/rules.py` strukturu | təmizləmə qaydalarını pandas və Polars üçün **bir yerdə** saxlamaq |
| `src/05_polars.py` ilə pandas boru xəttinin eyniləşdirilməsi | iki implementasiyanın eyni nəticə verdiyini yoxlamaq |
| `src/capture.py` | real icra çıxışını ekran görüntüsünə çevirmək |
| hesabat mətninin redaktəsi | öz rəqəmlərimi düzgün cümləyə çevirmək |

## Prinsiplər

* **Rəqəmlər AI-dan gəlmir.** Hesabatdakı hər ədəd `out/*.json` faylındadır və
  boru xətti yenidən işə salındıqda dəyişir.
* **Qaydalar mənim qərarımdır.** Hansı sətrin silinməsi / saxlanması
  `DECISIONS.md`-də əsaslandırılıb; AI yalnız bunu kodlaşdırmağa kömək etdi.
* **Yoxlanılıb:** pandas və Polars nəticələri `assert` ilə tutuşdurulur —
  uyğunsuzluq olsa skript **dayanır** (`results_equal: true`, maksimal fərq 0.000000).

## Ekran görüntüləri

`screenshots/*.png` — `src/capture.py` əmrləri **həqiqətən** PowerShell-də icra edir,
`whoami` və `date` nəticələrini banner-ə yazır, sonra çıxışı Pillow ilə terminal
görünüşlü şəklə çevirir. Məzmun uydurma deyil; hər addımın mətn versiyası həmin
qovluqda `*.log` kimi saxlanılır.

## Təkrar yoxlama

```powershell
python src/gen_w2.py 2026201161
python src/01_profile.py
python src/02_clean.py      # cleaning_log.csv + out/quality_dimensions.csv
python src/03_join.py
python src/04_analytics.py
python src/05_polars.py
```
