"""Export matched task, lookup or output-limit records for an independent evaluator."""

import argparse
import json
from pathlib import Path

from build import build
from depth_data import depth_pairs
from move_data import move_pairs
from seed_data import pair_runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="unused output directory")
    group = p.add_mutually_exclusive_group()
    group.add_argument(
        "--move", action="store_true", help="export controlled position comparisons"
    )
    group.add_argument(
        "--depth", action="store_true", help="export layer placement comparisons"
    )
    args = p.parse_args()
    data = build()["move" if args.move else "depth" if args.depth else "seeds"]
    pairs = move_pairs if args.move else depth_pairs if args.depth else pair_runs
    args.folder.mkdir(parents=True, exist_ok=False)
    index = {}
    for summary, runs in pairs(data):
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
