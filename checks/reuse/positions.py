"""Locate each unique answer in the exact prefix seen by a Qwen decoder."""

import argparse
import hashlib
import json
from pathlib import Path

from depth import INPUT
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent


def locate(source, folder, model):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raw = source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INPUT
    docs = json.loads(raw)
    spec = json.loads((HERE.parent / "manifest.json").read_text())[model]["files"][
        "tokenizer.json"
    ]
    tok = (folder / "tokenizer.json").read_bytes()
    assert hashlib.sha256(tok).hexdigest() == spec["sha256"]
    tokenizer = Tokenizer.from_str(tok.decode())
    enc = [tokenizer.encode(d["prefix"], add_special_tokens=False) for d in docs]
    hashes = [
        hashlib.sha256(json.dumps(e.ids, separators=(",", ":")).encode()).hexdigest()
        for e in enc
    ]
    result = {}
    for line in (HERE / "runs" / f"{model}-depth.jsonl").read_text().splitlines():
        r = json.loads(line)
        i = r["index"]
        assert hashes[i] == r["prefix_sha256"] and len(enc[i].ids) == r["prefix"]
        text = docs[i]["prefix"]
        target = r["target"]
        assert text.count(target) == 1
        offset = text.index(target)
        token = enc[i].char_to_token(offset)
        assert enc[i].offsets[token][0] == offset
        v = [hashes[i], target, token]
        assert result.setdefault(r["input_sha256"], v) == v
    assert len(result) == 48
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("folder", type=Path)
    ap.add_argument("model", choices=("vl4", "vl8"))
    args = ap.parse_args()
    print(json.dumps(locate(**vars(args)), sort_keys=True, indent=2))
