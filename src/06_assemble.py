from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from common import ROOT, artifact_stem, read_csv
from schema import MODALITY_CODES, MODALITY_LABELS, PRECEDENCE, PRIMARY_COMBINATION_CODE

FIELDS = [
    "mr_id", "source_file", "country_name_mr", "iso3", "m49", "country_name_en", "fao_region", "un_subregion", "fao_membership_status",
    "mr_type", "mr_title", "census_name_original", "census_name_en", "census_name_en_source", "census_reference_year", "census_reference_year_range",
    "enumeration_year_start", "enumeration_year_end", "in_wca2020_round", "phc_mentioned", "phc_name", "phc_year", "linkage_modalities",
    "linkage_modalities_machine", "linkage_modality_primary", "linkage_modality_primary_label", "n_modalities", "linkage_evidence_quote", "linkage_evidence_section",
    "linkage_evidence_quote_en", "linkage_confidence", "linkage_notes", "official_languages", "official_language_primary", "mr_language",
    "language_source", "extraction_model", "extraction_prompt_version", "extraction_run_id", "extraction_timestamp_utc", "source_char_count", "manual_review_status",
]


def detect_language(text: str) -> str:
    sample = text[:120000].casefold()
    if sum(sample.count(x) for x in [" recensement ", " ménages ", " agricole ", " énumération "]) >= 3:
        return "FR"
    if sum(sample.count(x) for x in [" censo ", " agrícola ", " hogares ", " vivienda "]) >= 3:
        return "ES"
    return "EN" if len(sample) >= 100 else "NR"


def primary(code_list: list[str]) -> str:
    return PRIMARY_COMBINATION_CODE if len(code_list) >= 2 else min(code_list, key=PRECEDENCE.index)


def no_empty(value: object) -> bool:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return False
    if isinstance(value, str) and not value.strip():
        return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    interim, reference, output = args.root / "interim", args.root / "reference", args.root / "output"
    members = {x["iso3"]: x for x in read_csv(reference / "fao_members.csv")}
    languages = {x["iso3"]: x for x in read_csv(reference / "country_official_languages.csv")}
    resolutions = read_csv(interim / "country_resolution.csv")
    extracted = []
    for p in sorted((interim / "extracted").glob("*.json")):
        extracted.append(json.loads(p.read_text(encoding="utf-8")))
    if len(extracted) != len(resolutions) and not args.allow_partial:
        raise SystemExit(f"Assembly requires one extracted row per source file ({len(resolutions)}); found {len(extracted)}")
    resolution_by_file = {x["source_file"]: x for x in resolutions}
    if not args.allow_partial:
        missing = set(resolution_by_file) - {x.get("source_file") for x in extracted}
        if missing:
            raise SystemExit(f"Missing extracted records: {', '.join(sorted(missing))}")
    previous = {}
    prior_csv = output / "ac_phc_linkage.csv"
    if prior_csv.exists():
        previous = {x["source_file"]: x for x in read_csv(prior_csv)}
    prior_queue = {}
    prior_queue_path = output / "manual_review_queue.csv"
    if prior_queue_path.exists():
        prior_queue = {x["source_file"]: x for x in read_csv(prior_queue_path)}
    rows, violations = [], []
    duplicate_counts = Counter()
    for record in extracted:
        src = record["source_file"]
        res = resolution_by_file.get(src, {})
        iso3 = res.get("iso3", record.get("iso3", "NR"))
        if iso3 not in members:
            violations.append({"source_file": src, "violation_type": "unresolved_iso3", "details": iso3})
            continue
        member, lang = members[iso3], languages.get(iso3, {})
        codes = record.get("linkage_modalities", [])
        if isinstance(codes, str): codes = codes.split("|")
        codes = [x for x in codes if x and x != PRIMARY_COMBINATION_CODE]
        for code in codes:
            if code not in MODALITY_CODES:
                violations.append({"source_file": src, "violation_type": "controlled_value", "details": code})
        if ("NOT_REPORTED" in codes or "NO_LINKAGE" in codes) and len(codes) != 1:
            violations.append({"source_file": src, "violation_type": "mutual_exclusivity", "details": "NOT_REPORTED/NO_LINKAGE must be alone"})
        if "COMMON_CONCEPTS" in codes and len(codes) > 1:
            violations.append({"source_file": src, "violation_type": "mutual_exclusivity", "details": "COMMON_CONCEPTS cannot co-occur"})
        if not codes:
            violations.append({"source_file": src, "violation_type": "empty_modalities", "details": "NR"})
            codes = ["NOT_REPORTED"]
        pcode = primary(codes)
        year = record.get("census_reference_year", "NR")
        year_int = int(year) if str(year).isdigit() else None
        duplicate_counts[iso3] += 1
        id_base = f"{iso3}_{year}" if year_int is not None else f"{iso3}_NR"
        language_values = lang.get("official_languages", "NR") or "NR"
        prior = previous.get(src, {})
        if prior.get("manual_review_status") in {"confirmed", "corrected"}:
            # Human-reviewed rows are authoritative on subsequent reruns.
            preserved = {key: prior.get(key, "NR") for key in FIELDS}
            if preserved.get("linkage_modalities_machine") in {"", "NR"}:
                preserved["linkage_modalities_machine"] = preserved.get("linkage_modalities", "NR")
            preserved["official_languages"] = language_values
            preserved["official_language_primary"] = language_values.split("|")[0] if language_values != "NR" else "NR"
            preserved["language_source"] = lang.get("source", "NR")
            rows.append(preserved)
            continue
        row = {
            **record,
            "mr_id": id_base,
            "source_file": src,
            "iso3": iso3,
            "m49": str(member["m49"]).zfill(3),
            "country_name_en": member["country_name_en"],
            "fao_region": member["fao_region"], "un_subregion": member["un_subregion"], "fao_membership_status": member["fao_membership_status"],
            "linkage_modalities": "|".join(codes), "linkage_modalities_machine": "|".join(codes), "linkage_modality_primary": pcode,
            "linkage_modality_primary_label": MODALITY_LABELS[pcode], "n_modalities": len(codes),
            "in_wca2020_round": ("TRUE" if year_int is not None and 2016 <= year_int <= 2025 else "FALSE") if year_int is not None else "NR",
            "official_languages": language_values,
            "official_language_primary": language_values.split("|")[0] if language_values != "NR" else "NR",
            "mr_language": detect_language((interim / "text" / f"{artifact_stem(src)}.txt").read_text(encoding="utf-8", errors="replace")),
            "language_source": lang.get("source", "NR"),
            "manual_review_status": prior.get("manual_review_status", "pending") or "pending",
        }
        quote = row.get("linkage_evidence_quote", "NR")
        if pcode != "NOT_REPORTED":
            text_path = interim / "text" / f"{artifact_stem(src)}.txt"
            source_text = text_path.read_text(encoding="utf-8", errors="replace") if text_path.exists() else ""
            if not quote or quote == "NR" or quote not in source_text:
                violations.append({"source_file": src, "violation_type": "evidence_quote", "details": "quote missing or not verbatim"})
        for key, value in row.items():
            if not no_empty(value):
                violations.append({"source_file": src, "violation_type": "empty_cell", "details": key})
        rows.append({key: row.get(key, "NR") for key in FIELDS})
    # Stable IDs are unique while retaining the closest-year selection rule.
    seen = Counter()
    for row in rows:
        seen[row["mr_id"]] += 1
        if seen[row["mr_id"]] > 1:
            row["mr_id"] += "_" + chr(96 + seen[row["mr_id"]])
    output.mkdir(exist_ok=True)
    pd.DataFrame(rows, columns=FIELDS).to_csv(output / "ac_phc_linkage.csv", index=False, encoding="utf-8-sig")
    country_rows = []
    grouped = defaultdict(list)
    for row in rows: grouped[row["iso3"]].append(row)
    for iso3, group in sorted(grouped.items()):
        ac = [x for x in group if x["mr_type"] == "AC_MR"]
        pool = ac or group
        chosen = min(pool, key=lambda x: abs(int(x["census_reference_year"]) - 2020) if str(x["census_reference_year"]).isdigit() else 9999)
        country = dict(chosen)
        country["superseded_mr_ids"] = "|".join(x["mr_id"] for x in group if x is not chosen)
        country_rows.append(country)
    country_fields = FIELDS + ["superseded_mr_ids"]
    pd.DataFrame(country_rows, columns=country_fields).to_csv(output / "ac_phc_linkage_by_country.csv", index=False, encoding="utf-8-sig")
    qa_fields = ["source_file", "violation_type", "details"]
    pd.DataFrame(violations, columns=qa_fields).fillna("NR").to_csv(output / "qa_violations.csv", index=False, encoding="utf-8-sig")
    queue = []
    for row in rows:
        flags = []
        if row["linkage_confidence"] == "low": flags.append("low_confidence")
        if row["linkage_modality_primary"] == "NOT_REPORTED": flags.append("not_reported")
        if any(v["source_file"] == row["source_file"] for v in violations): flags.append("qa_violation")
        prior_review = prior_queue.get(row["source_file"], {})
        prior_flags = [x for x in prior_review.get("flags", "").split("|") if x]
        for flag in prior_flags:
            if flag not in flags:
                flags.append(flag)
        if flags or prior_review.get("reviewer_decision", "").strip() or prior_review.get("reviewer_note", "").strip():
            queue.append({"source_file": row["source_file"], "mr_id": row["mr_id"], "linkage_evidence_quote": row["linkage_evidence_quote"], "assigned_codes": row["linkage_modalities"], "flags": "|".join(flags), "reviewer_decision": prior_review.get("reviewer_decision", ""), "reviewer_note": prior_review.get("reviewer_note", "")})
    pd.DataFrame(queue, columns=["source_file", "mr_id", "linkage_evidence_quote", "assigned_codes", "flags", "reviewer_decision", "reviewer_note"]).to_csv(output / "manual_review_queue.csv", index=False, encoding="utf-8-sig")
    review_count = sum(bool(x.get("reviewer_decision", "").strip()) for x in queue)
    review_evidence_missing = sum("review_evidence_missing" in x.get("flags", "").split("|") for x in queue)
    summary = pd.DataFrame([{"metric": "files_processed", "value": len(rows)}, {"metric": "countries_covered", "value": len(grouped)}, {"metric": "qa_violations", "value": len(violations)}, {"metric": "language_validated_by", "value": "USER_CONFIRMED_OFFICIAL_LANGUAGES"}])
    with pd.ExcelWriter(output / "ac_phc_linkage.xlsx", engine="openpyxl") as writer:
        pd.DataFrame(rows, columns=FIELDS).to_excel(writer, sheet_name="by_mr", index=False)
        pd.DataFrame(country_rows, columns=country_fields).to_excel(writer, sheet_name="by_country", index=False)
        voc = pd.DataFrame([{"code": k, "label": v} for k, v in MODALITY_LABELS.items()]); voc.to_excel(writer, sheet_name="vocabulary", index=False)
        summary.to_excel(writer, sheet_name="qa_summary", index=False)
        pd.DataFrame([{ "extraction_model": row["extraction_model"], "extraction_prompt_version": row["extraction_prompt_version"], "extraction_run_id": row["extraction_run_id"], "extraction_timestamp_utc": row["extraction_timestamp_utc"] } for row in rows[:1]]).to_excel(writer, sheet_name="provenance", index=False)
    primary_counts = Counter(x["linkage_modality_primary"] for x in rows)
    nr = primary_counts.get("NOT_REPORTED", 0); nl = primary_counts.get("NO_LINKAGE", 0)
    low = [x for x in rows if x["linkage_confidence"] == "low"]
    text_report = read_csv(interim / "text_extraction_report.csv")
    thin = [x for x in text_report if str(x.get("thin_pdf", "False")).casefold() == "true"]
    qa = [
        "# AC/PHC linkage QA report", "", f"Files processed: {len(rows)} of {len(resolutions)}.",
        f"Countries covered: {len(grouped)}.", "", "## Input and method coverage", "",
        "- Extraction methods: " + ", ".join(f"{k} ({v})" for k, v in Counter(x["method"] for x in text_report).items()),
        "- Missing expected PDF sample: no `.pdf` file is present; the corpus contains one legacy `.doc` instead.",
        "- Missing modality note: `type_of_AC-PHC_linkage___MRs.docx` was not supplied; controlled vocabulary is reproduced in `reference/vocabularies.yaml` from the task specification.",
        "- Language reference: all rows use the user-supplied confirmed `country_official_languages_UN.csv` reference.",
        "", "## Primary modality distribution", "", "| Code | n |", "|---|---:|" ]
    qa += [f"| {code} | {primary_counts.get(code, 0)} |" for code in MODALITY_CODES]
    qa += ["", f"`NOT_REPORTED` ({nr}) and `NO_LINKAGE` ({nl}) are kept distinct: the former is source silence, while the latter requires an explicit denial of relationship/linkage.", f"Manual review decisions applied: {review_count}; evidence follow-up flags: {review_evidence_missing}.", "", "## Confidence", "", f"Low-confidence records: {len(low)}."]
    for row in low: qa.append(f"- `{row['source_file']}` — `{row['linkage_modalities']}` — {row['linkage_evidence_quote']}".rstrip())
    qa += ["", "## QA violations", "", f"Quarantined/flagged violations: {len(violations)}."]
    for v in violations: qa.append(f"- `{v['source_file']}` — {v['violation_type']}: {v['details']}")
    qa += ["", "## Open blockers and review rules", "", "- FAO ESS validation of the official-language reference is required before publishing language-based counts.", "- Human review queue includes low-confidence, `NOT_REPORTED`, and QA-flagged records.", "- Country selection retains the AC MR closest to 2020; if no AC MR exists, the available MR is retained.", "- The corpus scan found no French-language MR and no PDF MR, so those requested pilot strata could not be supplied."]
    (output / "qa_report.md").write_text("\n".join(qa) + "\n", encoding="utf-8")
    if violations:
        print(f"Assembly completed with {len(violations)} QA violation(s); see output/qa_violations.csv")


if __name__ == "__main__":
    main()
