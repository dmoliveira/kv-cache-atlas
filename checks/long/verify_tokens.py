"""Offline cross-check of the committed prompt digests and generated text against the GGUF."""

import argparse
import json
from pathlib import Path

import tasks
from run import Native, validate


def check(tokenizer, directory):
    prefixes = {None: tasks.archive(tokenizer.encode)}
    for size in tasks.SIZES:
        prefixes[size] = tasks.archive(tokenizer.encode, short_for=size)
    seen = set()
    total = 0
    for file in sorted(directory.glob("*.jsonl")):
        for line in file.read_text().splitlines():
            r = json.loads(line)
            control = r.get("control_for")
            size = control or r["prefix"]
            prompt = prefixes[control]
            key = (r["mode"], size, bool(control))
            assert key not in seen, key
            seen.add(key)
            assert tasks.inputs(tokenizer.encode, size, prompt) == r["digest"], key
            for card, case in zip(tasks.cards(size), r["cases"], strict=True):
                assert card["key"] == case["key"]
                for j, (q, turn) in enumerate(
                    zip(card["questions"], case["turns"], strict=True)
                ):
                    n = len(tasks.suffix(tokenizer.encode, q, j))
                    assert n == turn["input_tokens"], (key, j)
                    assert not any(tokenizer.stop(t) for t in turn["tokens"])
                    assert tokenizer.text(turn["tokens"]) == turn["response"], (key, j)
                    total += 1
    assert len(seen) == 56 and total == 616
    print(f"Rebuilt {len(seen)} inputs and decoded {total} completions from token IDs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gguf", type=Path)
    parser.add_argument(
        "--runs", type=Path, default=Path(__file__).resolve().parent / "runs"
    )
    args = parser.parse_args()
    validate(args.gguf)
    tok = Native(args.gguf, 0, 0)
    try:
        check(tok, args.runs)
    finally:
        tok.close()
