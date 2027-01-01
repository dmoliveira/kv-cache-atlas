"""Export matched task, lookup or output-limit records for an independent evaluator."""

import argparse
import json
from pathlib import Path

from build import build
from depth_data import depth_pairs
from extended_data import extended_pairs
from live_data import live_pairs
from move_data import move_pairs
from qa_data import qa_pairs
from seed_data import pair_runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="unused output directory")
    group = p.add_mutually_exclusive_group()
    group.add_argument(
        "--move",
        action="store_const",
        const="move",
        dest="key",
        help="export controlled position comparisons",
    )
    group.add_argument(
        "--depth",
        action="store_const",
        const="depth",
        dest="key",
        help="export layer placement comparisons",
    )
    group.add_argument(
        "--live",
        action="store_const",
        const="live",
        dest="key",
        help="export natural and live numeric stop pairs",
    )
    group.add_argument(
        "--qa",
        action="store_const",
        const="qa",
        dest="key",
        help="compare document answers by exact match",
    )
    group.add_argument(
        "--extended",
        action="store_const",
        const="extended",
        dest="key",
        help="compare 32 and 128 output tokens",
    )
    args = p.parse_args()
    key = args.key or "seeds"
    data = build()[key]
    pairs = {
        "extended": extended_pairs,
        "qa": qa_pairs,
        "live": live_pairs,
        "move": move_pairs,
        "depth": depth_pairs,
        "seeds": pair_runs,
    }[key]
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
