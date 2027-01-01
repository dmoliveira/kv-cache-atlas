"""Measure the pinned 18 document questions on one checkpoint."""

import argparse
from pathlib import Path

from document_qa import COUNT, INPUT, TASKS, measure
from measure_reuse import run

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    for arg in ("model", "prompts", "output"):
        p.add_argument(arg, type=Path)
    run(
        p.parse_args(),
        measure,
        input_hash=INPUT,
        documents=len(TASKS) * COUNT,
        task="document_qa",
    )
