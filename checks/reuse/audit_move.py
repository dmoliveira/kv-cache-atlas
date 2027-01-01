"""Replay tokenizer and document edits without loading the model."""

import argparse
import hashlib
import json
from pathlib import Path

from depth import INPUT
from field_stop import audit_boundary
from move import variants
from panels import FACT
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent


def digest(ids):
    return hashlib.sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()


def verify(folder, prompts, runs, key, live=False):
    runs = runs or HERE / "runs" / f"{key}-{'live' if live else 'move'}.jsonl"
    checkpoint = key
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raw = prompts.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INPUT
    data = json.loads(raw)
    spec = json.loads((HERE.parent / "manifest.json").read_text())[checkpoint]["files"][
        "tokenizer.json"
    ]
    tok = (folder / "tokenizer.json").read_bytes()
    assert hashlib.sha256(tok).hexdigest() == spec["sha256"]
    tokenizer = Tokenizer.from_str(tok.decode())
    rows = iter(map(json.loads, runs.read_text().splitlines()))
    for case in data[3:]:
        old = FACT.findall(case["prefix"])
        for s, c, qs, starts, modes in variants(case, tokenizer):
            new = FACT.findall(c["prefix"])
            assert sorted(new) == sorted(old)
            assert FACT.sub("", c["prefix"]) == FACT.sub("", case["prefix"])
            assert sum(a != b for a, b in zip(old, new, strict=True)) == (3 if s else 0)
            prefix = tokenizer.encode(c["prefix"], add_special_tokens=False).ids
            for mode in modes:
                for j, (label, value, q) in enumerate(qs):
                    for _ in range(2 if live else 1):
                        r = next(rows)
                        assert r["model"] == checkpoint
                        audit_boundary(tokenizer, r)
                        assert (r["index"], r["shift"], r["mode"], r["asked"]) == (
                            case["index"],
                            s,
                            mode,
                            j,
                        )
                        assert (r["key"], r["target"], r["target_token"]) == (
                            label,
                            value,
                            starts[j],
                        )
                        assert (
                            tokenizer.decode(prefix[starts[j] : starts[j] + 7]) == value
                        )
                        ids = tokenizer.encode(q, add_special_tokens=False).ids
                        assert (len(prefix), len(ids)) == (r["prefix"], r["question"])
                        assert (
                            digest(prefix) == r["prefix_sha256"]
                            and digest([prefix, ids]) == r["input_sha256"]
                        )
                        assert (
                            tokenizer.decode(r["tokens"], skip_special_tokens=False)
                            == r["response"]
                        )
    assert next(rows, None) is None
    if live:
        print(
            f"{key} checked nine prefixes, offsets, questions and 162 live responses."
        )
        return
    for line in (HERE / "runs" / f"{checkpoint}-depth.jsonl").read_text().splitlines():
        audit_boundary(tokenizer, json.loads(line))
    print("Checked all nine prefixes, offsets, questions and 81 responses.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", choices=("vl4", "vl8"), default="vl8")
    parser.add_argument("folder", type=Path)
    parser.add_argument("prompts", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--runs", type=Path, default=None)
    verify(**vars(parser.parse_args()))
