"""Deterministic normalization for courses, universities, districts, and streams."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Mappings:
    """Loaded canonical mapping tables."""

    districts: list[str]
    universities: dict[str, str]
    stream_names: dict[str, str]
    course_aliases: dict[str, str]
    handbook_streams: dict[str, list[str]]


def load_mappings(mappings_dir: Path) -> Mappings:
    """Load districts, universities, and courses mapping files."""
    districts = json.loads((mappings_dir / "districts.json").read_text(encoding="utf-8"))[
        "districts"
    ]
    universities = json.loads(
        (mappings_dir / "universities.json").read_text(encoding="utf-8")
    )["raw_to_canonical"]
    courses_cfg = json.loads((mappings_dir / "courses.json").read_text(encoding="utf-8"))
    return Mappings(
        districts=districts,
        universities=universities,
        stream_names=courses_cfg["stream_names"],
        course_aliases=courses_cfg["course_aliases_for_stream_lookup"],
        handbook_streams=courses_cfg["handbook_course_streams"],
    )


def normalize_course_name(course_raw: str) -> str:
    """Strip * and # flags and collapse repeated whitespace, keeping course casing/tokens."""
    cleaned = course_raw.replace("*", "").replace("#", "")
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_university(university_raw: str, mappings: Mappings) -> str:
    """Map raw PDF university label to its canonical name (fail loud on unseen names)."""
    key = re.sub(r"\s+", " ", university_raw).strip()
    if key in mappings.universities:
        return mappings.universities[key]
    if university_raw in mappings.universities:
        return mappings.universities[university_raw]
    raise KeyError(f"Unmapped university label: {university_raw!r}")


def resolve_streams(course_name: str, mappings: Mappings) -> tuple[Optional[str], list[str]]:
    """Return (' | '-joined stream names, list of stream ids) or (None, []) if unverified."""
    lookup = course_name.upper()
    lookup = mappings.course_aliases.get(lookup, lookup)
    stream_ids = mappings.handbook_streams.get(lookup)
    if not stream_ids:
        return None, []
    names = [mappings.stream_names[sid] for sid in stream_ids]
    return " | ".join(names), list(stream_ids)
