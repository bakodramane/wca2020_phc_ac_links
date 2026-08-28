from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def artifact_stem(filename: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", filename).replace(".", "__")


def normalise_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = value.casefold().replace("&", " and ")
    value = re.sub(r"^(?:the|la|le|les|a|i)\s+", "", value)
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def split_sentences(text: str) -> list[str]:
    # Newlines inside a DOCX paragraph are often visual line wraps, not
    # sentence boundaries. Preserve them inside returned strings so quotes
    # remain verbatim, while allowing callers to search across the wrap.
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]


def section_for_position(sections: dict[str, dict], position: int) -> str:
    matches = [k for k, v in sections.items() if int(v["char_start"]) <= position < int(v["char_end"])]
    return matches[0] if matches else "NR"


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()
