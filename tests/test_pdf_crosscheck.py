"""Deterministic PDF cross-check and 2025/2026 UniPathLK sanity verification."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import pytest

from ugc_cutoffs.extract import extract_pdf, parse_zscore_token
from ugc_cutoffs.normalize import load_mappings, normalize_course_name, normalize_university

REPO_ROOT = Path(__file__).resolve().parents[1]
UNIPATH_2025_PATH = Path(
    r"C:\Users\maduk\Documents\ClaudeCode\UniPathLK\data\curated\cutoffs-2025-2026.json"
)


def _norm_alnum(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def test_all_pdfs_match_by_year_json_cell_by_cell():
    sources_cfg = json.loads((REPO_ROOT / "sources.json").read_text(encoding="utf-8"))
    mappings = load_mappings(REPO_ROOT / "mappings")

    for src in sources_cfg["sources"]:
        pdf_path = REPO_ROOT / src["raw_path"]
        extracted = extract_pdf(pdf_path, mappings.districts)
        assert len(extracted) == src["expected_course_columns"]

        year_slug = src["academic_year"].replace("/", "-")
        syl_suffix = "" if src["syllabus_type"] == "combined" else f"-{src['syllabus_type']}"
        by_year_path = REPO_ROOT / "data" / "by_year" / f"cutoffs-{year_slug}{syl_suffix}.json"
        by_year = json.loads(by_year_path.read_text(encoding="utf-8"))

        assert len(by_year["courses"]) == len(extracted)
        for col, rec in zip(extracted, by_year["courses"]):
            assert normalize_course_name(col.course_raw) == rec["course_name"]
            assert normalize_university(col.university_raw, mappings) == rec["university"]
            assert col.is_all_island_merit == rec["is_all_island_merit"]
            assert col.requires_aptitude_test == rec["requires_aptitude_test"]
            for d, raw_val in zip(col.districts, col.raw_values):
                expected_z, _ = parse_zscore_token(raw_val)
                assert rec["cutoffs"][d] == expected_z


@pytest.mark.skipif(
    not UNIPATH_2025_PATH.exists(),
    reason="Local UniPathLK curated 2025/2026 reference file not present on this machine.",
)
def test_2025_2026_matches_unipathlk_curated_6500_cells():
    curated = json.loads(UNIPATH_2025_PATH.read_text(encoding="utf-8"))
    by_year = json.loads(
        (REPO_ROOT / "data" / "by_year" / "cutoffs-2025-2026.json").read_text(encoding="utf-8")
    )

    cur_rows = curated["courses"]
    ext_rows = by_year["courses"]
    assert len(ext_rows) == len(cur_rows) == 260
    assert by_year["districts"] == curated["districts"]

    df_long = pd.read_parquet(REPO_ROOT / "data" / "processed" / "ugc_cutoffs.parquet")
    df_25 = df_long[df_long["academic_year"] == "2025/2026"]
    assert len(df_25) == 6500

    for idx, (ext, cur) in enumerate(zip(ext_rows, cur_rows)):
        assert _norm_alnum(ext["course_name"]) == _norm_alnum(cur["course"]), (
            f"Course mismatch at #{idx}: {ext['course_name']} vs {cur['course']}"
        )
        assert _norm_alnum(ext["university"]) == _norm_alnum(cur["university"]), (
            f"University mismatch at #{idx}: {ext['university']} vs {cur['university']}"
        )
        assert ext["is_all_island_merit"] == cur["all_island_merit"]
        assert ext["requires_aptitude_test"] == cur["aptitude_test"]

        for district, cur_int in zip(curated["districts"], cur["minimum_z"]):
            ext_val = ext["cutoffs"][district]
            if cur_int is None:
                assert ext_val is None, f"Expected NQC/None at #{idx} {district}, got {ext_val}"
            else:
                assert ext_val is not None
                assert round(ext_val * 10000) == cur_int, (
                    f"Value mismatch at #{idx} {ext['course_name']} ({district}): "
                    f"{ext_val} vs {cur_int / 10000}"
                )
