"""Export matched task, lookup or output-limit records for an independent evaluator."""

import argparse
import json
from pathlib import Path

from build import build
from seed_data import pair_runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="unused output directory")
    args = p.parse_args()
    data = build()["seeds"]
    args.folder.mkdir(parents=True, exist_ok=False)
    index = {}
    for summary, runs in pair_runs(data):
        tag = "-".join(
            str(v) if v is not None else "na"
            for v in (
                summary[f]
                for f in (
                    "model",
                    "panel",
                    "baseline",
                    "baseline_seed",
                    "candidate",
                    "candidate_seed",
                )
            )
        )
        assert tag not in index
        index[tag] = summary
        (args.folder / f"{tag}.json").write_text(
            json.dumps(runs, allow_nan=False) + "\n"
        )
    (args.folder / "index.json").write_text(
        json.dumps(index, indent=2, allow_nan=False) + "\n"
    )
    print(f"Exported {len(index)} matched comparisons.")


if __name__ == "__main__":
    main()
