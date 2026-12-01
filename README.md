# WCA 2020 AC/PHC linkage extraction

This repository contains a staged, auditable pipeline for extracting the
coordination or linkage modality between agricultural censuses (ACs) and
population and housing censuses (PHCs) from Agricultural Census Metadata
Reviews.

## Scope and intended use

Designed for census methodologists, researchers and statistical offices examining census coordination across countries. The pipeline combines document extraction, structured coding, evidence tracking, quality checks and human review. Outputs are working analytical products; do not treat automated classifications as official findings without validation. Use only source documents you are authorised to process and share. LLM mode sends selected content to an external API; offline mode is a separate heuristic pilot, not equivalent to LLM extraction.

## Run the pipeline

Run the full offline, deterministic pilot/extraction with:

```text
python run_pipeline.py --mode offline
```

For the required structured LLM extraction, paste the key into the local
gitignored `.env` file, install the requirements, and run with `--mode llm`:

```text
OPENAI_API_KEY=your-key-here
OPENAI_MODEL=gpt-5.6-luna
```

The pipeline loads `.env` automatically. Alternatively, in PowerShell, set
the key in the same session that runs Python without printing or committing it:

```powershell
$key = Read-Host "Paste OpenAI API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", $key).Password
if ([string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY)) { throw "OPENAI_API_KEY is empty" }
python -c "import os; print('key visible:', bool(os.getenv('OPENAI_API_KEY')))"
$env:OPENAI_MODEL = "gpt-5.6-luna"
python -m pip install -r requirements.txt
python run_pipeline.py --mode llm
```

The key must be visible to the same Python process; setting it in another
terminal, or using an uninitialized `$key` variable, results in
`LLM mode requires OPENAI_API_KEY`. Clear it after the run with
`Remove-Item Env:OPENAI_API_KEY` and `Remove-Item Env:OPENAI_MODEL`. The
offline mode is explicitly labelled `offline-heuristic-v1` and is intended for
QA and pilot work, not as a substitute for the publication extraction model.

The review merge accepts the annotated `output/manual_review_queue.csv` and
preserves reviewer decisions across reruns. Multiple component modalities are
kept in `linkage_modalities` and receive the headline primary code
`MULTI_MODALITY_COMBINATION`; `LINKED_MICRODATA` means inclusion of unit-level
information in one census from the other.

Stages write text, section maps, candidate passages, and extracted records to
`interim/`. Final CSV/XLSX outputs, QA reports, the manual review queue, and a
self-contained dashboard are written to `output/`. The dashboard uses embedded
data and vanilla JavaScript/CSS, so it does not require a server or internet
connection.

The language reference is sourced by `src/03_build_language_reference.py` from
the confirmed `reference/country_official_languages_UN.csv` snapshot supplied
for this review. The source modality note was not present in the supplied
repository; its vocabulary is reproduced in `reference/vocabularies.yaml` from
the task specification and this is recorded in QA.

## Documentation and reuse

- [Controlled vocabularies](reference/vocabularies.yaml) describe the coding categories.
- The historical implementation brief is in [.github/prompts/](.github/prompts/); the runtime extraction template remains in `src/prompts/`.
- Report reproducible problems via [GitHub Issues](https://github.com/bakodramane/wca2020_phc_ac_links/issues), without attaching confidential source material.
- No repository-level licence is currently supplied. Public visibility alone does not grant permission to reuse or redistribute code, source documents or analytical outputs; confirm applicable rights with the maintainer and source publishers.
