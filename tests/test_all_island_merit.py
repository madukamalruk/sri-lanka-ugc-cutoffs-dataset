"""Flag consistency tests for all-island merit (*) and aptitude test (#) markers."""

from __future__ import annotations

import pandas as pd
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_flag_consistency_and_marker_stripping():
    df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "ugc_cutoffs.parquet")

    # Canonical course_name must never retain raw * or # markers.
    assert not df["course_name"].str.contains(r"[*#]", regex=True).any()

    # Flags must match raw PDF header markers 1-to-1.
    assert (df["is_all_island_merit"] == df["course_name_raw"].str.contains("*", regex=False)).all()
    assert (df["requires_aptitude_test"] == df["course_name_raw"].str.contains("#", regex=False)).all()

    # Flags must be constant across all 25 districts of each course column.
    group_cols = ["academic_year", "syllabus_type", "source_page", "course_name_raw", "university_raw"]
    assert (df.groupby(group_cols)["is_all_island_merit"].nunique() == 1).all()
    assert (df.groupby(group_cols)["requires_aptitude_test"].nunique() == 1).all()


def test_known_flag_courses():
    df = pd.read_parquet(REPO_ROOT / "data" / "processed" / "ugc_cutoffs.parquet")

    for course in ("ARTS", "ISLAMIC STUDIES", "ARABIC LANGUAGE", "COMMUNICATION STUDIES"):
        sub = df[df["course_name"] == course]
        assert not sub.empty, f"Expected course {course} to exist"
        assert sub["is_all_island_merit"].all(), f"Expected {course} to always carry * flag"

    for course in ("MEDICINE", "ENGINEERING", "LAW"):
        sub = df[df["course_name"] == course]
        assert not sub.empty, f"Expected course {course} to exist"
        assert not sub["is_all_island_merit"].any(), f"Expected {course} not to carry * flag"

    for course in ("ARCHITECTURE", "DESIGN", "MUSIC", "DANCE", "DRAMA & THEATRE"):
        sub = df[df["course_name"] == course]
        assert not sub.empty, f"Expected course {course} to exist"
        assert sub["requires_aptitude_test"].all(), f"Expected {course} to always carry # flag"
