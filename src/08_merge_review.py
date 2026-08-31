from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from common import ROOT, artifact_stem, section_for_position, split_sentences
from schema import MODALITY_LABELS, PRECEDENCE, PRIMARY_COMBINATION_CODE

LABEL_TO_CODE = {
    "linking of phc and ac microdata": "LINKED_MICRODATA",
    "shared census bureau and resources (human, materials)": "SHARED_EA_CARTO",
    "coordination of time and resources": "SHARED_EA_CARTO",
    "agricultural census (ac) and phc jointly conducted": "AC_PHC_JOINT",
    "use of common concepts only": "COMMON_CONCEPTS",
    "use of households list from phc for ac": "PHC_HH_LIST",
    "shared enumeration areas (eas) / cartographic infrastructure": "SHARED_EA_CARTO",
}


def component_codes(decision: str) -> list[str]:
    raw = decision.strip()
    if not raw:
        return []
    exact_key = raw.casefold()
    exact_code = LABEL_TO_CODE.get(exact_key)
    if exact_code is None:
        exact_code = next((candidate for candidate, label in MODALITY_LABELS.items() if label.casefold() == exact_key), None)
    if exact_code is not None:
        return [exact_code]
    pieces = [x.strip() for x in re.split(r"\s*\|\s*|\s+and\s+", raw, flags=re.I) if x.strip()]
    codes: list[str] = []
    for piece in pieces:
        key = piece.casefold()
        code = LABEL_TO_CODE.get(key)
        if code is None:
            code = next((candidate for candidate, label in MODALITY_LABELS.items() if label.casefold() == key), None)
        if code is None and piece in MODALITY_LABELS:
            code = piece
        if code is None:
            raise SystemExit(f"Invalid reviewer decision: {decision}")
        if code != PRIMARY_COMBINATION_CODE and code not in codes:
            codes.append(code)
    return [x for x in PRECEDENCE if x in codes]


def evidence_for(codes: list[str], note: str, source_text: str, sections: dict) -> tuple[str, str, bool]:
    note = note.strip()
    if note and note in source_text:
        pos = source_text.find(note)
        return note[:400], section_for_position(sections, pos), True
    patterns = {
        "LINKED_MICRODATA": r"microdata|unit[- ]level|updated based on (?:information|info) provided by|individual records",
        "SHARED_EA_CARTO": r"enumeration area|\bEA\b|\bEDs?\b.*?(?:PHC|population|housing|census)|(?:PHC|population|housing|census).*?\bEDs?\b|cartograph|frame.*?(?:population|housing|household)|(?:population|housing|household).*?frame|census bureau|working groups|human resources|materials|resources|integrated IT system",
        "PHC_HH_LIST": r"(?:PC|PHC|population|housing|household).*?(?:household|family).*?(?:list|listing|frame)|(?:list|listing|frame).*?(?:from|of|in).*?(?:PC|PHC|population|housing|household)|household.*?(?:list|listing)",
        "AC_PHC_JOINT": r"jointly|simultaneously|in conjunction with|combined with|together with",
        "COMMON_CONCEPTS": r"common concepts|shared concepts|common definitions|shared definitions|common classifications|shared classifications|concept of household|household.*?concept",
        "NO_LINKAGE": r"no direct linkage|no relationship|no coordination|not linked|without linkage|without coordination",
    }
    lines = [(source_text.find(line), line.strip()) for line in source_text.splitlines() if line.strip()]
    relation_start = next((pos for pos, line in lines if re.search(r"relation to other censuses", line, re.I)), -1)
    ordered_lines = [x for x in lines if x[0] >= relation_start] + [x for x in lines if x[0] < relation_start]
    for code in codes:
        for pos, line in ordered_lines:
            if pos == relation_start or re.search(r"relation to other censuses", line, re.I):
                continue
            if re.search(patterns.get(code, r"$^"), line, re.I):
                return line[:400], section_for_position(sections, pos), True
    return "NR", "NR", False


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge completed manual review decisions")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    output = args.root / "output"
    path = output / "manual_review_queue.csv"
    queue = pd.read_csv(path, dtype=str, keep_default_na=False)
    data_path = output / "ac_phc_linkage.csv"
    data = pd.read_csv(data_path, dtype=str, keep_default_na=False)
    if "linkage_modalities_machine" not in data.columns:
        data["linkage_modalities_machine"] = data["linkage_modalities"]
    by_file = {row["source_file"]: i for i, row in data.iterrows()}
    for row_index, review in queue.iterrows():
        decision = review.get("reviewer_decision", "").strip()
        source_file = review.get("source_file", "")
        if not decision or source_file not in by_file:
            continue
        codes = component_codes(decision)
        if not codes:
            raise SystemExit(f"Invalid empty reviewer decision for {source_file}")
        if ("NOT_REPORTED" in codes or "NO_LINKAGE" in codes) and len(codes) != 1:
            raise SystemExit(f"Invalid mutually exclusive reviewer decision for {source_file}")
        if "COMMON_CONCEPTS" in codes and len(codes) > 1:
            raise SystemExit(f"Invalid COMMON_CONCEPTS reviewer decision for {source_file}")
        i = by_file[source_file]
        old = data.at[i, "linkage_modalities"]
        if data.at[i, "linkage_modalities_machine"] in {"", "NR"}:
            data.at[i, "linkage_modalities_machine"] = old
        data.at[i, "linkage_modalities"] = "|".join(codes)
        primary = PRIMARY_COMBINATION_CODE if len(codes) >= 2 else codes[0]
        data.at[i, "linkage_modality_primary"] = primary
        data.at[i, "linkage_modality_primary_label"] = MODALITY_LABELS[primary]
        data.at[i, "n_modalities"] = str(len(codes))
        data.at[i, "manual_review_status"] = "confirmed" if old == "|".join(codes) else "corrected"
        note = review.get("reviewer_note", "").strip()
        if note:
            data.at[i, "linkage_notes"] = note
        text_path = args.root / "interim" / "text" / f"{artifact_stem(source_file)}.txt"
        source_text = text_path.read_text(encoding="utf-8", errors="replace") if text_path.exists() else ""
        sections_path = args.root / "interim" / "text" / f"{artifact_stem(source_file)}.sections.json"
        sections = json.loads(sections_path.read_text(encoding="utf-8")) if sections_path.exists() else {}
        quote, section, found = evidence_for(codes, note, source_text, sections)
        data.at[i, "linkage_evidence_quote"] = quote
        data.at[i, "linkage_evidence_section"] = section
        if not found:
            current_flags = [x for x in review.get("flags", "").split("|") if x]
            if "review_evidence_missing" not in current_flags:
                current_flags.append("review_evidence_missing")
            queue.at[row_index, "flags"] = "|".join(current_flags)
        queue.at[row_index, "assigned_codes"] = "|".join(codes)
        queue.at[row_index, "linkage_evidence_quote"] = quote
    data.to_csv(data_path, index=False, encoding="utf-8-sig")
    queue.to_csv(path, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
