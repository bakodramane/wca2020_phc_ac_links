from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from common import ROOT
from schema import MODALITY_LABELS, PRECEDENCE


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
    for _, review in queue.iterrows():
        decision = review.get("reviewer_decision", "").strip()
        if not decision or review.get("source_file", "") not in by_file:
            continue
        codes = [x for x in decision.split("|") if x]
        if any(x not in MODALITY_LABELS for x in codes):
            raise SystemExit(f"Invalid reviewer decision for {review['source_file']}: {decision}")
        if ("NOT_REPORTED" in codes or "NO_LINKAGE" in codes) and len(codes) != 1:
            raise SystemExit(f"Invalid mutually exclusive reviewer decision for {review['source_file']}")
        if "COMMON_CONCEPTS" in codes and len(codes) > 1:
            raise SystemExit(f"Invalid COMMON_CONCEPTS reviewer decision for {review['source_file']}")
        i = by_file[review["source_file"]]
        old = data.at[i, "linkage_modalities"]
        if data.at[i, "linkage_modalities_machine"] in {"", "NR"}:
            data.at[i, "linkage_modalities_machine"] = old
        data.at[i, "linkage_modalities"] = "|".join(codes)
        data.at[i, "linkage_modality_primary"] = min(codes, key=PRECEDENCE.index)
        data.at[i, "linkage_modality_primary_label"] = MODALITY_LABELS[data.at[i, "linkage_modality_primary"]]
        data.at[i, "n_modalities"] = str(len(codes))
        data.at[i, "manual_review_status"] = "confirmed" if old == "|".join(codes) else "corrected"
        if review.get("reviewer_note", "").strip():
            data.at[i, "linkage_notes"] = review["reviewer_note"].strip()
    data.to_csv(data_path, index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
