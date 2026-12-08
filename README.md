<div align="center">

# Sri Lanka UGC University Admission Cut-Offs Dataset (2016/17 – 2025/26)

**A clean, reproducible, ML-ready open-source dataset of minimum Z-score cut-offs published by the University Grants Commission (UGC), Sri Lanka.**

[![License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![Records: 61,050](https://img.shields.io/badge/Records-61%2C050-059669.svg)](#dataset-at-a-glance)
[![Formats: Parquet | CSV | JSONL](https://img.shields.io/badge/Formats-Parquet%20%7C%20CSV%20%7C%20JSONL-6366F1.svg)](#available-formats)
[![Tests: 7/7 Passing](https://img.shields.io/badge/Validation-7%2F7%20Pytest%20Passing-16A34A.svg)](#reproducibility--validation)

[Dataset At-a-Glance](#dataset-at-a-glance) • [Coverage](#academic-year-coverage) • [Schema](#schema-reference) • [Quickstart](#quickstart-examples) • [Methodology](#methodology--data-integrity) • [Caveats](#known-caveats--exclusions) • [Citation](#citation)

</div>

---

## Overview

Every year, the **University Grants Commission (UGC) of Sri Lanka** publishes official minimum Z-score cut-off tables across all 25 administrative districts for undergraduate admissions based on G.C.E. (Advanced Level) results. Historically, these tables are distributed only as multi-page, rotated A3/A4 vector PDFs with changing layouts, occasional university name typos, and syllabus splits (`New` vs `Old`).

This repository provides a **deterministic, SHA-256-verified extraction pipeline** and **analysis-ready dataset** spanning **10 official UGC PDFs** (`2016/17` and `2018/19 – 2025/26`, including both `New` and `Old` syllabus intakes for `2019/2020`).

### Why this dataset is ML-ready
- **Zero coerced zeros for `NQC`:** Cells marked `NQC` (*No Qualified Candidates*) are strictly stored as `null` / `NaN` alongside an explicit `status = "NQC"` flag — never `0.0`, preventing distortion of distributions, regressions, and district medians.
- **Full raw + canonical lineage:** Every record retains both raw PDF header strings (`course_name_raw`, `university_raw`) and normalized canonical names (`course_name`, `university`), plus `source_pdf` and `source_page`.
- **Stream & selection-rule metadata:** Includes boolean flags for **100% all-island merit** (`*`) and **aptitude/practical test** (`#`) courses, plus verified A/L stream eligibility (`stream`) mapped conservatively from the 2025/2026 UGC Student Handbook (**96.0%** coverage; unverified historical courses remain `null`).
- **Bit-exact cross-checking:** All 10 source PDFs are bundled in `data/raw/` with SHA-256 verification in [`sources.json`](sources.json), and `2025/2026` is cell-by-cell verified across all **6,500** cells against an independent curated reference.

---

## Dataset At-a-Glance

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Total District-Level Records** | **61,050** | `2,442` course-university-year columns × `25` districts |
| **Published Z-Score Cells** | **49,280** (`80.7%`) | Exact 4-decimal float (`status == "PUBLISHED"`) |
| **NQC Cells** | **11,770** (`19.3%`) | Strictly `null` / `NaN` (`status == "NQC"`) |
| **Z-Score Range (`PUBLISHED`)** | **`-1.1132` to `3.3105`** | Median: **`1.2593`** |
| **Unique Courses** | **165** canonical (`176` raw) | Includes stream-split variants where UGC splits columns |
| **Unique Universities / Institutes** | **22** canonical (`30` raw) | Normalizes typos & campus upgrades (`mappings/universities.json`) |
| **A/L Stream Coverage** | **58,625 / 61,050** (`96.0%`) | `2,425` historical/unsplit rows intentionally left `null` |

### Sample Records (`data/processed/ugc_cutoffs.parquet`)

| `academic_year` | `syllabus_type` | `course_name` | `university` | `district` | `cutoff_zscore` | `status` |
| :--- | :--- | :--- | :--- | :--- | ---: | :--- |
| `2019/2020` | `new` | `MEDICINE` | `University of Colombo` | `Colombo` | `2.4546` | `PUBLISHED` |
| `2019/2020` | `new` | `MEDICINE` | `University of Colombo` | `Mannar` | `null` | `NQC` |
| `2019/2020` | `old` | `MEDICINE` | `University of Colombo` | `Colombo` | `2.1010` | `PUBLISHED` |
| `2019/2020` | `old` | `MEDICINE` | `University of Colombo` | `Mannar` | `null` | `NQC` |
| `2025/2026` | `combined` | `MEDICINE` | `University of Colombo` | `Colombo` | `2.2721` | `PUBLISHED` |
| `2025/2026` | `combined` | `MEDICINE` | `University of Colombo` | `Mannar` | `null` | `NQC` |

---

## Academic Year Coverage

Full provenance, byte counts, and SHA-256 digests are recorded in [`sources.json`](sources.json) and summarized in [`data/reports/extraction_summary.md`](data/reports/extraction_summary.md).

| Academic Year | Exam Year | Syllabus | Official Exam Basis | Courses | Total Cells | Published | NQC | `*` Courses | `#` Courses | Source PDF |
| :--- | :---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `2016/2017` | 2016 | `combined` | G.C.E. (A/L) 2016 | 213 | 5,325 | 4,179 | 1,146 | 18 | 32 | `COP_2016_2017-ENGLISH.pdf` |
| `2018/2019` | 2018 | `combined` | G.C.E. (A/L) Aug 2018 | 222 | 5,550 | 4,382 | 1,168 | 19 | 34 | `COP_2018_2019-ENGLISH.pdf` |
| `2019/2020` | 2019 | `new` | G.C.E. (A/L) Aug 2019 — New Syllabus | 228 | 5,700 | 4,270 | 1,430 | 19 | 35 | `2019_2020-NEW_SYLLABUS_ENGLISH.pdf` |
| `2019/2020` | 2019 | `old` | G.C.E. (A/L) Aug 2019 — Old Syllabus | 228 | 5,700 | 4,006 | 1,694 | 19 | 35 | `2019_2020-OLD_SYLLABUS_ENGLISH.pdf` |
| `2020/2021` | 2020 | `new` | G.C.E. (A/L) Oct 2020 (after re-scrutiny) — New | 247 | 6,175 | 5,006 | 1,169 | 21 | 38 | `COP_2020_2021-ENGLISH_NEW_SYLLABUS.pdf` |
| `2021/2022` | 2021 | `combined` | G.C.E. (A/L) 2021 (**before re-scrutiny**) | 255 | 6,375 | 5,368 | 1,007 | 21 | 39 | `COP_2021_2022-ENGLISH.pdf` |
| `2022/2023` | 2022 | `combined` | G.C.E. (A/L) 2022 (after re-scrutiny) | 261 | 6,525 | 5,509 | 1,016 | 22 | 41 | `COP_2022_2023-ENGLISH_AR_A4.pdf` |
| `2023/2024` | 2023 | `combined` | G.C.E. (A/L) 2023 (after re-scrutiny) | 262 | 6,550 | 5,503 | 1,047 | 22 | 24 | `COP_2023_2024-ENGLISH_AR_A4.pdf` |
| `2024/2025` | 2024 | `combined` | G.C.E. (A/L) 2024 (after re-scrutiny) | 266 | 6,650 | 5,583 | 1,067 | 23 | 24 | `COP_2024_2025-ENGLISH_Final.pdf` |
| `2025/2026` | 2025 | `combined` | G.C.E. (A/L) 2025 (after re-scrutiny) | 260 | 6,500 | 5,474 | 1,026 | 23 | 24 | `COP_2025_2026-ENGLISH_Final.pdf` |

---

## Repository Layout & Available Formats

```text
sri-lanka-ugc-cutoffs-dataset/
├── README.md                          # Dataset card, schema, usage, and caveats
├── LICENSE                            # MIT License (code) + UGC Sri Lanka data attribution
├── sources.json                       # SHA-256 provenance, excluded files, and gaps
├── pyproject.toml                     # Package & pytest configuration
├── data/
│   ├── raw/                           # 10 official UGC PDFs (~4.15 MB total)
│   ├── processed/                     # Long / tidy ML-ready tables:
│   │   ├── ugc_cutoffs.parquet        #   Zstd-compressed typed Parquet (172 KB)
│   │   ├── ugc_cutoffs.csv            #   UTF-8 CSV (13.4 MB)
│   │   └── ugc_cutoffs.jsonl          #   Newline-delimited JSON (31.1 MB)
│   ├── wide/                          # Wide 25-district matrix tables:
│   │   ├── ugc_cutoffs_wide.parquet   #   Zstd-compressed typed Parquet (293 KB)
│   │   └── ugc_cutoffs_wide.csv       #   UTF-8 CSV (705 KB)
│   ├── by_year/                       # Per-year structured JSONs (10 files)
│   └── reports/
│       └── extraction_summary.md      # Deterministic build & NQC/flag breakdown
├── mappings/
│   ├── districts.json                 # Canonical 25 districts in official UGC order
│   ├── universities.json              # Raw-to-canonical university normalization rules
│   └── courses.json                   # Verified UGC Handbook 2025/26 stream mappings
├── src/ugc_cutoffs/
│   ├── extract.py                     # Unified rotation-aware PyMuPDF table parser
│   ├── normalize.py                   # Deterministic normalization & stream resolver
│   └── build.py                       # Reproducible end-to-end dataset builder
└── tests/
    ├── test_schema_integrity.py       # Hashes, dtypes, NQC null-safety, 25 districts/course
    ├── test_all_island_merit.py       # * and # flag consistency invariants
    └── test_pdf_crosscheck.py         # PDF cell-by-cell & 2025/26 curated cross-check
```

### Available Formats

| Format | Path | Rows | Best For |
| :--- | :--- | ---: | :--- |
| **Long Parquet** | `data/processed/ugc_cutoffs.parquet` | 61,050 | pandas, Polars, DuckDB, PyTorch/scikit-learn pipelines |
| **Long CSV** | `data/processed/ugc_cutoffs.csv` | 61,050 | Excel, R, quick inspection (`""` for `NQC`, 4-decimal floats) |
| **Long JSONL** | `data/processed/ugc_cutoffs.jsonl` | 61,050 | Streaming pipelines, LLM/RAG indexing |
| **Wide Parquet / CSV** | `data/wide/ugc_cutoffs_wide.*` | 2,442 | District-by-district matrix lookups & heatmaps |
| **Per-Year JSON** | `data/by_year/cutoffs-*.json` | 10 files | Web apps, REST/static APIs, single-year snapshots |

---

## Schema Reference

### 1. Long Format (`data/processed/ugc_cutoffs.parquet`)

| Column | Arrow / Parquet Type | Nullable | Description |
| :--- | :--- | :---: | :--- |
| `academic_year` | `string` | No | Official UGC intake year (e.g. `"2025/2026"`). |
| `exam_year` | `int16` | No | G.C.E. (A/L) examination year (e.g. `2025`). |
| `syllabus_type` | `string` | No | `"new"`, `"old"`, or `"combined"` (for years without a syllabus split). |
| `course_name` | `string` | No | Canonical course title (`*`, `#`, and redundant whitespace stripped). |
| `course_name_raw` | `string` | No | Exact raw course header text extracted from the PDF. |
| `university` | `string` | No | Canonical university name (normalizes typos and campus transitions). |
| `university_raw` | `string` | No | Exact raw university string printed in the PDF (without outer parentheses). |
| `course_code` | `string` | Yes | Reserved for UGC Uni-Code (`null` when not printed in COP PDFs). |
| `stream` | `string` | Yes | Eligible A/L stream(s) joined by `" \| "` from the 2025/26 UGC Handbook (`null` when unverified). |
| `district` | `string` | No | Canonical Title Case Sri Lankan district (`"Colombo"` … `"Ratnapura"`, 25 total). |
| `cutoff_zscore` | `double` (`float64`) | **Yes** | Minimum Z-score (4 decimal places). Strictly `null`/`NaN` when `status == "NQC"`. |
| `status` | `string` | No | `"PUBLISHED"` (valid Z-score) or `"NQC"` (*No Qualified Candidates*). |
| `is_all_island_merit` | `bool` | No | `true` if marked `*` (*Selection 100% on an all Island Merit Basis*). |
| `requires_aptitude_test` | `bool` | No | `true` if marked `#` (*Subject-oriented Practical / Aptitude Test conducted*). |
| `source_pdf` | `string` | No | Source PDF filename under `data/raw/`. |
| `source_page` | `int16` | No | 1-indexed page number in `source_pdf`. |

### 2. Wide Format (`data/wide/ugc_cutoffs_wide.parquet`)

Contains one row per `(academic_year, syllabus_type, course_name, university)` column with metadata (`academic_year`, `exam_year`, `syllabus_type`, `course_name`, `university`, `stream`, `is_all_island_merit`, `requires_aptitude_test`, `nqc_count`, `source_pdf`, `source_page`) followed by 25 nullable `float64` district columns (`Colombo` through `Ratnapura`).

---

## Quickstart Examples

### Python (`pandas`)

```python
import pandas as pd

# Load locally or directly from GitHub raw URL
df = pd.read_parquet("data/processed/ugc_cutoffs.parquet")

# 1. Compare Colombo Medicine Z-score trend (excluding NQC safely)
med = df[
    (df["course_name"] == "MEDICINE")
    & (df["district"] == "Colombo")
    & (df["status"] == "PUBLISHED")
]
print(med.pivot(index=["academic_year", "syllabus_type"], columns="university", values="cutoff_zscore"))

# 2. Measure NQC rate by district in 2025/2026
nqc_2025 = (
    df[df["academic_year"] == "2025/2026"]
    .assign(is_nqc=lambda d: d["status"].eq("NQC"))
    .groupby("district")["is_nqc"]
    .mean()
    .sort_values(ascending=False)
)
print(nqc_2025.head(10))
```

### Python (`polars`)

```python
import polars as pl

q = (
    pl.scan_parquet("data/processed/ugc_cutoffs.parquet")
    .filter(
        (pl.col("course_name") == "ENGINEERING")
        & (pl.col("status") == "PUBLISHED")
        & (pl.col("district").is_in(["Colombo", "Kandy", "Galle", "Jaffna"]))
    )
    .select(["academic_year", "syllabus_type", "university", "district", "cutoff_zscore"])
)
print(q.collect())
```

### SQL (`duckdb`)

```sql
SELECT
    academic_year,
    syllabus_type,
    university,
    ROUND(AVG(cutoff_zscore), 4) AS mean_published_z,
    SUM(CASE WHEN status = 'NQC' THEN 1 ELSE 0 END) AS nqc_districts
FROM 'data/processed/ugc_cutoffs.parquet'
WHERE course_name = 'COMPUTER SCIENCE'
GROUP BY academic_year, syllabus_type, university
ORDER BY academic_year DESC, mean_published_z DESC;
```

---

## Methodology & Data Integrity

1. **Unified Rotation-Aware PDF Extraction (`extract.py`):**
   - UGC PDFs span multiple layout generations: A3 landscape with `rotation=90` (`2016/17 – 2021/22`), scaled A4 landscape with `rotation=90` (`2022/23`), and native A3 landscape with `rotation=0` (`2023/24 – 2025/26`).
   - All coordinates and text line vectors are transformed into display space via `page.rotation_matrix`, scaled dynamically by page width.
   - Instead of relying on fragile header-gap heuristics (which fail on tightly wrapped 3-line headers), columns are anchored directly by clustering the 25 vertical value tokens (`x`-centers) and assigning header lines via balanced-parenthesis parsing from the trailing `(University)` group.
2. **University & Course Normalization (`normalize.py`):**
   - Fixes typographical errors printed in official PDFs (e.g. `"University of Colomobo"` in 2016/17, `"University of Jayewardenepura"` without `"Sri"`, `"University of Sabaragamuwa"`, redundant whitespace).
   - Unifies institutional transitions (e.g. `"University of Jaffna - Vavuniya Campus"` → `"University of Vavuniya, Sri Lanka"`; `"Gampaha Wickramaarachchi Ayurveda Institute"` → `"Gampaha Wickramarachchi University of Indigenous Medicine, Sri Lanka"`) while always preserving `university_raw`.
   - Stream eligibility (`stream`) is derived strictly from the 2025/2026 UGC Student Handbook (`mappings/courses.json`) with verified typographic aliases only.

---

## Reproducibility & Validation

Rebuilding the entire dataset from `data/raw/` and running the full test suite takes under 15 seconds:

```powershell
# 1. Create virtual environment & install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Deterministically rebuild all Parquet/CSV/JSONL/JSON outputs from data/raw/
.\.venv\Scripts\python.exe -m ugc_cutoffs.build

# 3. Run validation suite
.\.venv\Scripts\pytest.exe -v
```

### What `pytest` Verifies
- `tests/test_schema_integrity.py` — Verifies SHA-256 hashes of all 10 raw PDFs, exact `61,050` row count, strict `null`/`NaN` invariant for all `NQC` cells, realistic numeric bounds, exact 25 unique districts per course column, and exact long-vs-wide parity.
- `tests/test_all_island_merit.py` — Verifies 1-to-1 marker fidelity (`*`, `#`), clean stripping from `course_name`, and per-course consistency across districts.
- `tests/test_pdf_crosscheck.py` — Re-extracts all 10 PDFs cell-by-cell against `data/by_year/*.json` and cross-checks all **6,500** cells and flags of `2025/2026` against an independent curated dataset (runs automatically when the local reference file is available).

---

## Known Caveats & Exclusions

1. **Missing Years & Syllabus Splits:**
   - `2017/2018` is not present in this collection.
   - `2020/2021` includes **New Syllabus** only (Old Syllabus PDF was not available in the source archive).
2. **Intentionally Excluded Source Files (Documented in `sources.json`):**
   - `2011 2012 New syllabus.pdf` — Older 4-page layout that omits per-university columns for several courses and uses space-separated decimals (e.g. `2 1777`).
   - `english.pdf` (~2015/2016) — Scanned raster-image PDF with zero embedded text layer (excluded to keep v1 100% deterministic without OCR errors).
   - `COP_2018_2019-ENGLISH (1).pdf` and `2040_Cut-off points ...-2018-2019.pdf` — Byte-for-byte SHA-256 duplicates of `COP_2018_2019-ENGLISH.pdf`.
3. **2021/2022 Re-Scrutiny Caveat:**
   - `COP_2021_2022-ENGLISH.pdf` explicitly states **"(before re-scrutiny)"**, whereas `2020/2021` and `2022/2023 – 2025/2026` explicitly state **"(after re-scrutiny)"**.
4. **2023/2024 Food Business Management Notice (Pages 1–2 vs Page 9):**
   - `COP_2023_2024-ENGLISH_AR_A4.pdf` prepends a UGC Notice (Page 1) and an image-only table (Page 2) for *Food Business Management* (Sabaragamuwa University, Uni-Code `107`) split into `[Biological / Physical Science Stream]` and `[Commerce Stream]`. Both split columns already appear identically in vector text on Page 9, so Pages 1–2 are skipped to prevent duplicate rows.
5. **All-Island Merit (`*`) District Values:**
   - Courses marked `*` (*Selection 100% on an all Island Merit Basis*, e.g. `ARTS`, `COMMUNICATION STUDIES`) still show differing district-level values in UGC tables because each cell reflects the lowest Z-score of admitted candidates from that district (or `NQC` if no candidate from that district gained admission).

---

## Citation

If you use this dataset in academic research, benchmarks, or educational tools, please cite both the repository and the official UGC Sri Lanka publications:

```bibtex
@dataset{sri_lanka_ugc_cutoffs_2026,
  author       = {Malruk, Geeganage Maduka},
  title        = {Sri Lanka UGC University Admission Cut-Offs Dataset (2016/17--2025/26)},
  year         = {2026},
  publisher    = {GitHub},
  url          = {https://github.com/madukamalruk/sri-lanka-ugc-cutoffs-dataset},
  note         = {Extracted deterministically from official University Grants Commission (UGC) Sri Lanka cut-off Z-score PDFs}
}
```

---

## License & Attribution

- **Code, mappings, schemas, and tests:** Licensed under the [MIT License](LICENSE).
- **Source Data Attribution:** All underlying cut-off tables and PDFs in `data/raw/` are official publications of the **University Grants Commission (UGC), Sri Lanka** (<https://www.ugc.ac.lk/>). Original documents remain subject to UGC Sri Lanka copyright; extracted numerical tables are compiled and redistributed for academic, educational, and open research purposes with full attribution in [`LICENSE`](LICENSE) and [`sources.json`](sources.json).
