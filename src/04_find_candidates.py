from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from common import ROOT, artifact_stem, section_for_position

KEYWORDS = [
    # English
    "population and housing census", "population census", "phc", "enumeration area", "ea", "cartograph",
    "household list", "households listing", "sampling frame", "jointly", "simultaneous", "core module",
    "agricultural module", "common concepts", "national statistical office",
    # French
    "recensement général de la population et de l'habitat", "rgph", "recensement de la population",
    "zone de dénombrement", "zd", "cartographie censitaire", "liste des ménages", "base de sondage",
    "conjointement", "module noyau", "module agricole", "concepts communs",
    # Spanish
    "censo de población y vivienda", "cpv", "área de empadronamiento", "cartografía", "listado de hogares",
    "marco de muestreo", "conjuntamente", "módulo agrícola", "conceptos comunes",
]
ALWAYS = ["historical outline", "legal basis", "scope of the census", "methodology", "frames", "data reconciliation"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--interim", type=Path, default=ROOT / "interim")
    args = parser.parse_args()
    out = args.interim / "candidates"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.json"):
        old.unlink()
    for txt in sorted((args.interim / "text").glob("*.txt")):
        text = txt.read_text(encoding="utf-8", errors="replace")
        sections_path = txt.with_suffix(".sections.json")
        sections = json.loads(sections_path.read_text(encoding="utf-8")) if sections_path.exists() else {}
        candidates = []
        for line_no, raw_line in enumerate(text.splitlines(), start=1):
            line = raw_line.strip()
            if not line:
                continue
            lower = line.casefold()
            reasons = [x for x in KEYWORDS if x.casefold() in lower]
            in_always = any(x in lower for x in ALWAYS)
            if reasons or in_always:
                candidates.append({
                    "line_number": line_no,
                    "section": section_for_position(sections, text.find(raw_line)),
                    "reason": "always_include" if in_always else "keyword",
                    "matched_keywords": reasons,
                    "text": line,
                })
        payload = {"source_text_artifact": txt.name, "candidate_count": len(candidates), "candidates": candidates}
        (out / f"{txt.stem}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
