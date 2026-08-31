from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

from common import ROOT, artifact_stem, section_for_position, read_csv


def load_extractor():
    path = ROOT / "src" / "05_extract_linkage.py"
    spec = importlib.util.spec_from_file_location("extract_linkage", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main() -> None:
    parser = argparse.ArgumentParser(description="Canonicalize extracted modalities and evidence without new API calls")
    parser.add_argument("--interim", type=Path, default=ROOT / "interim")
    args = parser.parse_args()
    extractor = load_extractor()
    for row in read_csv(args.interim / "country_resolution.csv"):
        key = artifact_stem(row["source_file"])
        out = args.interim / "extracted" / f"{key}.json"
        text_path = args.interim / "text" / f"{key}.txt"
        sections_path = args.interim / "text" / f"{key}.sections.json"
        if not out.exists() or not text_path.exists():
            continue
        result = json.loads(out.read_text(encoding="utf-8"))
        text = text_path.read_text(encoding="utf-8", errors="replace")
        sections = json.loads(sections_path.read_text(encoding="utf-8")) if sections_path.exists() else {}
        codes = extractor._canonical_codes(result.get("linkage_modalities", []))
        result["linkage_modalities"] = codes
        result["linkage_evidence_quote"] = extractor._canonical_quote(codes, result.get("linkage_evidence_quote", "NR"), text)
        pos = text.find(result["linkage_evidence_quote"]) if result["linkage_evidence_quote"] != "NR" else -1
        result["linkage_evidence_section"] = section_for_position(sections, pos) if pos >= 0 else "NR"
        result["linkage_modality_primary"] = extractor.PRIMARY_COMBINATION_CODE if len(codes) >= 2 else min(codes, key=extractor.PRECEDENCE.index)
        result["linkage_modality_primary_label"] = extractor.MODALITY_LABELS[result["linkage_modality_primary"]]
        result["n_modalities"] = len(codes)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
