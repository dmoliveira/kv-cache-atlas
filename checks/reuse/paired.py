"""Export one matched comparison as JSON for an efficiency evaluator."""

import argparse
import json
from pathlib import Path

from panels import BASE, LETTERS, SUBSETS, numeric_answer


def pair(rows, candidate, divisor, numeric=False, subsets=()):
    """Spread shared setup over just the questions in this comparison."""
    table = {(r["index"], r["asked"], r["mode"]): r for r in rows}
    assert len({r["model"] for r in rows}) == 1
    assert len(rows) == len(table) == 180
    if candidate in SUBSETS:
        extra = {(r["index"], r["asked"], r["mode"]): r for r in subsets}
        assert len(extra) == len(subsets) == 240 and all(
            r["model"] == rows[0]["model"] for r in subsets
        )
        table.update(extra)
    offsets = (1, 2, 3) if candidate == "different" else (0,)

    def observations(rule):
        for i in range(3):
            for j in range(4):
                for offset in offsets:
                    k = (j + offset) % 4
                    selector = f"q{k}" if rule in ("same", "different") else rule
                    if rule == "routed":
                        mode = f"q{j}-16"
                    elif rule == "shared":
                        mode = "pool-4"
                    else:
                        mode = selector if selector in BASE else f"{selector}-{divisor}"
                    r = table[i, j, mode]
                    # Same-question selection serves one question per mask.
                    # Each cross-question mask serves three and pays for its probe once.
                    # A pool serves four, with a probe for each member.
                    probe = 0
                    assert r["input_sha256"] == table[i, j, "full"]["input_sha256"]
                    if rule in ("pool", "same", "shared", "routed") or (
                        rule in SUBSETS and LETTERS[j] in rule
                    ):
                        probe = r["question"]
                    if rule == "different" and offset == 1:
                        probe = table[i, k, "full"]["question"]
                    share = (
                        3
                        if len(offsets) == 3
                        else 1
                        if rule in ("same", "routed")
                        else 4
                    )
                    prepare = (r["probe_ms"] + r["rank_ms"] + r["setup_ms"]) / share
                    yield {
                        "task_id": f"{i}-{j}-{offset}",
                        "passed": numeric_answer(r["response"]) == r["target"]
                        if numeric
                        else bool(r["score"]),
                        "turns": 1,
                        "prompt_tokens": r["prefix"] + r["question"] + probe,
                        "cached_prompt_tokens": r["prefix"],
                        "completion_tokens": len(r["tokens"]),
                        "elapsed_seconds": (r["wall_ms"] + prepare) / 1000,
                    }

    return {
        "baseline": list(observations("shared" if candidate == "routed" else "full")),
        "candidate": list(observations(candidate)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument(
        "candidate",
        choices=("a4", "tq4", "same", "different", "pool", "tail", "routed", *SUBSETS),
        help="routed compares four dedicated 1/16 caches against one shared 1/4 cache. Letter groups need --subsets.",
    )
    parser.add_argument("--divisor", type=int, choices=(4, 16), default=4)
    parser.add_argument("--numeric", action="store_true", help="accept grouped commas")
    parser.add_argument("--subsets", type=Path, help="matching pair and triple run")
    args = parser.parse_args()
    if args.candidate in SUBSETS and not args.subsets:
        parser.error("use --subsets for a pair or triple")
    extra = (
        list(map(json.loads, args.subsets.read_text().splitlines()))
        if args.subsets
        else []
    )
    rows = list(map(json.loads, args.run.read_text().splitlines()))
    print(
        json.dumps(
            pair(rows, args.candidate, args.divisor, args.numeric, extra),
            allow_nan=False,
        )
    )
