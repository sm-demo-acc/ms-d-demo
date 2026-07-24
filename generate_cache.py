"""CLI: (re)generate data/cached_results.json by running the real classifier
over the synthetic dataset.

Usage:
    LLM_BASE_URL=http://localhost:8080 python generate_cache.py [--limit N]

With a local llama.cpp server a full run over 80 emails takes a few minutes
(model and hardware dependent). Results are written incrementally after every
email, so an aborted run can be resumed — already-cached ids are skipped.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import config
import llm
from classifier import classify_email

DATA_DIR = Path(__file__).parent / "data"


def main() -> int:
    """Classify every email in the dataset and persist results keyed by id."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None, help="only process the first N emails")
    args = parser.parse_args()

    if not llm.server_reachable():
        print(f"ERROR: LLM server is not reachable at {config.LLM_BASE_URL}.", file=sys.stderr)
        return 1
    provider = llm.get_provider()

    with open(DATA_DIR / "synthetic_emails.json", encoding="utf-8") as f:
        emails = json.load(f)
    if args.limit:
        emails = emails[: args.limit]

    cache_path = DATA_DIR / "cached_results.json"
    results: dict[str, dict] = {}
    if cache_path.exists():
        results = json.loads(cache_path.read_text(encoding="utf-8"))

    for i, email in enumerate(emails, start=1):
        if email["id"] in results:
            print(f"[{i}/{len(emails)}] {email['id']} already cached, skipping")
            continue
        result = classify_email(email["subject"], email["body"], provider)
        results[email["id"]] = result.model_dump()
        cache_path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[{i}/{len(emails)}] {email['id']} -> {result.category} ({result.confidence:.2f})")
        time.sleep(config.RATE_LIMIT_DELAY_SECONDS)

    print(f"Done: {len(results)} results in {cache_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
