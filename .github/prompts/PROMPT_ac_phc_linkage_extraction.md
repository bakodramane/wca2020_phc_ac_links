# Coding-agent prompt — AC/PHC coordination extraction and dashboard

> Paste everything below the horizontal rule into the coding agent (Claude Code or equivalent), with the repository as the working directory.

---

## 0. Role and objective

You are a data engineer working on the FAO Statistics Division's **WCA 2020 Global Review**. You have expertise in agricultural census methodology, structured LLM extraction, and reproducible Python pipelines.

**Objective.** Read all 103 Agricultural Census Metadata Reviews (MRs) in `data/`, determine for each one the **modality of coordination or linkage between the agricultural census (AC) and the population and housing census (PHC)**, and produce:

1. A tidy, auditable dataset (CSV + XLSX) with one row per MR, plus a country-level derived table.
2. A self-contained HTML dashboard with tables and charts describing the distribution of linkage modalities.
3. A QA report documenting coverage, unresolved cases, and every decision the pipeline could not make deterministically.

This dataset feeds a published FAO Global Review chapter. **Accuracy and traceability outrank completeness.** A cell marked `NR` with an honest reason is worth more than a plausible guess.

---

## 1. Working principles (non-negotiable)

- **No inference beyond the source.** Every substantive value must be supported by an explicit statement in the MR. Do not infer linkage from the fact that two censuses happened in adjacent years, from the census name, or from what is typical in the region.
- **Fail loudly.** If a required input is missing or malformed, stop with a clear error. Never silently continue with partial reference data or a fallback default.
- **Missing-data convention.** Use `NR` (not reported — the MR does not state it) and `NA` (not applicable — the concept does not apply to this record). Never leave a cell empty. Never write `None`, `null`, `nan`, or `-`.
- **Full provenance.** Every extracted field carries the source filename, the MR section number where the evidence sits, a verbatim evidence quote in the original language, the extracting model identifier, and the run timestamp.
- **Determinism first.** Anything that can be resolved by rule, lookup, or regex must be resolved that way. Reserve the LLM for genuine reading comprehension.
- **Single model stamp.** All 103 MRs must be extracted by the same model and the same prompt version. If you must re-run a subset, re-run all of them and record why.
- **Idempotence.** Re-running the pipeline on unchanged inputs must reproduce byte-identical outputs, apart from the run timestamp field.

---

## 2. Inputs

| Input | Location | Notes |
|---|---|---|
| Metadata Reviews (103) | `data/` | Mixed `.docx` and `.pdf`; mixed languages (EN/FR/ES and possibly others) |
| FAO membership and regions | `reference/fao_members.csv` | Columns: `iso3`, `m49`, `country_name_en`, `fao_membership_status`, `fao_region`, `un_subregion` |
| Linkage modality vocabulary | Section 3 below | Reproduced verbatim from the FAO note `type_of_AC-PHC_linkage___MRs.docx` |
| MR type vocabulary | Section 3 below | Same source |
| Official languages | `reference/country_official_languages.csv` | **Does not exist yet — see §5.3.** Must be created, sourced, and flagged for FAO validation |

Place `fao_members.csv` and the modality note in `reference/` and commit them, so the run is self-contained.

---

## 3. Controlled vocabularies

### 3.1 Modalities of AC and PHC coordination or linkage

Reproduce these exactly. Do not invent, merge, split, or rename categories. If a case genuinely does not fit, record it as `NR` and raise it in the QA report rather than stretching a category.

| Code | Label (use verbatim in outputs) | Definition (from the FAO note) |
|---|---|---|
| `AM_IN_PHC` | Agricultural Module (AM) in PHC | Inclusion of agriculture-related variables (crop, livestock, etc.) in the PHC |
| `MA_CORE_IN_PHC` | Modular Approach (MA) with Core Module (CM) in PHC | Inclusion of the core module of the AC in the PHC |
| `AC_PHC_JOINT` | Agricultural Census (AC) and PHC jointly conducted | AC completely combined with PHC |
| `SHARED_EA_CARTO` | Shared Enumeration Areas (EAs) / Cartographic Infrastructure | AC and PHC shared Enumeration Areas (EAs) and/or Cartographic Infrastructure |
| `PHC_HH_LIST` | Use of households list from PHC for AC | List of households from PHC used for AC |
| `COMMON_CONCEPTS` | Use of common concepts only | Use of common concepts only |
| `NO_LINKAGE` | No linking or coordination | No linking or coordination |
| `NOT_REPORTED` | Not reported (no information available) | Not reported (no information available) |

### 3.2 Type of MR

Determined from the **MR title**, not from the body text.

| Code | Label |
|---|---|
| `AC_MR` | Agricultural census (standalone or combined with a PHC) |
| `PHC_AM_MR` | PHC with agricultural module (not an agricultural census) |

---

## 4. Output schema

One row per MR file in `output/ac_phc_linkage.csv` and the matching sheet in `output/ac_phc_linkage.xlsx`.

### 4.1 Identification

| Column | Type | Rule |
|---|---|---|
| `mr_id` | str | Stable slug: `{iso3}_{census_reference_year}` (append `_b`, `_c` if a country has several MRs) |
| `source_file` | str | Filename as it appears in `data/` |
| `country_name_mr` | str | Country name exactly as written in the MR |
| `iso3` | str | Resolved against `fao_members.csv` (see §5.2) |
| `m49` | str | From `fao_members.csv`, zero-padded to 3 digits, stored as text |
| `country_name_en` | str | From `fao_members.csv` — the authoritative label for all outputs |
| `fao_region` | str | From `fao_members.csv` |
| `un_subregion` | str | From `fao_members.csv` |
| `fao_membership_status` | str | From `fao_members.csv` |

### 4.2 Census description

| Column | Type | Rule |
|---|---|---|
| `mr_type` | enum | `AC_MR` or `PHC_AM_MR` (§3.2) |
| `mr_title` | str | Full MR title as written |
| `census_name_original` | str | Official census name in the original language (e.g. *Recensement Général de l'Agriculture et de l'Élevage*) |
| `census_name_en` | str | English name or a faithful translation; mark `translated` in `census_name_en_source` |
| `census_name_en_source` | enum | `as_written` / `translated` |
| `census_reference_year` | int/str | Year the census results refer to. This is the WCA-round anchor |
| `census_reference_year_range` | str | Populate when the census spans two years (e.g. `2023/2024`), else `NA` |
| `enumeration_year_start` | int/str | Year fieldwork began |
| `enumeration_year_end` | int/str | Year fieldwork ended |
| `in_wca2020_round` | bool/str | `TRUE` if `census_reference_year` is between 2016 and 2025 inclusive, else `FALSE`; `NR` if the year is unknown |

Keep reference year and fieldwork year separate. They diverge often, and the WCA 2020 round is defined on the reference year.

### 4.3 Linkage — the core variables

| Column | Type | Rule |
|---|---|---|
| `phc_mentioned` | bool | `TRUE` if the MR refers to a PHC at all, in any context |
| `phc_name` | str | Name and year of the PHC referred to, if stated, else `NR` |
| `phc_year` | int/str | Year of the referenced PHC, else `NR` |
| `linkage_modalities` | str | **Multi-label.** Pipe-separated codes from §3.1 in canonical table order, e.g. `SHARED_EA_CARTO\|PHC_HH_LIST` |
| `linkage_modality_primary` | enum | Single code for headline tabulation, chosen by the precedence rule in §5.5 |
| `linkage_modality_primary_label` | str | The verbatim label matching the code |
| `n_modalities` | int | Count of codes in `linkage_modalities` |
| `linkage_evidence_quote` | str | Verbatim sentence(s) from the MR supporting the classification, original language, max ~400 characters |
| `linkage_evidence_section` | str | MR section number(s) where the evidence sits, e.g. `7` or `2;7` |
| `linkage_evidence_quote_en` | str | English gloss when the quote is not in English, else `NA` |
| `linkage_confidence` | enum | `high` / `medium` / `low` (§5.6) |
| `linkage_notes` | str | Free text for ambiguity, contradiction between sections, or a case that resisted the vocabulary; else `NA` |

### 4.4 Language

| Column | Type | Rule |
|---|---|---|
| `official_languages` | str | Pipe-separated official/national languages of the country, from `reference/country_official_languages.csv` |
| `official_language_primary` | str | First-listed official language, for single-variable tabulation |
| `mr_language` | enum | Language the MR document itself is written in — detected from the text, not assumed from the country |
| `language_source` | str | Citation key for the language reference row |

`mr_language` and `official_language_primary` are different variables and both are useful. Do not conflate them.

### 4.5 Provenance

| Column | Type | Rule |
|---|---|---|
| `extraction_model` | str | Full model identifier |
| `extraction_prompt_version` | str | Semantic version of the extraction prompt, e.g. `v1.0.0` |
| `extraction_run_id` | str | UUID or timestamp slug shared by all rows in a run |
| `extraction_timestamp_utc` | str | ISO 8601 |
| `source_char_count` | int | Characters of extracted text, to detect failed PDF parses |
| `manual_review_status` | enum | `pending` / `confirmed` / `corrected` — initialised to `pending`, never overwritten by a re-run (§7.3) |

---

## 5. Pipeline stages

Build the pipeline as discrete, individually runnable stages under `src/`, each writing to `interim/` so that a failure in a late stage does not force re-extraction.

### 5.1 Stage 1 — text extraction (`src/01_extract_text.py`)

- `.docx`: `python-docx`, capturing paragraphs **and tables** in document order. MR content frequently sits in tables.
- `.pdf`: `pdfplumber` or `pymupdf`. If extracted text is under 2 000 characters, treat the PDF as image-based, flag it in `interim/text_extraction_report.csv`, and stop — do not OCR silently without recording it.
- Preserve section headings and numbering; the downstream evidence-section field depends on them.
- Write one `.txt` per MR plus a `.json` sidecar holding a section map (`{section_number: {title, char_start, char_end}}`).

### 5.2 Stage 2 — country resolution (`src/02_resolve_country.py`)

- Match `country_name_mr` to `fao_members.csv` by exact match, then normalised match (casefold, strip diacritics and punctuation, drop leading articles).
- Maintain `reference/country_aliases.csv` (`alias`, `iso3`, `added_by`, `date`) for names that do not resolve. Seed it with the known FAO/UN divergences: United Republic of Tanzania, Côte d'Ivoire, Türkiye, Democratic Republic of the Congo vs Congo, Lao People's Democratic Republic, Viet Nam, Cabo Verde, Eswatini, Bolivia (Plurinational State of), Venezuela (Bolivarian Republic of), Iran (Islamic Republic of), Republic of Moldova, Netherlands (Kingdom of the), and the State of Palestine.
- **Do not fuzzy-match automatically.** Report unresolved names and wait for a human decision. A silent wrong country match corrupts the regional distribution.

### 5.3 Stage 3 — language reference (`src/03_build_language_reference.py`)

`fao_members.csv` carries no language column, so this reference must be created.

- Create `reference/country_official_languages.csv` with columns `iso3`, `official_languages` (pipe-separated), `source`, `source_url`, `retrieved_date`, `validated_by`, `validation_date`.
- Populate it from a single documented, citable source and record that source per row. Acceptable options, in order of preference: an FAO or UN internal reference list if one is available in the repo; otherwise a versioned open dataset with a stable URL.
- **Do not let the LLM generate this table from memory.** Language attribution is politically sensitive, it is often plural, and the distinction between official, national, and working languages matters.
- Set `validated_by` to `PENDING_FAO_ESS` for every row and surface this prominently in the QA report. Treat FAO sign-off as a release blocker for any language-based table in the published output.
- Where a country has several official languages, keep all of them and note in the dashboard that language-based counts using `official_language_primary` are indicative.

### 5.4 Stage 4 — candidate passage retrieval (`src/04_find_candidates.py`)

Before calling the LLM, locate the passages likely to carry linkage information. This improves recall on long documents and cuts cost.

- Always include MR sections **1** (historical outline), **2** (legal basis and organisation), **5** (scope and statistical unit), **7** (methodology, especially frame construction), and **12** (data reconciliation).
- Additionally, retrieve any paragraph matching a multilingual keyword set, at minimum:
  - EN: population and housing census, PHC, population census, enumeration area, EA, cartograph, household list(ing), sampling frame, jointly, simultaneous, core module, agricultural module, common concepts, national statistical office
  - FR: recensement général de la population et de l'habitat, RGPH, recensement de la population, zone de dénombrement, ZD, cartographie censitaire, liste des ménages, base de sondage, conjointement, module noyau, module agricole, concepts communs
  - ES: censo de población y vivienda, CPV, área de empadronamiento, cartografía, listado de hogares, marco de muestreo, conjuntamente, módulo agrícola, conceptos comunes
- Persist the retrieved candidates per MR so a reviewer can see what the model was shown.

### 5.5 Stage 5 — LLM extraction (`src/05_extract_linkage.py`)

- Use a **Pydantic v2** model mirroring §4, with `Literal` enums for every controlled field so that an out-of-vocabulary code raises a validation error rather than entering the dataset.
- One call per MR. Temperature 0. Structured output enforced.
- The extraction prompt must instruct the model to:
  - Work only from the supplied text.
  - Return `NOT_REPORTED` when the MR is silent on the AC/PHC relationship.
  - Return `NO_LINKAGE` **only** when the MR explicitly states that no coordination or linkage took place. Silence is `NOT_REPORTED`, never `NO_LINKAGE`. This distinction carries the analytical weight of the whole exercise and is the single most likely source of error.
  - Return every applicable modality, not just one. Shared cartography plus a household list from the PHC is two codes.
  - Apply `COMMON_CONCEPTS` only when the MR describes shared concepts, definitions, or classifications **and nothing operationally stronger**. The label ends in "only" and that is binding.
  - Quote verbatim evidence for each code assigned, and name the section it came from.
  - State when sections of the same MR contradict each other, rather than resolving the contradiction itself.
- **Precedence for `linkage_modality_primary`** (strongest operational integration wins):

  `AC_PHC_JOINT` > `MA_CORE_IN_PHC` > `AM_IN_PHC` > `PHC_HH_LIST` > `SHARED_EA_CARTO` > `COMMON_CONCEPTS` > `NO_LINKAGE` > `NOT_REPORTED`

  Apply this deterministically in Python after extraction. Do not ask the model to choose.
- **Mutual exclusivity rules**, enforced in Python:
  - `NOT_REPORTED` and `NO_LINKAGE` may each appear only alone.
  - `COMMON_CONCEPTS` may not co-occur with any of `AM_IN_PHC`, `MA_CORE_IN_PHC`, `AC_PHC_JOINT`, `SHARED_EA_CARTO`, `PHC_HH_LIST`.
  - Any violation fails the record into `output/qa_violations.csv` for human resolution rather than being auto-corrected.

### 5.6 Confidence rule

Assign deterministically after extraction:

- `high` — an explicit, unambiguous statement naming both censuses and the nature of the link.
- `medium` — the link is stated but the exact modality requires reading across two statements, or the MR is imprecise about which PHC.
- `low` — a single oblique mention, an apparent contradiction between sections, or a source with a thin `source_char_count`.

Every `low` record must appear in the QA report.

### 5.7 Stage 6 — assembly and country table (`src/06_assemble.py`)

- Join with `fao_members.csv` on `iso3` and with the language reference on `iso3`. **Inner-join failures are errors, not warnings.**
- Produce a second table `output/ac_phc_linkage_by_country.csv` with one row per country. Where a country has several MRs, keep the AC MR with the reference year closest to 2020, record the discarded MR IDs in `superseded_mr_ids`, and document the rule in the QA report.
- Write both tables to CSV (UTF-8 with BOM, for Excel on Windows) and to a single XLSX workbook with sheets: `by_mr`, `by_country`, `vocabulary`, `qa_summary`, `provenance`.

---

## 6. Dashboard (`src/07_build_dashboard.py`)

Produce **one self-contained HTML file** at `output/dashboard/ac_phc_linkage_dashboard.html`, with all data and libraries embedded, so it opens from a Dropbox folder with no server and no internet connection. Plotly offline or Vega-Lite with an inlined spec both work; state the choice in the README.

### 6.1 Denominator discipline

Put the governing denominator on screen, on every panel. Three populations exist in this dataset and conflating them would misstate the result:

- **All MRs** (103).
- **AC MRs** (`mr_type == 'AC_MR'`) — the population for the headline statement about countries that implemented an AC.
- **PHC-with-agricultural-module MRs** (`mr_type == 'PHC_AM_MR'`) — reported separately, since these countries did not conduct an AC.

Default every chart to the AC MR population and give the user a toggle. Show `n` in every chart subtitle.

### 6.2 Panels

1. **Coverage strip** — MRs processed, countries covered, AC vs PHC-module split, `NOT_REPORTED` share, low-confidence count, records pending manual review.
2. **Distribution of linkage modalities** — horizontal bar of `linkage_modality_primary`, counts and percentages, categories in canonical vocabulary order rather than sorted by frequency.
3. **Modality × FAO region** — 100 % stacked bar plus an absolute-count heatmap, with a companion cross-tabulation table showing raw counts and row percentages.
4. **Modality × UN subregion** — same treatment, collapsible.
5. **Modality × official language** — using `official_language_primary`, with a visible caveat that multilingual countries are represented by their first-listed language and that the language reference is pending FAO validation.
6. **Modality × census reference year** — stacked bars by year across 2016–2025, to show whether integration practice shifted through the round.
7. **Multi-modality view** — distribution of `n_modalities`, and a co-occurrence matrix of modality pairs. Many countries combine mechanisms and the single-code headline hides that.
8. **Country lookup table** — sortable, filterable, searchable, with columns for country, FAO region, census name, reference year, MR type, all modalities, primary modality, confidence, and the evidence quote in a hover or expandable cell. This table is what reviewers will actually use, so make the evidence reachable.
9. **QA panel** — unresolved country names, low-confidence records, mutual-exclusivity violations, thin text extractions, and the language-validation blocker.

### 6.3 Presentation rules

- UK English throughout. Oxford comma.
- Use FAO region labels exactly as they appear in `fao_members.csv`.
- Colourblind-safe palette; do not encode meaning by colour alone.
- Show percentages to one decimal place; never show a percentage without its `n`.
- No decorative chartjunk. Every element should answer a question a reviewer would ask.
- Footer: run ID, extraction model, prompt version, generation timestamp, and the validation status of the language reference.

---

## 7. Quality assurance

### 7.1 Automated gates (pipeline fails if any is breached)

- Row count equals the number of files in `data/`.
- Every `iso3` resolves in `fao_members.csv`.
- Every controlled field holds a value from its vocabulary.
- No empty cells anywhere; every gap is `NR` or `NA`.
- `linkage_modality_primary` is consistent with `linkage_modalities` under the precedence rule.
- Mutual-exclusivity rules hold, or the record is quarantined.
- Every non-`NOT_REPORTED` record carries a non-empty evidence quote, and that quote appears verbatim in the source text file. **Verify this by string search — it is the cheapest available hallucination check and it should be a hard gate.**

### 7.2 Report

`output/qa_report.md` covering: files processed and failed; extraction-method breakdown by file type; countries unresolved; modality distribution with `n`; `NOT_REPORTED` and `NO_LINKAGE` counts side by side with a note on how they were distinguished; confidence distribution; every `low`-confidence record listed with its quote; all quarantined records; and the open blockers.

### 7.3 Human review loop

- `output/manual_review_queue.csv` containing every record that is `low` confidence, `NOT_REPORTED`, quarantined, or otherwise flagged — with the file, the evidence, the assigned codes, and empty `reviewer_decision` and `reviewer_note` columns.
- A merge step that applies returned reviewer decisions and sets `manual_review_status` to `confirmed` or `corrected`, preserving the original machine value in `linkage_modalities_machine` so the correction rate is measurable.
- Never overwrite a `confirmed` or `corrected` row on a subsequent run.

---

## 8. Repository layout

```
.
├── data/                                   # 103 MRs (read-only)
├── reference/
│   ├── fao_members.csv
│   ├── country_aliases.csv
│   ├── country_official_languages.csv
│   └── vocabularies.yaml                   # §3, single source of truth
├── src/
│   ├── 01_extract_text.py
│   ├── 02_resolve_country.py
│   ├── 03_build_language_reference.py
│   ├── 04_find_candidates.py
│   ├── 05_extract_linkage.py
│   ├── 06_assemble.py
│   ├── 07_build_dashboard.py
│   ├── schema.py                           # Pydantic v2 models
│   └── prompts/linkage_extraction_v1.md
├── interim/                                # gitignored
├── output/
│   ├── ac_phc_linkage.csv
│   ├── ac_phc_linkage_by_country.csv
│   ├── ac_phc_linkage.xlsx
│   ├── qa_report.md
│   ├── qa_violations.csv
│   ├── manual_review_queue.csv
│   └── dashboard/ac_phc_linkage_dashboard.html
├── tests/
├── run_pipeline.py                         # orchestrates all stages
├── requirements.txt
└── README.md
```

---

## 9. Tests

Write `pytest` tests covering, at minimum:

- Precedence resolution for each modality combination, including all mutual-exclusivity violations.
- Country resolution against a fixture with three known aliases and one deliberately unresolvable name.
- `NR` / `NA` convention enforcement across a synthetic frame.
- Evidence-quote verbatim verification, with a fixture containing one hallucinated quote that must be caught.
- The `NO_LINKAGE` vs `NOT_REPORTED` decision, using three short synthetic MR excerpts: one explicitly denying coordination, one silent, and one mentioning the PHC for an unrelated reason.

---

## 10. Working method

- Run `pwd` at the start of every session to confirm the worktree.
- Before writing extraction code, read three MRs end to end — one English, one French, one PDF-sourced — and report back on where linkage information actually sits and how it is phrased. Adjust the candidate-retrieval keywords from what you find rather than from the list in §5.4 alone.
- Before the full 103-file run, extract a **10-MR pilot** spanning regions, languages, and both MR types. Present the results with evidence quotes for review, and wait for confirmation before proceeding. The pilot is where vocabulary mismatches surface cheaply.
- Diagnose before fixing. When a record looks wrong, explain the cause before changing code.
- Verify with `git status` and commit at the end of every session.

---

## 11. Raise, do not guess

Stop and ask rather than assuming, if:

- An MR describes a linkage mechanism that none of the eight categories fits.
- An MR covers a joint AC/PHC operation and it is unclear whether `AC_PHC_JOINT` or `MA_CORE_IN_PHC` applies.
- A country has multiple MRs and the selection rule in §5.7 produces a questionable result.
- The MR references a PHC from a different decade, so the relevance of the "linkage" is doubtful.
- A country's official language is contested or the source disagrees with FAO practice.
- The MR title does not clearly map to one of the two MR types.

Log each of these in the QA report with your recommendation and your reasoning, and continue with the remaining files.
