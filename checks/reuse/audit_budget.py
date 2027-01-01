"""Re-create prompt hashes and decode saved answers on CPU. No weights required."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from budget import CONDITIONS, EXTRA, LABELS, requests
from panels import TASK
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "transfer"))
from protocol import INPUT_HASH


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def audit(model, folder, prompts, runs):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data = prompts.read_bytes()
    assert hashlib.sha256(data).hexdigest() == INPUT_HASH
    tokenizer = (folder / "tokenizer.json").read_bytes()
    manifest = json.loads((HERE.parent / "manifest.json").read_text())
    assert (
        hashlib.sha256(tokenizer).hexdigest()
        == manifest[model]["files"]["tokenizer.json"]["sha256"]
    )
    tok = Tokenizer.from_str(tokenizer.decode())
    panel = {}
    for case in json.loads(data):
        if case["task"] != TASK:
            continue
        prefix = tok.encode(case["prefix"], add_special_tokens=False).ids
        for j, (name, target, text) in enumerate(requests(case)):
            question = tok.encode(text, add_special_tokens=False).ids
            panel[case["index"], j] = (
                {
                    "model": model,
                    "source_id": case["source_id"],
                    "key": name,
                    "target": target,
                    "prefix": len(prefix),
                    "question": len(question),
                    "prefix_sha256": digest(prefix),
                    "question_sha256": digest(question),
                    "input_sha256": digest([prefix, question]),
                },
                prefix,
            )
    assert len(panel) == 3 * len(LABELS)
    for session, modes in (("budget", CONDITIONS), ("cross", EXTRA)):
        expected = {(i, j, m) for i, j in panel for m in modes}
        with (runs / f"{model}-{session}.jsonl").open() as stream:
            for line in stream:
                r = json.loads(line)
                i, j, m = r["index"], r["asked"], r["mode"]
                expected.remove((i, j, m))
                fields, prefix = panel[i, j]
                assert all(r[f] == v for f, v in fields.items()), (model, i, j, m)
                lo, hi = r["span"]
                assert 0 <= lo < hi <= len(prefix) and hi - lo == 7
                assert (
                    tok.decode(prefix[lo:hi], skip_special_tokens=False) == r["target"]
                )
                assert (
                    tok.decode(r["tokens"], skip_special_tokens=False) == r["response"]
                )
        assert not expected
        print(
            model,
            session,
            len(panel) * len(modes),
            "input hashes, target spans and raw answers verified",
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", choices=("vl4", "vl8"))
    p.add_argument("folder", type=Path)
    p.add_argument("prompts", type=Path)
    p.add_argument("--runs", type=Path, default=HERE / "runs")
    opts = p.parse_args()
    audit(opts.model, opts.folder, opts.prompts, opts.runs)
