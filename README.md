# Sri Lanka UGC University Admission Cut-Offs Dataset (2016/17 – 2025/26)

A clean, reproducible, ML-ready open-source dataset extracted deterministically from official **University Grants Commission (UGC), Sri Lanka** minimum Z-score cut-off PDFs covering **2016/17** and **2018/19 – 2025/26** (including both **New** and **Old** syllabus tables for `2019/2020`).

- **61,050** district-level records (**2,442** course-university-year columns × **25** districts)
- **Zero coerced zeros:** `NQC` (*No Qualified Candidates*) is represented strictly as `null` / `NaN` with an explicit `status = "NQC"` column (never `0.0`)
- **Full lineage & reproducibility:** Official SHA-256-verified raw PDFs in `data/raw/`, unified rotation-aware PyMuPDF extractor, canonical normalization mappings, and `pytest` verification suite

---

## Dataset Coverage (`sources.json`)

| Academic Year | Exam Year | Syllabus Type | Exam Basis | Courses | District Cells | Source PDF |
| :--- | :---: | :--- | :--- | ---: | ---: | :--- |
| `2016/2017` | 2016 | `combined` | G.C.E. (A/L) 2016 | 213 | 5,325 | `COP_2016_2017-ENGLISH.pdf` |
| `2018/2019` | 2018 | `combined` | G.C.E. (A/L) Aug 2018 | 222 | 5,550 | `COP_2018_2019-ENGLISH.pdf` |
| `2019/2020` | 2019 | `new` | G.C.E. (A/L) Aug 2019 — New Syllabus | 228 | 5,700 | `2019_2020-NEW_SYLLABUS_ENGLISH.pdf` |
| `2019/2020` | 2019 | `old` | G.C.E. (A/L) Aug 2019 — Old Syllabus | 228 | 5,700 | `2019_2020-OLD_SYLLABUS_ENGLISH.pdf` |
| `2020/2021` | 2020 | `new` | G.C.E. (A/L) Oct 2020 (after re-scrutiny) — New Syllabus | 247 | 6,175 | `COP_2020_2021-ENGLISH_NEW_SYLLABUS.pdf` |
| `2021/2022` | 2021 | `combined` | G.C.E. (A/L) 2021 (**before re-scrutiny**) | 255 | 6,375 | `COP_2021_2022-ENGLISH.pdf` |
| `2022/2023` | 2022 | `combined` | G.C.E. (A/L) 2022 (after re-scrutiny) | 261 | 6,525 | `COP_2022_2023-ENGLISH_AR_A4.pdf` |
| `2023/2024` | 2023 | `combined` | G.C.E. (A/L) 2023 (after re-scrutiny) | 262 | 6,550 | `COP_2023_2024-ENGLISH_AR_A4.pdf` |
| `2024/2025` | 2024 | `combined` | G.C.E. (A/L) 2024 (after re-scrutiny) | 266 | 6,650 | `COP_2024_2025-ENGLISH_Final.pdf` |
| `2025/2026` | 2025 | `combined` | G.C.E. (A/L) 2025 (after re-scrutiny) | 260 | 6,500 | `COP_2025_2026-ENGLISH_Final.pdf` |

---

## Output Formats

1. **Long / Tidy Normalized Format (Recommended for ML, pandas, Polars, DuckDB):**
   - `data/processed/ugc_cutoffs.parquet` (typed Zstandard-compressed Parquet)
   - `data/processed/ugc_cutoffs.csv` (UTF-8, empty string for `NQC`, 4 decimal places)
   - `data/processed/ugc_cutoffs.jsonl` (newline-delimited JSON)
2. **Wide District-Matrix Format (Quick lookups & pivot analysis):**
   - `data/wide/ugc_cutoffs_wide.parquet`
   - `data/wide/ugc_cutoffs_wide.csv`
3. **Per-Year Curated JSONs:**
   - `data/by_year/cutoffs-YYYY-YYYY[-new|-old].json`

---

## Schema (`data/processed/ugc_cutoffs.parquet`)

| Column | Type | Nullable | Description |
| :--- | :--- | :---: | :--- |
| `academic_year` | `string` | No | Official intake academic year (e.g. `"2025/2026"`). |
| `exam_year` | `int16` | No | G.C.E. (A/L) examination year (e.g. `2025`). |
| `syllabus_type` | `string` | No | `"new"`, `"old"`, or `"combined"` (years without a split PDF). |
| `course_name` | `string` | No | Canonical course title with `*`, `#`, and extra spaces stripped. |
| `course_name_raw` | `string` | No | Exact course header text extracted from the PDF. |
| `university` | `string` | No | Canonical university name (normalizes typos and campus upgrades). |
| `university_raw` | `string` | No | Exact university name printed in the PDF (without outer parentheses). |
| `course_code` | `string` | Yes | Reserved for UGC Uni-Code (`null` when not printed in COP PDFs). |
| `stream` | `string` | Yes | Eligible A/L stream(s) joined by `" \| "` from the 2025/2026 UGC Handbook (`null` for unverified/discontinued historical courses). |
| `district` | `string` | No | Canonical Title Case district name (all 25 Sri Lankan districts). |
| `cutoff_zscore` | `float64` | **Yes** | Minimum Z-score (4 decimal places). Strictly `null`/`NaN` when `status == "NQC"`. |
| `status` | `string` | No | `"PUBLISHED"` or `"NQC"` (*No Qualified Candidates*). |
| `is_all_island_merit` | `bool` | No | `true` if marked `*` in PDF (*Selection 100% on an all Island Merit Basis*). |
| `requires_aptitude_test` | `bool` | No | `true` if marked `#` in PDF (*Practical / Aptitude Test conducted*). |
| `source_pdf` | `string` | No | Source PDF filename under `data/raw/`. |
| `source_page` | `int16` | No | 1-indexed page number in `source_pdf`. |

---

## Quick Usage (Python / pandas)

```python
import pandas as pd

df = pd.read_parquet("data/processed/ugc_cutoffs.parquet")

# Filter published Medicine cut-offs across years (excluding NQC safely)
med = df[
    (df["course_name"] == "MEDICINE")
    & (df["district"] == "Colombo")
    & (df["status"] == "PUBLISHED")
]
print(med[["academic_year", "university", "cutoff_zscore"]].sort_values("academic_year"))
```

### Query with DuckDB

```sql
SELECT academic_year, university, cutoff_zscore
FROM 'data/processed/ugc_cutoffs.parquet'
WHERE course_name = 'ENGINEERING'
  AND district = 'Gampaha'
  AND status = 'PUBLISHED'
ORDER BY academic_year, cutoff_zscore DESC;
```

---

## Known Caveats & Methodology Notes for ML Researchers

1. **Missing Years & Syllabus Splits:**
   - `2017/2018` is not present in this collection.
   - `2020/2021` includes only the **New Syllabus** PDF (`Old Syllabus` was not available in the source archive).
   - `2011/2012` (`2011 2012 New syllabus.pdf`) and a ~2015/2016 scanned image PDF (`english.pdf`) were intentionally excluded from v1 because the 2011/12 table omits per-university columns for many courses and uses space-separated decimals, while `english.pdf` contains zero embedded text. Byte-identical duplicates of 2018/19 were also deduplicated (all recorded in `sources.json`).
2. **Pre- vs Post-Re-scrutiny (`2021/2022`):**
   - The official `COP_2021_2022-ENGLISH.pdf` header explicitly states **"(before re-scrutiny)"**, whereas `2020/2021` and `2022/2023 – 2025/2026` explicitly state **"(after re-scrutiny)"**.
3. **2023/2024 Food Business Management Notice (Pages 1–2 vs Page 9):**
   - `COP_2023_2024-ENGLISH_AR_A4.pdf` prepends a UGC Notice on Page 1 explaining that *Food Business Management* (Sabaragamuwa University, Uni-Code 107) was split into `[Biological / Physical Science Stream]` and `[Commerce Stream]`, followed by a standalone image table on Page 2. Both split columns already appear identically in the vector text table on Page 9, so Pages 1–2 are skipped to prevent duplicate records.
4. **All-Island Merit (`*`) District Values:**
   - Even when `is_all_island_merit` is `true` (e.g. `ARTS`, `LAW`), UGC cut-off tables still display district-level values corresponding to the lowest Z-score of admitted candidates from each district (or `NQC` if none were admitted from that district). Thus district cells for `*` courses are not necessarily identical.
5. **Stream Mapping (`stream`):**
   - Stream eligibility is mapped deterministically from the 2025/2026 UGC Student Handbook (`mappings/courses.json`). Historical, discontinued, or pre-split courses (e.g. pre-2023/24 unsplit `FOOD BUSINESS MANAGEMENT` or `MANAGEMENT AND INFORMATION TECHNOLOGY (MIT)`) are kept as `null` rather than guessed.
6. **University Normalization & PDF Typos:**
   - UGC PDFs occasionally contain typographical errors (e.g. `"University of Colomobo"` in 2016/17, `"University of Jayewardenepura"` without `"Sri"`, `"University of Sabaragamuwa"`). Canonical names are normalized in `university` (`mappings/universities.json`) while `university_raw` always preserves the exact printed text.

---

## Reproducing & Testing Locally

```powershell
# Using the configured virtual environment
D:\mcp\venvs\ugc-cutoffs\Scripts\python.exe -m ugc_cutoffs.build
D:\mcp\venvs\ugc-cutoffs\Scripts\python.exe -m pytest -v
```

---

## License & Attribution

- **Code, mappings, schemas, and tests:** [MIT License](LICENSE).
- **Source Data Attribution:** All underlying cut-off tables are official publications of the **University Grants Commission (UGC), Sri Lanka** (<https://www.ugc.ac.lk/>). See `LICENSE` and `sources.json` for full provenance and SHA-256 verification metadata.
