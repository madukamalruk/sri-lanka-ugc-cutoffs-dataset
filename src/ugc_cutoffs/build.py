"""End-to-end reproducible dataset builder for Sri Lanka UGC cut-offs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from ugc_cutoffs.extract import extract_pdf, parse_zscore_token, sha256_file
from ugc_cutoffs.normalize import load_mappings, normalize_course_name, normalize_university, resolve_streams

PARQUET_LONG_SCHEMA = pa.schema(
    [
        ("academic_year", pa.string()),
        ("exam_year", pa.int16()),
        ("syllabus_type", pa.string()),
        ("course_name", pa.string()),
        ("course_name_raw", pa.string()),
        ("university", pa.string()),
        ("university_raw", pa.string()),
        ("course_code", pa.string()),
        ("stream", pa.string()),
        ("district", pa.string()),
        ("cutoff_zscore", pa.float64()),
        ("status", pa.string()),
        ("is_all_island_merit", pa.bool_()),
        ("requires_aptitude_test", pa.bool_()),
        ("source_pdf", pa.string()),
        ("source_page", pa.int16()),
    ]
)


def build_dataset(repo_root: Path) -> dict[str, Any]:
    """Extract, normalize, validate, and write Parquet/CSV/JSONL/wide/per-year outputs."""
    sources_cfg = json.loads((repo_root / "sources.json").read_text(encoding="utf-8"))
    mappings = load_mappings(repo_root / "mappings")

    processed_dir = repo_root / "data" / "processed"
    wide_dir = repo_root / "data" / "wide"
    by_year_dir = repo_root / "data" / "by_year"
    reports_dir = repo_root / "data" / "reports"
    for d in (processed_dir, wide_dir, by_year_dir, reports_dir):
        d.mkdir(parents=True, exist_ok=True)

    long_rows: list[dict[str, Any]] = []
    wide_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []

    for src in sources_cfg["sources"]:
        pdf_path = repo_root / src["raw_path"]
        actual_sha = sha256_file(pdf_path)
        if actual_sha != src["sha256"]:
            raise ValueError(
                f"SHA-256 mismatch for {pdf_path.name}: expected {src['sha256']}, got {actual_sha}"
            )

        cols = extract_pdf(pdf_path, mappings.districts)
        if len(cols) != src["expected_course_columns"]:
            raise ValueError(
                f"{pdf_path.name}: expected {src['expected_course_columns']} columns, got {len(cols)}"
            )

        year_courses_json: list[dict[str, Any]] = []
        nqc_count = 0
        published_count = 0

        for col in cols:
            course_name = normalize_course_name(col.course_raw)
            university = normalize_university(col.university_raw, mappings)
            stream_str, stream_ids = resolve_streams(course_name, mappings)

            district_values: dict[str, float | None] = {}
            col_nqc = 0
            for district, raw_val in zip(col.districts, col.raw_values):
                zval, status = parse_zscore_token(raw_val)
                if status == "NQC":
                    nqc_count += 1
                    col_nqc += 1
                else:
                    published_count += 1
                district_values[district] = zval

                long_rows.append(
                    {
                        "academic_year": src["academic_year"],
                        "exam_year": int(src["exam_year"]),
                        "syllabus_type": src["syllabus_type"],
                        "course_name": course_name,
                        "course_name_raw": col.course_raw,
                        "university": university,
                        "university_raw": col.university_raw,
                        "course_code": None,
                        "stream": stream_str,
                        "district": district,
                        "cutoff_zscore": zval,
                        "status": status,
                        "is_all_island_merit": col.is_all_island_merit,
                        "requires_aptitude_test": col.requires_aptitude_test,
                        "source_pdf": src["filename"],
                        "source_page": int(col.page),
                    }
                )

            wide_row: dict[str, Any] = {
                "academic_year": src["academic_year"],
                "exam_year": int(src["exam_year"]),
                "syllabus_type": src["syllabus_type"],
                "course_name": course_name,
                "university": university,
                "stream": stream_str,
                "is_all_island_merit": col.is_all_island_merit,
                "requires_aptitude_test": col.requires_aptitude_test,
                "nqc_count": col_nqc,
                "source_pdf": src["filename"],
                "source_page": int(col.page),
            }
            for district in mappings.districts:
                wide_row[district] = district_values[district]
            wide_rows.append(wide_row)

            year_courses_json.append(
                {
                    "course_name": course_name,
                    "course_name_raw": col.course_raw,
                    "university": university,
                    "university_raw": col.university_raw,
                    "stream": stream_str,
                    "eligible_streams": stream_ids,
                    "is_all_island_merit": col.is_all_island_merit,
                    "requires_aptitude_test": col.requires_aptitude_test,
                    "source_page": col.page,
                    "cutoffs": district_values,
                }
            )

        year_slug = src["academic_year"].replace("/", "-")
        syl_suffix = "" if src["syllabus_type"] == "combined" else f"-{src['syllabus_type']}"
        by_year_path = by_year_dir / f"cutoffs-{year_slug}{syl_suffix}.json"
        by_year_payload = {
            "academic_year": src["academic_year"],
            "exam_year": src["exam_year"],
            "syllabus_type": src["syllabus_type"],
            "exam_note": src["exam_note"],
            "published_on": src["published_on"],
            "source_pdf": src["filename"],
            "source_sha256": src["sha256"],
            "nqc_meaning": "No Qualified Candidates (represented as null)",
            "districts": mappings.districts,
            "courses": year_courses_json,
        }
        by_year_path.write_text(
            json.dumps(by_year_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )

        summary_rows.append(
            {
                "academic_year": src["academic_year"],
                "syllabus_type": src["syllabus_type"],
                "filename": src["filename"],
                "courses": len(cols),
                "total_cells": len(cols) * len(mappings.districts),
                "published_cells": published_count,
                "nqc_cells": nqc_count,
                "all_island_courses": sum(1 for c in cols if c.is_all_island_merit),
                "aptitude_courses": sum(1 for c in cols if c.requires_aptitude_test),
            }
        )

    # Write long outputs
    df_long = pd.DataFrame(long_rows)
    table_long = pa.Table.from_pandas(df_long, schema=PARQUET_LONG_SCHEMA, preserve_index=False)
    pq.write_table(table_long, processed_dir / "ugc_cutoffs.parquet", compression="zstd")
    df_long.to_csv(
        processed_dir / "ugc_cutoffs.csv",
        index=False,
        na_rep="",
        float_format="%.4f",
        lineterminator="\n",
    )
    with (processed_dir / "ugc_cutoffs.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in long_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Write wide outputs
    df_wide = pd.DataFrame(wide_rows)
    wide_fields = [
        ("academic_year", pa.string()),
        ("exam_year", pa.int16()),
        ("syllabus_type", pa.string()),
        ("course_name", pa.string()),
        ("university", pa.string()),
        ("stream", pa.string()),
        ("is_all_island_merit", pa.bool_()),
        ("requires_aptitude_test", pa.bool_()),
        ("nqc_count", pa.int16()),
        ("source_pdf", pa.string()),
        ("source_page", pa.int16()),
    ] + [(d, pa.float64()) for d in mappings.districts]
    table_wide = pa.Table.from_pandas(
        df_wide, schema=pa.schema(wide_fields), preserve_index=False
    )
    pq.write_table(table_wide, wide_dir / "ugc_cutoffs_wide.parquet", compression="zstd")
    df_wide.to_csv(
        wide_dir / "ugc_cutoffs_wide.csv",
        index=False,
        na_rep="",
        float_format="%.4f",
        lineterminator="\n",
    )

    # Write extraction report
    report_lines = [
        "# Extraction Summary Report",
        "",
        f"- Total source PDFs processed: {len(summary_rows)}",
        f"- Total course-year columns: {sum(r['courses'] for r in summary_rows):,}",
        f"- Total long rows (district-level records): {len(long_rows):,}",
        f"- Total published Z-score cells: {sum(r['published_cells'] for r in summary_rows):,}",
        f"- Total NQC cells (stored as null/NaN): {sum(r['nqc_cells'] for r in summary_rows):,}",
        "",
        "| Academic Year | Syllabus | Source PDF | Courses | Cells | Published | NQC | All-Island (`*`) | Aptitude (`#`) |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in summary_rows:
        report_lines.append(
            f"| {r['academic_year']} | {r['syllabus_type']} | `{r['filename']}` | "
            f"{r['courses']} | {r['total_cells']} | {r['published_cells']} | "
            f"{r['nqc_cells']} | {r['all_island_courses']} | {r['aptitude_courses']} |"
        )
    (reports_dir / "extraction_summary.md").write_text(
        "\n".join(report_lines) + "\n", encoding="utf-8", newline="\n"
    )

    return {
        "sources": len(summary_rows),
        "long_rows": len(long_rows),
        "wide_rows": len(wide_rows),
        "summary": summary_rows,
    }


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    res = build_dataset(root)
    print(
        f"Built dataset: {res['sources']} PDFs, "
        f"{res['wide_rows']} course-year columns, {res['long_rows']} long rows."
    )


if __name__ == "__main__":
    main()
