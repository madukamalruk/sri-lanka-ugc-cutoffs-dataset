"""Unified rotation-aware PyMuPDF extractor for official UGC cut-off PDFs."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pymupdf

VALUE_RE = re.compile(r"^(-?\d*\.\d{4}|NQC)$")


@dataclass(frozen=True)
class ExtractedColumn:
    """One course-university column extracted from a single UGC PDF page."""

    page: int
    course_raw: str
    university_raw: str
    is_all_island_merit: bool
    requires_aptitude_test: bool
    districts: tuple[str, ...]
    raw_values: tuple[str, ...]


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest for a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_header_lines(lines: list[str]) -> tuple[str, str, bool, bool]:
    """Split vertical column header lines into (course_raw, university_raw, *, #)."""
    if not lines:
        raise ValueError("Empty header lines")
    full = " ".join(lines)
    all_island = "*" in full
    aptitude = "#" in full

    idx = len(lines) - 1
    if not lines[idx].rstrip().endswith(")"):
        raise ValueError(f"Header does not end with '(University)': {lines!r}")

    depth = 0
    uni_start = idx
    found = False
    for i in range(idx, -1, -1):
        seg = lines[i]
        depth += seg.count(")") - seg.count("(")
        if depth <= 0 and seg.lstrip().startswith("("):
            uni_start = i
            found = True
            break
    if not found:
        raise ValueError(f"Unbalanced parentheses in university header: {lines!r}")

    course_raw = re.sub(r"\s+", " ", " ".join(lines[:uni_start])).strip()
    uni_raw = re.sub(r"\s+", " ", " ".join(lines[uni_start:])).strip()
    if uni_raw.startswith("(") and uni_raw.endswith(")"):
        uni_raw = uni_raw[1:-1].strip()
    if not course_raw or not uni_raw:
        raise ValueError(f"Missing course or university after split: {lines!r}")
    return course_raw, uni_raw, all_island, aptitude


def parse_zscore_token(token: str) -> tuple[Optional[float], str]:
    """Convert raw PDF cell token into (nullable float, status)."""
    if token == "NQC":
        return None, "NQC"
    if not VALUE_RE.match(token):
        raise ValueError(f"Invalid Z-score token: {token!r}")
    return round(float(token), 4), "PUBLISHED"


def _find_district_rows(
    words: list[tuple[float, float, float, float, str]],
    dist_left: float,
    canon_upper: dict[str, str],
) -> list[tuple[float, str]]:
    """Cluster left-margin words into the 25 canonical district rows."""
    rows: list[tuple[float, list[tuple[float, str]]]] = []
    for x0, y0, _x1, y1, w in words:
        if x0 < dist_left and not VALUE_RE.match(w):
            yc = (y0 + y1) / 2.0
            for ry, ws in rows:
                if abs(ry - yc) < 2.5:
                    ws.append((x0, w))
                    break
            else:
                rows.append((yc, [(x0, w)]))

    dist_rows: list[tuple[float, str]] = []
    for ry, ws in sorted(rows, key=lambda item: item[0]):
        txt = re.sub(r"\s+", " ", " ".join(w for _, w in sorted(ws))).strip()
        canon = canon_upper.get(txt.upper())
        if canon:
            dist_rows.append((ry, canon))
    return dist_rows


def extract_pdf(pdf_path: Path, districts_canon: list[str]) -> list[ExtractedColumn]:
    """Extract all course columns from a vector UGC cut-off PDF."""
    canon_upper = {d.upper(): d for d in districts_canon}
    doc = pymupdf.open(pdf_path)
    columns: list[ExtractedColumn] = []

    for page in doc:
        mat = page.rotation_matrix
        pw = page.rect.width

        words: list[tuple[float, float, float, float, str]] = []
        for x0, y0, x1, y1, w, *_ in page.get_text("words"):
            r = pymupdf.Rect(x0, y0, x1, y1) * mat
            words.append((r.x0, r.y0, r.x1, r.y1, w))

        dist_left = pw * 0.095
        dist_rows = _find_district_rows(words, dist_left, canon_upper)
        if not dist_rows:
            # Non-table pages such as 2023/2024 p1 (Notice) and p2 (image duplicate).
            continue
        if len(dist_rows) != len(districts_canon):
            raise ValueError(
                f"{pdf_path.name} page {page.number + 1}: expected {len(districts_canon)} "
                f"districts, found {len(dist_rows)}"
            )
        if [d for _, d in dist_rows] != districts_canon:
            raise ValueError(
                f"{pdf_path.name} page {page.number + 1}: unexpected district order "
                f"{[d for _, d in dist_rows]}"
            )

        first_y, last_y = dist_rows[0][0], dist_rows[-1][0]

        val_tokens: list[tuple[float, float, str]] = []
        for x0, y0, x1, y1, w in words:
            if x0 < dist_left or not VALUE_RE.match(w):
                continue
            yc, xc = (y0 + y1) / 2.0, (x0 + x1) / 2.0
            if yc < first_y - 6.0 or yc > last_y + 6.0:
                continue
            val_tokens.append((xc, yc, w))
        val_tokens.sort()

        col_tol = pw * 0.009
        col_clusters: list[dict] = []
        for xc, yc, w in val_tokens:
            if col_clusters and abs(xc - col_clusters[-1]["xc_mean"]) < col_tol:
                cluster = col_clusters[-1]
                cluster["items"].append((xc, yc, w))
                cluster["xc_mean"] = sum(it[0] for it in cluster["items"]) / len(cluster["items"])
            else:
                col_clusters.append({"xc_mean": xc, "items": [(xc, yc, w)]})

        vlines: list[tuple[float, str]] = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                d = line["dir"]
                pa = pymupdf.Point(0.0, 0.0) * mat
                pb = pymupdf.Point(d[0], d[1]) * mat
                if (pb.y - pa.y) > -0.5:
                    continue
                r = pymupdf.Rect(line["bbox"]) * mat
                if r.y1 > first_y + 2.0 or r.x0 < dist_left * 0.8:
                    continue
                txt = "".join(span["text"] for span in line["spans"]).strip()
                if txt:
                    vlines.append(((r.x0 + r.x1) / 2.0, txt))
        vlines.sort()

        col_labels: list[list[str]] = [[] for _ in col_clusters]
        for xc, txt in vlines:
            ci = min(
                range(len(col_clusters)),
                key=lambda i: abs(col_clusters[i]["xc_mean"] - xc),
            )
            col_labels[ci].append(txt)

        for ci, cluster in enumerate(col_clusters):
            if len(cluster["items"]) != len(districts_canon):
                raise ValueError(
                    f"{pdf_path.name} page {page.number + 1} col {ci}: expected 25 values, "
                    f"got {len(cluster['items'])} for {col_labels[ci]}"
                )
            row_map: dict[int, str] = {}
            for _xc, yc, w in cluster["items"]:
                ri = min(range(len(dist_rows)), key=lambda i: abs(dist_rows[i][0] - yc))
                if abs(dist_rows[ri][0] - yc) > 5.0:
                    raise ValueError(
                        f"{pdf_path.name} page {page.number + 1} col {ci}: value {w!r} "
                        f"at y={yc:.1f} too far from district row"
                    )
                if ri in row_map:
                    raise ValueError(
                        f"{pdf_path.name} page {page.number + 1} col {ci}: duplicate cell "
                        f"at row {ri}"
                    )
                row_map[ri] = w

            course_raw, uni_raw, all_island, aptitude = parse_header_lines(col_labels[ci])
            ordered_vals = tuple(row_map[ri] for ri in range(len(districts_canon)))
            columns.append(
                ExtractedColumn(
                    page=page.number + 1,
                    course_raw=course_raw,
                    university_raw=uni_raw,
                    is_all_island_merit=all_island,
                    requires_aptitude_test=aptitude,
                    districts=tuple(d for _, d in dist_rows),
                    raw_values=ordered_vals,
                )
            )

    return columns
