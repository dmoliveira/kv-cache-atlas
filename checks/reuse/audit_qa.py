"""Replay all prompt tokens, references and answers without loading weights."""

import argparse
import hashlib
import json
from pathlib import Path

from audit_move import HERE, digest
from document_qa import EXTENDED, INPUT, RETEST, grade
from move import MODES
from tokenizers import Tokenizer


def verify(key, folder, prompts, runs, replay=None):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raw = prompts.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INPUT
    spec = json.loads((HERE.parent / "manifest.json").read_text())[key]["files"][
        "tokenizer.json"
    ]
    tok = (folder / "tokenizer.json").read_bytes()
    assert hashlib.sha256(tok).hexdigest() == spec["sha256"]
    tokenizer = Tokenizer.from_str(tok.decode())
    rows = iter(map(json.loads, runs.read_text().splitlines()))
    decoded = []
    for i, c in enumerate(json.loads(raw)):
        if replay and i not in RETEST:
            continue
        prefix, suffix = [
            tokenizer.encode(c[f], add_special_tokens=False).ids
            for f in ("prefix", "suffix")
        ]
        for j in range(len(MODES)):
            r = next(rows)
            assert r["cap"] == (EXTENDED if replay else 32)
            if replay:
                decoded.append(
                    [
                        i,
                        r["mode"],
                        tokenizer.decode(r["tokens"][:64], skip_special_tokens=False),
                    ]
                )
            assert (r["model"], r["index"], r["mode"], r["order"]) == (
                key,
                i,
                MODES[(i + j) % 3],
                j,
            )
            assert (r["key"], r["target"], r["query"], r["dataset"]) == (
                c["source_id"],
                c["targets"],
                c["query"],
                c["dataset"],
            )
            assert (r["prefix"], r["question"]) == (len(prefix), len(suffix))
            assert (
                digest(prefix) == r["prefix_sha256"]
                and digest([prefix, suffix]) == r["input_sha256"]
            )
            assert (
                tokenizer.decode(r["tokens"], skip_special_tokens=False)
                == r["response"]
            )
            assert grade(r["response"], c["targets"]) == (r["score"], r["exact"])
    assert next(rows, None) is None
    if replay:
        with replay.open("x") as out:
            json.dump(decoded, out, indent=2, ensure_ascii=False)
            out.write("\n")
    print(key, "verified document inputs, references and responses.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    for arg in ("folder", "prompts", "runs"):
        p.add_argument(arg, type=Path)
    p.add_argument(
        "--replay", type=Path, help="audit extended rows and write 64-token decodes"
    )
    verify(**vars(p.parse_args()))
