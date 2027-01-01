"""Export matched observations for two policies on the same eight-question panel."""

import argparse
import json
from pathlib import Path

from budget import CONDITIONS, EXTRA, FORMATS, GUIDES, LABELS
from panels import numeric_answer

COMPARISONS = [
    *(("full", mode) for mode in CONDITIONS if mode != "full"),
    ("tq4", "tq42"),
    ("a4", "tq42"),
    ("tile-4", "tq42"),
    ("tile-4", "tile-16"),
    ("tq3", "tq42"),
    ("tq3", "tq24"),
    ("tq24", "tq42"),
    *((f"pool-{d}", f"{m}-{d}") for d in (4, 16) for m in ("reserve", "tile")),
    *((f"reserve-{d}", f"tile-{d}") for d in (4, 16)),
]


EXTRA_PAIRS = [
    *(("full", m) for m in EXTRA),
    ("tq34", "tq43"),
    ("tq23", "tq32"),
    ("tq3", "tq43"),
    ("tq3", "tq34"),
    ("tq2", "tq32"),
    ("tq2", "tq23"),
    ("tq42", "tq43"),
]
ALL = CONDITIONS + list(EXTRA)


def pair_budget(rows, baseline, candidate, strict=False):
    table = {(r["index"], r["asked"], r["mode"]): r for r in rows}
    tasks = [(i, j) for i in range(3) for j in range(len(LABELS))]
    assert len({r["model"] for r in rows}) == 1
    modes = {r["mode"] for r in rows}
    assert modes in (set(CONDITIONS), set(ALL))
    assert len(rows) == len(table) == len(tasks) * len(modes)

    def matched(mode):
        for i, j in tasks:
            r = table[i, j, mode]
            ref = table[i, j, baseline]
            assert (
                r["input_sha256"] == ref["input_sha256"]
                and r["target"] == ref["target"]
            )
            # Each selector's four disposable probes are charged once across eight answers.
            extra = (
                r["question"]
                if mode not in FORMATS and mode not in EXTRA and j < GUIDES
                else 0
            )
            setup = (r["probe_ms"] + r["rank_ms"] + r["setup_ms"]) / len(LABELS)
            yield {
                "task_id": f"{i}-{LABELS[j]}",
                "passed": bool(r["score"])
                if strict
                else numeric_answer(r["response"]) == r["target"],
                "turns": 1,
                "prompt_tokens": r["prefix"] + r["question"] + extra,
                "cached_prompt_tokens": r["prefix"],
                "completion_tokens": len(r["tokens"]),
                "elapsed_seconds": (r["wall_ms"] + setup) / 1000,
            }

    return {"baseline": list(matched(baseline)), "candidate": list(matched(candidate))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("baseline", choices=ALL)
    parser.add_argument("candidate", choices=ALL)
    parser.add_argument(
        "--strict", action="store_true", help="score uninterrupted digits only"
    )
    parser.add_argument(
        "--cross",
        type=Path,
        help="additional run filling in the four remaining bit pairs",
    )
    args = parser.parse_args()
    records = list(map(json.loads, args.run.read_text().splitlines()))
    if args.cross:
        records.extend(map(json.loads, args.cross.read_text().splitlines()))
    elif args.baseline in EXTRA or args.candidate in EXTRA:
        parser.error("supply --cross to compare an additional bit pair")
    print(
        json.dumps(
            pair_budget(records, args.baseline, args.candidate, args.strict),
            allow_nan=False,
        )
    )
