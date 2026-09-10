---
output:
  word_document: default
  html_document: default
---
# Metadata note: AC/PHC linkage database

## Purpose

This database summarizes the coordination and linkage mechanisms between agricultural censuses (ACs) and population and housing censuses (PHCs), based on Agricultural Census Metadata Reviews. It is intended for comparative review, evidence tracing, and preparation of country-level tables for the WCA 2020 programme.

## Coverage and grain

- The row-level table contains 103 metadata-review records covering 93 countries or areas.
- `ac_phc_linkage.csv` has one row per source metadata review, identified by `mr_id` and `source_file`.
- `ac_phc_linkage_by_country.csv` has one selected row per ISO3 country or area. An AC review is preferred, and the review closest to 2020 is selected when multiple reviews are available.
- The `by_country` sheet in `ac_phc_linkage.xlsx` is the manually checked country-level summary and is authoritative for country-level final values.

## Source material and processing

The source corpus contains 102 DOCX metadata reviews and one legacy DOC file. Text, section boundaries, candidate passages, and structured extraction records are retained in `interim/` for auditability. The 103 current extraction records were generated with `gpt-5.6-luna`; country-level manual decisions are retained as authoritative where they supersede the machine extraction.

## Linkage fields

`linkage_modalities` stores every applicable component code. The controlled vocabulary includes agricultural modules or core modules in the PHC, joint AC/PHC operations, shared enumeration areas and related infrastructure/resources, PHC household lists, common concepts, explicit no-linkage statements, and not reported. `LINKED_MICRODATA` denotes inclusion of unit-level information from one census in the other. When two or more component modalities apply, `MULTI_MODALITY_COMBINATION` is used as the primary headline code while the component codes remain in `linkage_modalities`.

`linkage_evidence_quote` is the source-language evidence passage, and `linkage_evidence_section` identifies its metadata-review section. `linkage_modalities_machine` is retained for comparison with the final reviewed modality where available. `manual_review_status` distinguishes pending, confirmed, and corrected records.

## Official-language reference

The fields `official_languages` and `official_language_primary` use the user-supplied confirmed reference `reference/country_official_languages_UN.csv`. The reference contains 202 unique ISO3 entries, matching the 202 rows in the FAO member reference, with no blank language values. The generated reference table records `USER_CONFIRMED_OFFICIAL_LANGUAGES` as its validation status.

## Quality and review status

The current deliverable has 0 structural or controlled-vocabulary violations. Four evidence follow-up items remain documented in `output/qa_violations.csv`: Cambodia and Portugal have manually assigned `NO_LINKAGE` without a source quote, while the Japan and United States manual quotes are not verbatim matches to the supplied source text. These items do not change the assigned country-level modalities but should be resolved before publication of evidence-based tables.

## Deliverables

- `ac_phc_linkage.csv`: row-level database.
- `ac_phc_linkage_by_country.csv`: selected country-level database.
- `ac_phc_linkage.xlsx`: workbook with `by_mr`, manually checked `by_country`, vocabulary, QA summary, and provenance sheets.
- `manual_review_queue.csv`: unresolved or traceability-focused review items and preserved reviewer annotations.
- `qa_report.md` and `qa_violations.csv`: quality checks and follow-up items.
- `dashboard/ac_phc_linkage_dashboard.html`: self-contained summary dashboard.

Last updated: 2026-08-31.
