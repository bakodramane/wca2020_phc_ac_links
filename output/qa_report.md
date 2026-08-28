# AC/PHC linkage QA report

Files processed: 103 of 103.
Countries covered: 93.

## Input and method coverage

- Extraction methods: docx_python-docx (102), doc_olefile_worddocument (1)
- Missing expected PDF sample: no `.pdf` file is present; the corpus contains one legacy `.doc` instead.
- Missing modality note: `type_of_AC-PHC_linkage___MRs.docx` was not supplied; controlled vocabulary is reproduced in `reference/vocabularies.yaml` from the task specification.
- Language reference: all rows are `PENDING_FAO_ESS`; language-based tables are release-blocked until FAO validation.

## Primary modality distribution

| Code | n |
|---|---:|
| AM_IN_PHC | 4 |
| MA_CORE_IN_PHC | 0 |
| AC_PHC_JOINT | 0 |
| SHARED_EA_CARTO | 8 |
| PHC_HH_LIST | 7 |
| COMMON_CONCEPTS | 0 |
| NO_LINKAGE | 44 |
| NOT_REPORTED | 40 |

`NOT_REPORTED` (40) and `NO_LINKAGE` (44) are kept distinct: the former is source silence, while the latter requires an explicit denial of relationship/linkage.

## Confidence

Low-confidence records: 40.
- `MR_Argentina_2018.docx` — `NOT_REPORTED` — NR
- `MR_Australia_2015.docx` — `NOT_REPORTED` — NR
- `MR_Bhutan_2022.docx` — `NOT_REPORTED` — NR
- `MR_Brazil_2017.docx` — `NOT_REPORTED` — NR
- `MR_Cambodia_2023.docx` — `NOT_REPORTED` — NR
- `MR_Canada_2016.docx` — `NOT_REPORTED` — NR
- `MR_Canada_2021.docx` — `NOT_REPORTED` — NR
- `MR_China_2016.doc` — `NOT_REPORTED` — NR
- `MR_El Salvador_2025.docx` — `NOT_REPORTED` — NR
- `MR_Fiji_2020.docx` — `NOT_REPORTED` — NR
- `MR_Gabon_2020.docx` — `NOT_REPORTED` — NR
- `MR_Ghana_2017.docx` — `NOT_REPORTED` — NR
- `MR_Grenada_2023.docx` — `NOT_REPORTED` — NR
- `MR_Honduras_2024.docx` — `NOT_REPORTED` — NR
- `MR_Iceland_2020.docx` — `NOT_REPORTED` — NR
- `MR_Iraq_2001.docx` — `NOT_REPORTED` — NR
- `MR_Israel_2017.docx` — `NOT_REPORTED` — NR
- `MR_Japan_2020.docx` — `NOT_REPORTED` — NR
- `MR_Jordan_2017.docx` — `NOT_REPORTED` — NR
- `MR_Korea_2020.docx` — `NOT_REPORTED` — NR
- `MR_Lao PDR_2019.docx` — `NOT_REPORTED` — NR
- `MR_Latvia_2020.docx` — `NOT_REPORTED` — NR
- `MR_Lesotho_2019.docx` — `NOT_REPORTED` — NR
- `MR_Mongolia_2022.docx` — `NOT_REPORTED` — NR
- `MR_Montenegro_2024.docx` — `NOT_REPORTED` — NR
- `MR_Morocco_2016.docx` — `NOT_REPORTED` — NR
- `MR_Nepal_2021.docx` — `NOT_REPORTED` — NR
- `MR_Norway_2020.docx` — `NOT_REPORTED` — NR
- `MR_Pakistan_2024.docx` — `NOT_REPORTED` — NR
- `MR_Palestine_2021.docx` — `NOT_REPORTED` — NR
- `MR_Poland_2020.docx` — `NOT_REPORTED` — NR
- `MR_Portugal_2019.docx` — `NOT_REPORTED` — NR
- `MR_Qatar_2021.docx` — `NOT_REPORTED` — NR
- `MR_Romania_2020.docx` — `NOT_REPORTED` — NR
- `MR_Serbia_2023.docx` — `NOT_REPORTED` — NR
- `MR_Tanzania_2020.docx` — `NOT_REPORTED` — NR
- `MR_Timor Leste_2019.docx` — `NOT_REPORTED` — NR
- `MR_Uruguay_2024.docx` — `NOT_REPORTED` — NR
- `MR_USA_2017.docx` — `NOT_REPORTED` — NR
- `MR_USA_2022.docx` — `NOT_REPORTED` — NR

## QA violations

Quarantined/flagged violations: 0.

## Open blockers and review rules

- FAO ESS validation of the official-language reference is required before publishing language-based counts.
- Human review queue includes low-confidence, `NOT_REPORTED`, and QA-flagged records.
- Country selection retains the AC MR closest to 2020; if no AC MR exists, the available MR is retained.
- The corpus scan found no French-language MR and no PDF MR, so those requested pilot strata could not be supplied.
