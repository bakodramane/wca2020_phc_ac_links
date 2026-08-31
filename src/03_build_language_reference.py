from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

from common import ROOT, read_csv

SOURCE_KEY = "country_official_languages_UN.csv (user-supplied confirmed reference)"
SOURCE_URL = "NR_LOCAL_ATTACHMENT"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, default=ROOT / "reference")
    parser.add_argument("--source-csv", type=Path, default=ROOT / "reference" / "country_official_languages_UN.csv")
    args = parser.parse_args()
    members = read_csv(args.reference / "fao_members.csv")
    source_rows = read_csv(args.source_csv)
    by_iso3 = {row["iso3"]: row for row in source_rows if row.get("iso3")}
    retrieved = date.today().isoformat()
    rows = []
    for member in members:
        source = SOURCE_KEY
        source_url = SOURCE_URL
        source_row = by_iso3.get(member["iso3"])
        languages = [x.strip() for x in (source_row or {}).get("UN_language_and_portuguese", "").split("|") if x.strip()]
        rows.append({
            "iso3": member["iso3"],
            "official_languages": "|".join(languages) if languages else "NR",
            "source": source if languages else "NR_SOURCE_ROW_OR_LANGUAGE",
            "source_url": source_url,
            "retrieved_date": retrieved,
            "validated_by": "USER_CONFIRMED_OFFICIAL_LANGUAGES",
            "validation_date": retrieved,
        })
    out = args.reference / "country_official_languages.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as fh:
        fields = ["iso3", "official_languages", "source", "source_url", "retrieved_date", "validated_by", "validation_date"]
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)
    missing = [x["iso3"] for x in rows if x["official_languages"] == "NR"]
    if missing:
        print(f"Language source has no language value for {len(missing)} FAO rows; retained NR: {', '.join(missing)}")


if __name__ == "__main__":
    main()
