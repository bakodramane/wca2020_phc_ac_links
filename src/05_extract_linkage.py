from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from dotenv import load_dotenv

from common import ROOT, artifact_stem, clean_text, read_csv, section_for_position, split_sentences
from schema import LinkageExtraction, MODALITY_CODES, PRECEDENCE, MODALITY_LABELS, PRIMARY_COMBINATION_CODE

load_dotenv(ROOT / ".env")

PROMPT_VERSION = "v1.1.0"
KEY_RE = re.compile(r"population and housing census|population and household census|population inter[- ]census|population census|housing census|household census|\bphc\b|census of population|\bpic\b", re.I)
REVIEWED_DECISIONS = {x["source_file"]: x for x in read_csv(ROOT / "reference" / "reviewed_linkage_decisions.csv")}


def _title(text: str) -> str:
    return next((x.strip() for x in text.splitlines() if x.strip()), "NR")


def _years(value: str) -> list[int]:
    return [int(x) for x in re.findall(r"\b(?:19|20)\d{2}\b", value)]


def _mr_type(title: str) -> str:
    low = title.casefold()
    return "PHC_AM_MR" if ("population" in low and "census" in low and "module" in low) else "AC_MR"


def _census_fields(title: str) -> tuple[int | str, str, str, str]:
    years = _years(title)
    if not years:
        return "NR", "NA", "NR", "as_written"
    ref = str(years[-1])
    ranges = re.findall(r"\b(?:19|20)\d{2}\s*[/–—-]\s*(?:19|20)\d{2}\b", title)
    year_range = re.sub(r"\s+", "", ranges[0]).replace("–", "/").replace("—", "/").replace("-", "/") if ranges else "NA"
    title_word = re.search(r"\b(?:AGRICULTURAL|CENSUS|POPULATION|GENERAL|NATIONAL|RECENSEMENT)\b", title, flags=re.I)
    census_name = title[title_word.start():] if title_word else title
    census_name = re.sub(r"\s*[–—\-�]\s*metadata review\s*$", "", census_name, flags=re.I).strip()
    return int(ref), year_range, census_name, "as_written"


def _enumeration_years(text: str) -> tuple[int | str, int | str]:
    candidates = []
    for sentence in split_sentences(text):
        if re.search(r"fieldwork|enumeration period|data collection took|enumeration took|collection took place", sentence, re.I):
            candidates.extend(_years(sentence))
    if not candidates:
        return "NR", "NR"
    return min(candidates), max(candidates)


def _sentence_hits(text: str, pattern: str) -> list[tuple[int, str]]:
    hits = []
    for sentence in split_sentences(text):
        match = re.search(pattern, sentence, re.I | re.S)
        if match:
            pos = text.find(sentence)
            hits.append((pos, sentence))
    return hits


def _canonical_codes(raw_codes: list[str]) -> list[str]:
    codes = [x for x in PRECEDENCE if x in raw_codes]
    if "NO_LINKAGE" in codes:
        return ["NO_LINKAGE"]
    if "NOT_REPORTED" in codes:
        return ["NOT_REPORTED"]
    if "COMMON_CONCEPTS" in codes and len(codes) > 1:
        codes.remove("COMMON_CONCEPTS")
    return codes or ["NOT_REPORTED"]


def _canonical_quote(codes: list[str], model_quote: str, text: str) -> str:
    if codes == ["NOT_REPORTED"]:
        return "NR"
    if model_quote and model_quote != "NR" and model_quote in text:
        return model_quote[:400]
    patterns = {
        "AC_PHC_JOINT": r"jointly|simultaneously|in conjunction with|combined with|together with",
        "MA_CORE_IN_PHC": r"core module.*(?:population|housing|household).*census|(?:population|housing|household).*census.*core module",
        "AM_IN_PHC": r"(?:agricultural|agriculture).*module.*(?:population|housing|household).*census|(?:population|housing|household).*census.*(?:agricultural|agriculture).*module",
        "LINKED_MICRODATA": r"microdata|unit[- ]level|updated based on (?:information|info) provided by|individual records",
        "PHC_HH_LIST": r"(?:population|housing|household|PC|PHC).*?(?:household|family).*?(?:list|listing|frame)|(?:list|listing|frame).*?(?:PC|PHC|population|housing|household)",
        "SHARED_EA_CARTO": r"enumeration area|\bEA\b|\bEDs?\b.*?(?:PHC|population|housing|census)|cartograph|frame.*?(?:population|housing|household)|(?:population|housing|household).*?frame|census bureau|human resources|materials|resources",
        "COMMON_CONCEPTS": r"common concepts|shared concepts|common definitions|shared definitions|common classifications|shared classifications|concept of household|household.*?concept",
        "NO_LINKAGE": r"no direct linkage|no relationship|no coordination|not linked|without linkage|without coordination",
    }
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    relation = next((i for i, line in enumerate(lines) if re.search(r"relation to other censuses", line, re.I)), -1)
    ordered = lines[relation + 1:] + lines[:relation + 1] if relation >= 0 else lines
    for code in codes:
        for line in ordered:
            if re.search(patterns[code], line, re.I):
                return line[:400]
    return "NR"


def _linkage(text: str) -> tuple[list[str], str, str, str, str, str, str, bool]:
    # Do not let the MR title itself become evidence for a linkage modality.
    full_body = text.split("\n", 1)[1] if "\n" in text else text
    sentences = split_sentences(full_body)
    phc_sentences = [(text.find(s), s) for s in sentences if KEY_RE.search(s)]
    phc_mentioned = bool(KEY_RE.search(text))
    # For an AC MR, historical mentions of a census are not evidence about
    # the reviewed AC. Prefer the current-operation relation/frames passages;
    # PHC-with-module MRs are inherently about the current PHC and retain the
    # full body for module evidence.
    if _mr_type(_title(text)) == "AC_MR":
        relation = re.search(r"relation to other censuses", full_body, re.I)
        frames = re.search(r"\bframes?\b", full_body[relation.start():] if relation else full_body, re.I)
        if relation:
            body = full_body[relation.start():]
        elif frames:
            body = full_body[frames.start():]
        else:
            body = full_body
    else:
        body = full_body
    evidence: dict[str, tuple[int, str]] = {}

    def add(code: str, pattern: str, require_phc: bool = True) -> None:
        for pos, sentence in _sentence_hits(body, pattern):
            pos = text.find(sentence)
            if not require_phc or KEY_RE.search(sentence) or (phc_mentioned and re.search(r"frame|list|cartograph|enumeration area", sentence, re.I)):
                evidence.setdefault(code, (pos, sentence))
                return

    # Strong operational mechanisms first. These regexes require an explicit
    # sentence-level statement; nearby years or census names are not enough.
    add("AC_PHC_JOINT", r"(?:agricultural|farm|AC|census).*?(?:jointly|simultaneously|in conjunction with|combined with|together with).*?(?:population|housing|household).*?census|(?:population|housing|household).*?census.*?(?:jointly|simultaneously|in conjunction with|combined with|together with).*?(?:agricultural|farm).*?census")
    add("MA_CORE_IN_PHC", r"core module.*?(?:included|integrated|incorporated|within|inside|part of|in)\s+(?:the\s+)?(?:population|housing|household).*?(?:census|\bphc\b)|(?:population|housing|household).*?(?:census|\bphc\b).*?(?:included|integrated|incorporated).*?core module")
    add("AM_IN_PHC", r"(?:agricultural|agriculture).*?module.*?(?:(?:population|housing|household).*?census|\bphc\b)|(?:(?:population|housing|household).*?census|\bphc\b).*?(?:agricultural|agriculture).*?module")
    add("LINKED_MICRODATA", r"(?:link(?:ed|ing)?|integrat(?:ed|ion)|match(?:ed|ing)?)\s+(?:of\s+)?(?:the\s+)?(?:PHC\s+and\s+AC|population.*?census.*?and.*?agricultural.*?census).*?microdata|microdata.*?(?:link(?:ed|ing)?|integrat(?:ed|ion)|match(?:ed|ing)?)|unit[- ]level information.*?(?:census|PHC|AC)")
    add("PHC_HH_LIST", r"(?:population|housing|household).*?(?:census|\bphc\b).*?(?:household|farm|holding).*?(?:list|listing|frame)|(?:list|listing|frame).*?(?:from|of).*?(?:population|housing|household).*?(?:census|\bphc\b)")
    add("SHARED_EA_CARTO", r"(?:shared|common|same).*?(?:enumeration area|\bea\b|cartograph)|(?:enumeration area|\bea\b|cartograph).*?(?:shared|common|same).*?(?:population|housing|household).*?(?:census|\bphc\b)")
    add("SHARED_EA_CARTO", r"(?:enumeration area|\bea\b|cartograph).*?(?:provided|prepared|developed|used|from).*?(?:population|housing|household).*?(?:census|\bphc\b)|(?:population|housing|household).*?(?:census|\bphc\b).*?(?:provided|prepared|developed|used).*?(?:enumeration area|\bea\b|cartograph)")

    # Reviewed corpus decisions: the PHC-derived frame plus explicit EAs in
    # Angola, and the PIC-derived master frame in Viet Nam, are treated as
    # shared cartographic/frame infrastructure. The evidence remains the
    # source wording; the reviewed interpretation is recorded in notes.
    if re.search(r"population and household census.*?sampling frame", text, re.I | re.S) and re.search(r"enumeration area", text, re.I):
        ea_hits = _sentence_hits(body, r"enumeration area")
        if ea_hits:
            evidence.setdefault("SHARED_EA_CARTO", (text.find(ea_hits[0][1]), ea_hits[0][1]))
    if re.search(r"population inter[- ]census.*?(?:construction of|master).*?frame", text, re.I | re.S):
        pic_hits = _sentence_hits(body, r"population inter[- ]census|\bpic\b")
        if pic_hits:
            evidence.setdefault("SHARED_EA_CARTO", (text.find(pic_hits[0][1]), pic_hits[0][1]))

    # A list of EAs is cartographic infrastructure, not a household list.
    # Where one sentence explicitly contains both EAs and household lists,
    # retain both labels as required by the multi-label vocabulary.
    hh = evidence.get("PHC_HH_LIST")
    if hh and re.search(r"enumeration area|\bea\b", hh[1], re.I) and not re.search(r"household.*(?:list|listing)|(?:list|listing).*household", hh[1], re.I):
        del evidence["PHC_HH_LIST"]

    # Explicit negation is distinct from silence.
    add("NO_LINKAGE", r"(?:no|without)\s+(?:link(?:age|ing)?|coordination|relationship|relation)\s+(?:with|to|between)|no relationship with other censuses|not coordinated|not linked", require_phc=False)

    if not any(x in evidence for x in ("AC_PHC_JOINT", "MA_CORE_IN_PHC", "AM_IN_PHC", "LINKED_MICRODATA", "PHC_HH_LIST", "SHARED_EA_CARTO", "NO_LINKAGE")):
        add("COMMON_CONCEPTS", r"common concepts|shared concepts|common definitions|shared definitions|common classifications|shared classifications")

    if not evidence:
        evidence["NOT_REPORTED"] = (0, "NR")

    # Keep canonical order and enforce the vocabulary's exclusivity before
    # Pydantic validation. Violations are retained in notes by the caller.
    codes = [code for code in PRECEDENCE if code in evidence]
    if "NO_LINKAGE" in codes and len(codes) > 1:
        codes = ["NO_LINKAGE"]
    if "NOT_REPORTED" in codes and len(codes) > 1:
        codes.remove("NOT_REPORTED")
    if "COMMON_CONCEPTS" in codes and len(codes) > 1:
        codes.remove("COMMON_CONCEPTS")
    chosen = evidence[codes[0]]
    quote = chosen[1][:400]
    section = str(section_for_position({}, chosen[0]))
    # Section lookup is supplied by the caller after this function; return the
    # source position for an exact quote check.
    return codes, quote, section, "NR", "NR", "NA", "NR", phc_mentioned


def extract_offline(source_file: str, text: str, sections: dict) -> dict:
    title = _title(text)
    country = "NR"
    # The title starts with the country; country resolution supplies the exact
    # MR spelling in the calling function.
    ref, year_range, census_original, name_source = _census_fields(title)
    codes, quote, _, _, _, _, _, phc_mentioned = _linkage(text)
    quote_pos = text.find(quote) if quote != "NR" else -1
    evidence_section = section_for_position(sections, quote_pos) if quote_pos >= 0 else "NR"
    phc_sentence = next((s for s in split_sentences(text) if KEY_RE.search(s)), "")
    phc_years = _years(phc_sentence)
    phc_name = clean_text(phc_sentence[:220]) if phc_sentence else "NR"
    phc_year = phc_years[-1] if phc_years else "NR"
    start, end = _enumeration_years(text)
    strong = codes[0] not in {"NOT_REPORTED", "NO_LINKAGE"}
    confidence = "high" if strong and any(re.search(x, quote, re.I) for x in ["population", "housing", "household", "PHC"]) else ("low" if len(text) < 2000 or codes[0] == "NOT_REPORTED" else "medium")
    notes = "NA"
    if source_file == "MR_Angola_2019.docx" and "SHARED_EA_CARTO" in codes:
        notes = "Reviewed decision: PHC-derived frame and PHC enumeration areas were used; household list was updated within those areas."
    if source_file == "MR_VietNam_2016.docx" and "SHARED_EA_CARTO" in codes:
        notes = "Reviewed decision: Population Inter-Census (PIC) 2014 master frame was used to construct the AC frame."
    return {
        "mr_title": title, "mr_type": _mr_type(title), "census_name_original": census_original,
        "census_name_en": census_original, "census_name_en_source": name_source,
        "census_reference_year": ref, "census_reference_year_range": year_range,
        "enumeration_year_start": start, "enumeration_year_end": end,
        "phc_mentioned": phc_mentioned, "phc_name": phc_name, "phc_year": phc_year,
        "linkage_modalities": codes, "linkage_evidence_quote": quote,
        "linkage_evidence_section": evidence_section, "linkage_evidence_quote_en": "NA",
        "linkage_notes": notes, "linkage_confidence": confidence,
    }


def extract_llm(text: str, candidates: dict, model: str) -> dict:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("LLM mode requires the openai package") from exc
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("LLM mode requires OPENAI_API_KEY")
    client = OpenAI()
    prompt = (ROOT / "src" / "prompts" / "linkage_extraction_v1.md").read_text(encoding="utf-8")
    response = client.beta.chat.completions.parse(
        model=model,
        messages=[{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps({"text": text, "candidates": candidates}, ensure_ascii=False)}],
        response_format=LinkageExtraction,
    )
    parsed = response.choices[0].message.parsed
    if parsed is None:
        raise RuntimeError("LLM returned no structured record")
    return parsed.model_dump()


def apply_reviewed_decisions(source_file: str, text: str, sections: dict, result: dict) -> dict:
    """Apply explicit human-reviewed decisions consistently in both modes."""
    if source_file not in REVIEWED_DECISIONS:
        return result
    if source_file == "MR_Angola_2019.docx" and not (re.search(r"population and household census.*?sampling frame", text, re.I | re.S) and re.search(r"enumeration area", text, re.I)):
        return result
    if source_file == "MR_VietNam_2016.docx" and not re.search(r"population inter[- ]census.*?(?:construction of|master).*?frame", text, re.I | re.S):
        return result
    phrase = r"enumeration area" if source_file == "MR_Angola_2019.docx" else r"population inter[- ]census|\bpic\b"
    sentence = next((s for s in split_sentences(text) if re.search(phrase, s, re.I)), "")
    result["linkage_modalities"] = ["SHARED_EA_CARTO"]
    result["linkage_evidence_quote"] = sentence[:400] if sentence else "NR"
    pos = text.find(result["linkage_evidence_quote"]) if result["linkage_evidence_quote"] != "NR" else -1
    result["linkage_evidence_section"] = section_for_position(sections, pos) if pos >= 0 else "NR"
    result["linkage_confidence"] = "medium"
    result["linkage_notes"] = "Reviewed decision: " + REVIEWED_DECISIONS[source_file]["decision_note"]
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--interim", type=Path, default=ROOT / "interim")
    parser.add_argument("--mode", choices=["offline", "llm"], default="offline")
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", "offline-heuristic-v1"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    resolution = read_csv(args.interim / "country_resolution.csv")
    selected = resolution
    if args.only:
        selected = [x for x in selected if x["source_file"] in set(args.only)]
    if args.limit:
        selected = selected[:args.limit]
    out = args.interim / "extracted"
    out.mkdir(parents=True, exist_ok=True)
    if args.limit or args.only:
        for old in out.glob("*.json"):
            old.unlink()
    # Stable for unchanged source text, prompt version, and extraction mode;
    # only the timestamp is expected to vary between identical runs.
    digest = hashlib.sha256()
    for row in selected:
        digest.update(row["source_file"].encode("utf-8"))
        digest.update((args.interim / "text" / f"{artifact_stem(row['source_file'])}.txt").read_bytes())
    digest.update(f"{PROMPT_VERSION}|{args.mode}|{args.model}".encode("utf-8"))
    run_id = "run_" + digest.hexdigest()[:16]
    timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    for row in selected:
        source_file = row["source_file"]
        key = artifact_stem(source_file)
        txt_path = args.interim / "text" / f"{key}.txt"
        sections_path = args.interim / "text" / f"{key}.sections.json"
        text = txt_path.read_text(encoding="utf-8", errors="replace")
        sections = json.loads(sections_path.read_text(encoding="utf-8")) if sections_path.exists() else {}
        candidate_path = args.interim / "candidates" / f"{key}.json"
        candidates = json.loads(candidate_path.read_text(encoding="utf-8")) if candidate_path.exists() else {}
        result = extract_llm(text, candidates, args.model) if args.mode == "llm" else extract_offline(source_file, text, sections)
        result = apply_reviewed_decisions(source_file, text, sections, result)
        result.update({"country_name_mr": row["country_name_mr"], "source_file": source_file, "iso3": row["iso3"],
                       "extraction_model": args.model, "extraction_prompt_version": PROMPT_VERSION,
                       "extraction_run_id": run_id, "extraction_timestamp_utc": timestamp,
                       "source_char_count": len(text), "manual_review_status": "pending"})
        # The deterministic headline fields are set here, not by the model.
        result["linkage_modalities"] = _canonical_codes(result["linkage_modalities"])
        if not result["linkage_modalities"] or any(x not in MODALITY_CODES for x in result["linkage_modalities"]):
            raise SystemExit(f"Out-of-vocabulary/empty modalities for {source_file}")
        try:
            parsed = LinkageExtraction.model_validate({k: v for k, v in result.items() if k in LinkageExtraction.model_fields})
        except ValidationError as exc:
            raise SystemExit(f"Schema validation failed for {source_file}: {exc}")
        result.update(parsed.model_dump())
        result["linkage_modalities"] = _canonical_codes(result["linkage_modalities"])
        result["linkage_evidence_quote"] = _canonical_quote(result["linkage_modalities"], result.get("linkage_evidence_quote", "NR"), text)
        quote_pos = text.find(result["linkage_evidence_quote"]) if result["linkage_evidence_quote"] != "NR" else -1
        result["linkage_evidence_section"] = section_for_position(sections, quote_pos) if quote_pos >= 0 else "NR"
        result["linkage_modality_primary"] = PRIMARY_COMBINATION_CODE if len(result["linkage_modalities"]) >= 2 else result["linkage_modalities"][min(range(len(result["linkage_modalities"])), key=lambda i: PRECEDENCE.index(result["linkage_modalities"][i]))]
        result["linkage_modality_primary_label"] = MODALITY_LABELS[result["linkage_modality_primary"]]
        result["n_modalities"] = len(result["linkage_modalities"])
        (out / f"{key}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.limit or args.only:
        print(f"Extracted {len(selected)} pilot/subset record(s) into {out}")


if __name__ == "__main__":
    main()
