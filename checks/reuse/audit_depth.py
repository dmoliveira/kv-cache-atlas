"""Independently check the six documents and every generated token, without MLX."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from budget import requests
from depth import INPUT, SCHEDULES
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "transfer"))
from audit_seeds import digest, sign_hash


def audit(key, folder, prompts, runs):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    source = prompts.read_bytes()
    assert hashlib.sha256(source).hexdigest() == INPUT
    raw = (folder / "tokenizer.json").read_bytes()
    spec = json.loads((HERE.parent / "manifest.json").read_text())[key]["files"][
        "tokenizer.json"
    ]
    assert hashlib.sha256(raw).hexdigest() == spec["sha256"]
    tok = Tokenizer.from_str(raw.decode())
    signs = [sign_hash(s) for s in (0, 1)]
    expected = {}
    names = set()
    for i, case in enumerate(json.loads(source)):
        assert case["index"] == i
        prefix = tok.encode(case["prefix"], add_special_tokens=False).ids
        for j, (name, target, text) in enumerate(requests(case)):
            question = tok.encode(text, add_special_tokens=False).ids
            expected[i, j] = (
                digest(prefix),
                digest([prefix, question]),
                len(prefix),
                len(question),
                name,
                target,
            )
            names.add((name, target))
    assert len(names) == len(expected) == 48
    pending = {(i, j, m) for i, j in expected for m in SCHEDULES}
    for line in runs.read_text().splitlines():
        r = json.loads(line)
        assert r["model"] == key
        i, j, m = r["index"], r["asked"], r["mode"]
        pending.remove((i, j, m))
        assert expected[i, j] == tuple(
            r[f]
            for f in (
                "prefix_sha256",
                "input_sha256",
                "prefix",
                "question",
                "key",
                "target",
            )
        )
        assert r["sign_hashes"] == ([] if m == "full" else signs)
        assert tok.decode(r["tokens"], skip_special_tokens=False) == r["response"]
    assert not pending
    print(key, "verified 48 prompt digests, sign vectors and 768 responses")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    p.add_argument("model", type=Path, help="Folder with tokenizer.json")
    p.add_argument("prompts", type=Path)
    p.add_argument("--runs", type=Path)
    args = p.parse_args()
    audit(
        args.key,
        args.model,
        args.prompts,
        args.runs or HERE / "runs" / f"{args.key}-depth.jsonl",
    )
