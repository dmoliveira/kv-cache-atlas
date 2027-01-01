"""Rebuild both seed panels on CPU from the tokenizer and pinned prompts."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from protocol import INPUT_HASH, LIMIT, STEPS
from seed_design import CODECS, PANEL, SEEDS
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reuse"))
from budget import LABELS, requests
from panels import TASK


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def sign_hash(seed):
    # Re-create the 128-wide signs independently of Metal, using MLX-VLM 0.8.1's seed rule.
    rng = np.random.default_rng(seed + 128 * 7919)
    return hashlib.sha256(
        rng.choice([-1.0, 1.0], size=128).astype("<f4").tobytes()
    ).hexdigest()


def audit(key, folder, prompts, task_file, lookup_file):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    buf = prompts.read_bytes()
    assert hashlib.sha256(buf).hexdigest() == INPUT_HASH
    raw = (folder / "tokenizer.json").read_bytes()
    info = json.loads((HERE.parent / "manifest.json").read_text())[key]["files"][
        "tokenizer.json"
    ]
    assert hashlib.sha256(raw).hexdigest() == info["sha256"]
    tok = Tokenizer.from_str(raw.decode())

    def encode(text):
        return tok.encode(text, add_special_tokens=False).ids

    trace = encode(" Review each record in the archive and check the result.")[:STEPS]
    cases = {}
    lookups = {}
    anchors = {
        (r["index"], r["asked"]): r
        for r in map(
            json.loads,
            (HERE.parent / "reuse/runs" / f"{key}-budget.jsonl")
            .read_text()
            .splitlines(),
        )
        if r["mode"] == "full"
    }
    for case in json.loads(buf):
        i = case["index"]
        pre = encode(case["prefix"])
        q = encode(case["suffix"])
        cases[case["task"], i] = (
            digest([pre, q, trace]),
            len(pre),
            len(q),
            case["targets"],
        )
        if case["task"] == TASK:
            for j, (name, gold, text) in enumerate(requests(case)):
                question = encode(text)
                a = anchors[i, j]
                if j == 0:
                    assert question == q
                assert (name, gold) == (a["key"], a["target"])
                assert digest([pre, question]) == a["input_sha256"]
                lookups[i, j] = (a["input_sha256"], len(pre), len(question), name, gold)
    assert len(cases) == 18 and len(lookups) == 24
    signs = {s: [sign_hash(s), sign_hash(s + 1)] for s in SEEDS}
    assert len({h for pair in signs.values() for h in pair}) == 6
    for task, path in [(True, task_file), (False, lookup_file)]:
        if path is None:
            continue
        expected = (
            {(t, i, m, s) for t, i in cases for m, s in PANEL}
            if task
            else {
                (i, j, m, s)
                for i in range(3)
                for j in range(1, len(LABELS))
                for m in CODECS
                for s in SEEDS[1:]
            }
        )
        rows = list(map(json.loads, path.read_text().splitlines()))
        for r in rows:
            assert r["model"] == key
            i, m, s = r["index"], r["mode"], r["seed"]
            assert r["sign_hashes"] == signs.get(s, [])
            assert tok.decode(r["tokens"], skip_special_tokens=False) == r["response"]
            if task:
                expected.remove((r["task"], i, m, s))
                assert cases[r["task"], i] == (
                    r["digest"],
                    r["prefix"],
                    r["question"],
                    r["targets"],
                )
                assert (
                    tok.decode(r["tokens"][:LIMIT], skip_special_tokens=False)
                    == r["early"]
                )
            else:
                expected.remove((i, r["asked"], m, s))
                assert lookups[i, r["asked"]] == (
                    r["input_sha256"],
                    r["prefix"],
                    r["question"],
                    r["key"],
                    r["target"],
                )
        assert not expected
        print(
            path.name, len(rows), "answers, inputs and sign digests checked", flush=True
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=("vl4", "vl8"))
    parser.add_argument("model", type=Path, help="folder containing tokenizer.json")
    parser.add_argument("prompts", type=Path)
    parser.add_argument("--tasks", type=Path)
    parser.add_argument("--lookups", type=Path)
    args = parser.parse_args()
    if not (args.tasks or args.lookups):
        args.tasks = HERE / "runs" / f"{args.key}-seeds.jsonl"
        args.lookups = HERE.parent / "reuse/runs" / f"{args.key}-lookup.jsonl"
    audit(args.key, args.model, args.prompts, args.tasks, args.lookups)
