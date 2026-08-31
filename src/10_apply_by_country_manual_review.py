from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from common import ROOT, artifact_stem


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the manually reviewed by_country workbook values to dependent outputs")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--workbook-json", type=Path, required=True, help="Artifact-tool JSON snapshot of the edited by_country sheet")
    args = parser.parse_args()
    snapshot = json.loads(args.workbook_json.read_text(encoding="utf-8"))
    by_country = pd.DataFrame(snapshot["rows"]).fillna("").astype(str)
    if by_country["iso3"].nunique() != len(by_country):
        raise SystemExit("by_country review contains duplicate ISO3 codes")
    output = args.root / "output"
    detail_path = output / "ac_phc_linkage.csv"
    country_path = output / "ac_phc_linkage_by_country.csv"
    detail = pd.read_csv(detail_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    country_columns = list(pd.read_csv(country_path, dtype=str, nrows=0, encoding="utf-8-sig").columns)
    detail_columns = list(detail.columns)
    common_columns = [x for x in detail_columns if x in by_country.columns]
    by_id = by_country.set_index("mr_id")
    detail_by_id = {x: i for i, x in enumerate(detail["mr_id"])}
    for _, reviewed in by_country.iterrows():
        mr_id = reviewed["mr_id"]
        if mr_id not in detail_by_id:
            raise SystemExit(f"Manual by_country row has no matching detail row: {mr_id}")
        i = detail_by_id[mr_id]
        for column in common_columns:
            detail.at[i, column] = reviewed[column]
    # The workbook's country summary is authoritative for the country-level CSV.
    country = by_country[[x for x in country_columns if x in by_country.columns]].copy()
    country = country[country_columns]
    country.to_csv(country_path, index=False, encoding="utf-8-sig")
    detail.to_csv(detail_path, index=False, encoding="utf-8-sig")

    queue_path = output / "manual_review_queue.csv"
    queue = pd.read_csv(queue_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    reviewed_by_id = by_country.set_index("mr_id")
    for i, row in queue.iterrows():
        if row["mr_id"] not in reviewed_by_id.index:
            continue
        reviewed = reviewed_by_id.loc[row["mr_id"]]
        queue.at[i, "assigned_codes"] = reviewed["linkage_modalities"]
        # Country-level review supersedes a blank row-level decision, while
        # preserving any existing reviewer wording and notes.
        if not row["reviewer_decision"].strip():
            queue.at[i, "reviewer_decision"] = reviewed["linkage_modalities"]
        quote = reviewed["linkage_evidence_quote"]
        source_path = args.root / "interim" / "text" / f"{artifact_stem(reviewed['source_file'])}.txt"
        source_text = source_path.read_text(encoding="utf-8", errors="replace") if source_path.exists() else ""
        if reviewed["linkage_modalities"] != "NOT_REPORTED" and (not quote or quote == "NR" or quote not in source_text):
            flags = [x for x in row["flags"].split("|") if x]
            flag = "manual_evidence_missing" if not quote or quote == "NR" else "manual_evidence_not_verbatim"
            if flag not in flags:
                flags.append(flag)
            queue.at[i, "flags"] = "|".join(flags)
    queue.to_csv(queue_path, index=False, encoding="utf-8-sig")

    qa_path = output / "qa_violations.csv"
    qa = pd.read_csv(qa_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    extra = []
    for _, reviewed in by_country.iterrows():
        quote = reviewed["linkage_evidence_quote"]
        source_path = args.root / "interim" / "text" / f"{artifact_stem(reviewed['source_file'])}.txt"
        source_text = source_path.read_text(encoding="utf-8", errors="replace") if source_path.exists() else ""
        if reviewed["linkage_modalities"] != "NOT_REPORTED" and (not quote or quote == "NR" or quote not in source_text):
            extra.append({"source_file": reviewed["source_file"], "violation_type": "manual_evidence_missing" if not quote or quote == "NR" else "manual_evidence_quote", "details": "by_country quote is missing" if not quote or quote == "NR" else "by_country quote is not verbatim in source text"})
    qa = pd.concat([qa, pd.DataFrame(extra, columns=["source_file", "violation_type", "details"])], ignore_index=True).drop_duplicates()
    qa.to_csv(qa_path, index=False, encoding="utf-8-sig")

    report_path = output / "qa_report.md"
    report = report_path.read_text(encoding="utf-8")
    followup_flags = int(queue["flags"].str.contains("review_evidence_missing|manual_evidence_missing|manual_evidence_not_verbatim", regex=True).sum())
    report = re.sub(r"Country-level manual checks applied: .*", f"Country-level manual checks applied: {len(by_country)}; evidence follow-up flags: {followup_flags}.", report)
    report = report.replace("Quarantined/flagged violations: 0.", f"Quarantined/flagged violations: {len(qa)}.")
    report = report.replace("FAO ESS validation of the official-language reference is required before publishing language-based counts.", "The official-language reference is user-confirmed and is used for language fields and counts.")
    if "## Country-level manual review" not in report:
        report += "\n## Country-level manual review\n\nThe `by_country` sheet in `ac_phc_linkage.xlsx` was treated as the authoritative manually checked country summary and propagated to the dependent CSV and row-level selected records. Non-verbatim manual evidence quotes remain flagged in `qa_violations.csv` for reviewer resolution.\n"
    report_path.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
