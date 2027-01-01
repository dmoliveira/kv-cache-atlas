"""Measure the pinned 18 document questions on one checkpoint."""

import argparse
from pathlib import Path

from document_qa import COUNT, INPUT, TASKS, extended, measure
from measure_reuse import run

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    for arg in ("model", "prompts", "output"):
        p.add_argument(arg, type=Path)
    p.add_argument(
        "--extended", action="store_true", help="rerun six questions at 128 tokens"
    )
    args = p.parse_args()
    run(
        args,
        extended if args.extended else measure,
        input_hash=INPUT,
        documents=len(TASKS) * COUNT,
        task="document_qa",
    )
