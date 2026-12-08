"""Schema, integrity, and NQC/null-safety validation tests for the generated dataset."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from ugc_cutoffs.extract import sha256_file

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_raw_pdf_hashes_match_sources():
    sources_cfg = json.loads((REPO_ROOT / "sources.json").read_text(encoding="utf-8"))
    for src in sources_cfg["sources"]:
        pdf_path = REPO_ROOT / src["raw_path"]
        assert pdf_path.exists(), f"Missing raw PDF: {pdf_path}"
        assert sha256_file(pdf_path) == src["sha256"], f"SHA-256 mismatch: {src['filename']}"


def test_long_parquet_and_csv_integrity():
    parquet_path = REPO_ROOT / "data" / "processed" / "ugc_cutoffs.parquet"
    csv_path = REPO_ROOT / "data" / "processed" / "ugc_cutoffs.csv"
    assert parquet_path.exists()
    assert csv_path.exists()

    table = pq.read_table(parquet_path)
    df = table.to_pandas()
    df_csv = pd.read_csv(csv_path, keep_default_na=True)

    assert len(df) == len(df_csv) == 61050
    expected_cols = [
        "academic_year",
        "exam_year",
        "syllabus_type",
        "course_name",
        "course_name_raw",
        "university",
        "university_raw",
        "course_code",
        "stream",
        "district",
        "cutoff_zscore",
        "status",
        "is_all_island_merit",
        "requires_aptitude_test",
        "source_pdf",
        "source_page",
    ]
    assert list(df.columns) == expected_cols

    required_non_null = [
        "academic_year",
        "exam_year",
        "syllabus_type",
        "course_name",
        "course_name_raw",
        "university",
        "university_raw",
        "district",
        "status",
        "is_all_island_merit",
        "requires_aptitude_test",
        "source_pdf",
        "source_page",
    ]
    for col in required_non_null:
        assert df[col].isna().sum() == 0, f"Unexpected nulls in required column {col}"

    assert set(df["syllabus_type"].unique()) == {"new", "old", "combined"}
    assert set(df["status"].unique()) == {"PUBLISHED", "NQC"}

    # Crucial ML guardrail: NQC must strictly have null/NaN cutoff_zscore (never 0.0).
    nqc_mask = df["status"] == "NQC"
    pub_mask = df["status"] == "PUBLISHED"
    assert df.loc[nqc_mask, "cutoff_zscore"].isna().all()
    assert df.loc[pub_mask, "cutoff_zscore"].notna().all()
    assert (df.loc[pub_mask, "cutoff_zscore"] >= -4.0).all()
    assert (df.loc[pub_mask, "cutoff_zscore"] <= 5.0).all()

    # Check CSV preserves NaNs for NQC as well.
    assert df_csv.loc[df_csv["status"] == "NQC", "cutoff_zscore"].isna().all()
    assert df_csv.loc[df_csv["status"] == "PUBLISHED", "cutoff_zscore"].notna().all()

    # Every course column must have exactly 25 unique districts.
    districts = json.loads((REPO_ROOT / "mappings" / "districts.json").read_text(encoding="utf-8"))[
        "districts"
    ]
    assert set(df["district"].unique()) == set(districts)
    group_cols = ["academic_year", "syllabus_type", "source_page", "course_name_raw", "university_raw"]
    counts = df.groupby(group_cols, dropna=False)["district"].nunique()
    assert (counts == 25).all(), "Every course column must have exactly 25 unique districts"
    sizes = df.groupby(group_cols, dropna=False).size()
    assert (sizes == 25).all(), "No duplicate district rows allowed per course column"


def test_wide_matches_long_row_counts():
    df_long = pd.read_parquet(REPO_ROOT / "data" / "processed" / "ugc_cutoffs.parquet")
    df_wide = pd.read_parquet(REPO_ROOT / "data" / "wide" / "ugc_cutoffs_wide.parquet")
    districts = json.loads((REPO_ROOT / "mappings" / "districts.json").read_text(encoding="utf-8"))[
        "districts"
    ]

    assert len(df_wide) * 25 == len(df_long)
    wide_nqc = df_wide[districts].isna().sum(axis=1)
    assert (wide_nqc == df_wide["nqc_count"]).all()
    assert int(wide_nqc.sum()) == int((df_long["status"] == "NQC").sum())
