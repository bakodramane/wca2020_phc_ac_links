from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None

try:
    import olefile
except ImportError:  # pragma: no cover
    olefile = None


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
INTERIM = ROOT / "interim"


def artifact_stem(path: Path) -> str:
    """A filesystem-safe key that remains unique for .doc/.docx twins."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", path.name).replace(".", "__")

HEADING_NAMES = [
    "Historical outline", "Legal basis and organization", "Census staff",
    "Reference date and period", "Enumeration period", "Scope of the census",
    "Methodology", "Relation to other censuses", "Frames",
    "Complete and/or sample enumeration methods", "Data reconciliation",
]


def _docx_blocks(path: Path) -> list[str]:
    doc = Document(path)
    blocks: list[str] = []
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            text = Paragraph(child, doc).text.strip()
            if text:
                blocks.append(text)
        elif child.tag.endswith("}tbl"):
            for row in Table(child, doc).rows:
                cells = [" ".join(cell.text.split()) for cell in row.cells]
                cells = [value for value in cells if value]
                if cells:
                    blocks.append(" | ".join(cells))
    return blocks


def _legacy_doc_text(path: Path) -> list[str]:
    if olefile is None:
        raise RuntimeError("olefile is required to read legacy .doc files")
    with olefile.OleFileIO(path) as ole:
        raw = ole.openstream("WordDocument").read()
    # This corpus' legacy file uses the Word 97 single-byte text stream. Keep
    # paragraph boundaries, and reject a result that is clearly not text.
    text = raw.decode("cp1252", errors="replace")
    # WordDocument also contains formatting/property streams after the plain
    # text. In this corpus the actual text is the first contiguous run from
    # the title through the website line; discard the trailing binary echoes.
    title_match = re.search(r"[A-Z][A-Z ]+\s+[\x96\x97–-]\s+Agricultural", text)
    if title_match:
        text = text[title_match.start():]
        website = text.find("Website")
        if website >= 0:
            text = text[:website + 300]
    text = text.replace("\x00", "")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", "", text)
    blocks = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"[\r\n]+", text)]
    blocks = [x for x in blocks if len(x) > 1]
    if len("\n".join(blocks)) < 2000:
        raise RuntimeError(f"legacy .doc extraction too thin: {path.name}")
    return blocks


def _pdf_blocks(path: Path) -> tuple[list[str], bool]:
    if pdfplumber is None:
        raise RuntimeError("pdfplumber is required to read PDF files")
    blocks: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            blocks.extend(x.strip() for x in text.splitlines() if x.strip())
    joined = "\n".join(blocks)
    return blocks, len(joined) < 2000


def _section_map(blocks: list[str]) -> dict[str, dict[str, int | str]]:
    text = "\n".join(blocks)
    points: list[tuple[str, str, int]] = []
    for i, block in enumerate(blocks):
        norm = re.sub(r"[^a-z]", " ", block.casefold())
        norm = re.sub(r"\s+", " ", norm).strip()
        for n, heading in enumerate(HEADING_NAMES, start=1):
            hnorm = re.sub(r"[^a-z]", " ", heading.casefold()).strip()
            if norm == hnorm or norm.startswith(hnorm + " "):
                points.append((str(n), block, text.find(block)))
                break
    result: dict[str, dict[str, int | str]] = {}
    for idx, (number, title, start) in enumerate(points):
        end = points[idx + 1][2] if idx + 1 < len(points) else len(text)
        result[number] = {"title": title, "char_start": start, "char_end": end}
    return result


def extract_one(path: Path) -> tuple[str, dict[str, dict[str, int | str]], str]:
    suffix = path.suffix.casefold()
    if suffix == ".docx":
        blocks = _docx_blocks(path)
        method = "docx_python-docx"
    elif suffix == ".pdf":
        blocks, thin = _pdf_blocks(path)
        method = "pdf_pdfplumber_thin" if thin else "pdf_pdfplumber"
    elif suffix == ".doc":
        blocks = _legacy_doc_text(path)
        method = "doc_olefile_worddocument"
    else:
        raise RuntimeError(f"unsupported MR file extension: {path.name}")
    text = "\n".join(blocks).replace("\u00a0", " ")
    return text, _section_map(blocks), method


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--interim", type=Path, default=INTERIM)
    args = parser.parse_args()
    files = sorted(p for p in args.data.iterdir() if p.is_file())
    if not files:
        raise SystemExit(f"No MR files found in {args.data}")
    out_text = args.interim / "text"
    out_text.mkdir(parents=True, exist_ok=True)
    # Remove only pipeline-generated artifacts so removed/renamed source files
    # cannot survive into a subsequent idempotent run.
    for old in list(out_text.glob("*.txt")) + list(out_text.glob("*.sections.json")):
        old.unlink()
    report: list[dict[str, object]] = []
    for path in files:
        row: dict[str, object] = {"source_file": path.name, "status": "ok"}
        try:
            text, sections, method = extract_one(path)
            key = artifact_stem(path)
            (out_text / f"{key}.txt").write_text(text, encoding="utf-8")
            (out_text / f"{key}.sections.json").write_text(
                json.dumps(sections, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            row.update({"method": method, "source_char_count": len(text), "thin_pdf": method.endswith("thin")})
        except Exception as exc:
            row.update({"status": "failed", "method": "NR", "source_char_count": 0, "thin_pdf": False, "error": str(exc)})
        report.append(row)
    args.interim.mkdir(parents=True, exist_ok=True)
    with (args.interim / "text_extraction_report.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=sorted({k for row in report for k in row}))
        writer.writeheader()
        writer.writerows(report)
    failures = [x for x in report if x["status"] != "ok"]
    if failures:
        raise SystemExit(f"Text extraction failed for {len(failures)} file(s); see interim/text_extraction_report.csv")


if __name__ == "__main__":
    main()
