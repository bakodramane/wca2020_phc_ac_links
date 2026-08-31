from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run(script: str, *args: str) -> None:
    command = [sys.executable, str(ROOT / "src" / script), *args]
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the AC/PHC linkage pipeline")
    parser.add_argument("--mode", choices=["offline", "llm"], default="offline")
    parser.add_argument("--pilot", type=int)
    args = parser.parse_args()
    run("01_extract_text.py")
    run("02_resolve_country.py")
    run("03_build_language_reference.py")
    run("04_find_candidates.py")
    extraction_args = ["--mode", args.mode]
    if args.pilot: extraction_args += ["--limit", str(args.pilot)]
    run("05_extract_linkage.py", *extraction_args)
    if not args.pilot:
        run("09_normalize_extracted.py")
        run("06_assemble.py")
        # Preserve and apply reviewer annotations, then rebuild all derived
        # deliverables from the reviewed rows.
        run("08_merge_review.py")
        run("06_assemble.py")
        run("07_build_dashboard.py")


if __name__ == "__main__":
    main()
