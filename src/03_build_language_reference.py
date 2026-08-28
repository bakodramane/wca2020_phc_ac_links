from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from urllib.request import urlopen

from common import ROOT, read_csv

SOURCE_URL = "https://raw.githubusercontent.com/mledoze/countries/9eff32e4eef26715aa59d99b200127d1ef150e7a/countries.json"
SOURCE_KEY = "mledoze/countries languages field (official-language list)"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, default=ROOT / "reference")
    args = parser.parse_args()
    members = read_csv(args.reference / "fao_members.csv")
    try:
        with urlopen(SOURCE_URL, timeout=30) as response:
            countries = json.load(response)
    except Exception as exc:
        raise SystemExit(f"Could not retrieve the declared language source {SOURCE_URL}: {exc}")
    by_iso3 = {row.get("cca3"): row for row in countries if row.get("cca3")}
    retrieved = date.today().isoformat()
    rows = []
    for member in members:
        source = SOURCE_KEY
        source_url = SOURCE_URL
        source_row = by_iso3.get(member["iso3"])
        languages = list((source_row or {}).get("languages", {}).values())
        # The dataset represents language names as a mapping; preserve source
        # order and avoid duplicate display names.
        languages = list(dict.fromkeys(str(x).strip() for x in languages if str(x).strip()))
        rows.append({
            "iso3": member["iso3"],
            "official_languages": "|".join(languages) if languages else "NR",
            "source": source if languages else "NR_SOURCE_ROW_OR_LANGUAGE",
            "source_url": source_url,
            "retrieved_date": retrieved,
            "validated_by": "PENDING_FAO_ESS",
            "validation_date": "NR",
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
