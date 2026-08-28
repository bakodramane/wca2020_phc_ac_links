# WCA 2020 AC/PHC linkage extraction

This repository contains a staged, auditable pipeline for extracting the
coordination or linkage modality between agricultural censuses (ACs) and
population and housing censuses (PHCs) from Agricultural Census Metadata
Reviews.

Run the full offline, deterministic pilot/extraction with:

```text
python run_pipeline.py --mode offline
```

For the required structured LLM extraction, set `OPENAI_API_KEY` and
`OPENAI_MODEL`, install the requirements, and run with `--mode llm`. The
offline mode is explicitly labelled `offline-heuristic-v1` and is intended for
QA and pilot work, not as a substitute for the publication extraction model.

Stages write text, section maps, candidate passages, and extracted records to
`interim/`. Final CSV/XLSX outputs, QA reports, the manual review queue, and a
self-contained dashboard are written to `output/`. The dashboard uses embedded
data and vanilla JavaScript/CSS, so it does not require a server or internet
connection.

The language reference is sourced by `src/03_build_language_reference.py` from
a pinned `mledoze/countries` commit's `languages` field and is marked
`PENDING_FAO_ESS` until FAO validation. The source modality note was not present in the supplied
repository; its vocabulary is reproduced in `reference/vocabularies.yaml` from
the task specification and this is recorded in QA.
