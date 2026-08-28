from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from common import ROOT, artifact_stem, normalise_name, read_csv

KNOWN_ALIASES = {
    "United Republic of Tanzania": "TZA",
    "Côte d'Ivoire": "CIV",
    "Türkiye": "TUR",
    "Democratic Republic of the Congo": "COD",
    "Congo": "COG",
    "Lao People's Democratic Republic": "LAO",
    "Viet Nam": "VNM",
    "Cabo Verde": "CPV",
    "Eswatini": "SWZ",
    "Bolivia (Plurinational State of)": "BOL",
    "Venezuela (Bolivarian Republic of)": "VEN",
    "Iran (Islamic Republic of)": "IRN",
    "Republic of Moldova": "MDA",
    "Netherlands (Kingdom of the)": "NLD",
    "State of Palestine": "PSE",
    "I El Salvador": "SLV",
    "The Federated States of Micronesia": "FSM",
    "Netherlands": "NLD",
    "United Kingdom": "GBR",
    "VietNam": "VNM",
    "United States Virgin Islands": "VIR",
    "US Virgin Islands": "VIR",
    "Lao PDR": "LAO",
    "Viet Nam": "VNM",
}


def _country_from_title(title: str, filename: str) -> str:
    first = title.splitlines()[0].strip() if title.strip() else ""
    first = re.sub(r"\s+", " ", first)
    # Find the first census-title word rather than splitting on every hyphen:
    # country names such as Timor-Leste contain an internal hyphen.
    title_word = re.search(r"\b(?:AGRICULTURAL|CENSUS|POPULATION|GENERAL|NATIONAL|RECENSEMENT)\b", first, flags=re.I)
    if title_word:
        return re.sub(r"[\s–—\-�]+$", "", first[:title_word.start()]).strip()
    match = re.match(r"MR_(.+?)_\d{4}(?:\.\w+)?$", filename, flags=re.I)
    return match.group(1).replace("_", " ") if match else "NR"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--interim", type=Path, default=ROOT / "interim")
    parser.add_argument("--reference", type=Path, default=ROOT / "reference")
    args = parser.parse_args()
    members = read_csv(args.reference / "fao_members.csv")
    by_norm = {normalise_name(row["country_name_en"]): row for row in members}
    aliases_path = args.reference / "country_aliases.csv"
    if aliases_path.exists():
        aliases = read_csv(aliases_path)
        known = {normalise_name(x["alias"]) for x in aliases}
        for alias, iso3 in KNOWN_ALIASES.items():
            if normalise_name(alias) not in known:
                aliases.append({"alias": alias, "iso3": iso3, "added_by": "pipeline_seed", "date": "2026-08-28"})
        with aliases_path.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["alias", "iso3", "added_by", "date"])
            w.writeheader(); w.writerows(aliases)
    else:
        aliases = []
        for alias, iso3 in KNOWN_ALIASES.items():
            aliases.append({"alias": alias, "iso3": iso3, "added_by": "pipeline_seed", "date": "2026-08-28"})
        with aliases_path.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["alias", "iso3", "added_by", "date"])
            w.writeheader(); w.writerows(aliases)
    alias_map = {normalise_name(x["alias"]): x["iso3"] for x in aliases}
    rows, unresolved = [], []
    for txt in sorted((args.interim / "text").glob("*.txt")):
        source_file = txt.name.replace("__", ".", 1)  # first occurrence restores the original suffix separator
        # The exact filename is retained in the sidecar metadata below.
        candidates = list(args.data.glob(txt.name.replace("__", ".", 1)))
        if not candidates:
            candidates = [p for p in args.data.iterdir() if artifact_stem(p.name) == txt.stem]
        source_file = candidates[0].name if candidates else txt.stem
        title = txt.read_text(encoding="utf-8", errors="replace")[:1000]
        country = _country_from_title(title, source_file)
        key = normalise_name(country)
        row = {"source_file": source_file, "country_name_mr": country, "resolution_method": "NR", "iso3": "NR", "status": "unresolved"}
        if key in alias_map and alias_map[key] in {x["iso3"] for x in members}:
            row.update(iso3=alias_map[key], resolution_method="alias", status="resolved")
        elif key in by_norm:
            row.update(iso3=by_norm[key]["iso3"], resolution_method="exact_or_normalised", status="resolved")
        else:
            # A few source titles contain an extra series subtitle (for
            # example, "BHUTAN – INTEGRATED"). The filename's country token
            # is used only as this explicit, deterministic fallback.
            file_match = re.match(r"MR_(.+?)_\d{4}$", Path(source_file).stem, flags=re.I)
            file_key = normalise_name(file_match.group(1)) if file_match else ""
            file_aliases = {"lao pdr": "LAO", "vietnam": "VNM", "viet nam": "VNM"}
            if file_key in file_aliases and file_aliases[file_key] in {x["iso3"] for x in members}:
                row.update(iso3=file_aliases[file_key], resolution_method="explicit_filename_alias", status="resolved")
            elif file_key in by_norm:
                row.update(iso3=by_norm[file_key]["iso3"], resolution_method="explicit_filename_name", status="resolved")
            else:
                unresolved.append(country)
        rows.append(row)
    out = args.interim / "country_resolution.csv"
    args.interim.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["source_file", "country_name_mr", "resolution_method", "iso3", "status"])
        w.writeheader(); w.writerows(rows)
    if unresolved:
        raise SystemExit(f"Unresolved country names: {', '.join(sorted(set(unresolved)))}; see {out}")


if __name__ == "__main__":
    main()
