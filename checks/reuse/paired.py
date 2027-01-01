"""Export one matched comparison as JSON for an efficiency evaluator."""

import argparse
import json
from pathlib import Path

from panels import BASE, numeric_answer


def pair(rows, candidate, divisor, numeric=False):
    """Spread shared setup over just the questions in this comparison."""
    table = {(r["index"], r["asked"], r["mode"]): r for r in rows}
    assert len({r["model"] for r in rows}) == 1
    assert len(rows) == len(table) == 180
    offsets = (1, 2, 3) if candidate == "different" else (0,)

    def observations(rule):
        for i in range(3):
            for j in range(4):
                for offset in offsets:
                    k = (j + offset) % 4
                    selector = f"q{k}" if rule in ("same", "different") else rule
                    mode = selector if selector in BASE else f"{selector}-{divisor}"
                    r = table[i, j, mode]
                    # Same-question selection serves one question per mask.
                    # Each cross-question mask serves three and pays for its probe once.
                    # A pool serves four, with a probe for each member.
                    probe = 0
                    if rule in ("pool", "same"):
                        probe = r["question"]
                    if rule == "different" and offset == 1:
                        probe = table[i, k, "full"]["question"]
                    share = 3 if len(offsets) == 3 else 1 if rule == "same" else 4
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
        "baseline": list(observations("full")),
        "candidate": list(observations(candidate)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument(
        "candidate", choices=("a4", "tq4", "same", "different", "pool", "tail")
    )
    parser.add_argument("--divisor", type=int, choices=(4, 16), default=4)
    parser.add_argument("--numeric", action="store_true", help="accept grouped commas")
    args = parser.parse_args()
    rows = list(map(json.loads, args.run.read_text().splitlines()))
    print(
        json.dumps(
            pair(rows, args.candidate, args.divisor, args.numeric), allow_nan=False
        )
    )
