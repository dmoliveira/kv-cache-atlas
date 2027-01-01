"""Fill in questions B–H at two new seeds. A is in the six-task run."""

import argparse
import json
from copy import copy
from pathlib import Path
from time import perf_counter_ns

from budget import LABELS, requests
from measure_reuse import HERE, digest, mx, run, v
from panels import first_number, rotate

# The shared runner loads the pinned transfer implementation.
# isort: split
from measure_seeds import branch, sign_digest
from seed_design import HEAD_BYTES, PANEL


def trial(model, tok, key, case, warm=False):
    i = case["index"]
    prefix = tok.encode(case["prefix"], add_special_tokens=False).ids
    n = len(prefix)
    layers, _, prefill, peak = v.prefill(model, prefix)
    assert all(c.keys.dtype == mx.bfloat16 for c in layers)
    qs = [
        (name, target, tok.encode(s, add_special_tokens=False).ids)
        for name, target, s in requests(case)
    ]
    anchors = {
        (r["asked"], r["mode"]): r
        for r in map(
            json.loads, (HERE / "runs" / f"{key}-budget.jsonl").read_text().splitlines()
        )
        if r["index"] == i
    }
    assert digest(prefix) == anchors[0, "full"]["prefix_sha256"]
    choices = [(m, s) for m, s in PANEL if s not in (None, 0)]
    for ix, (mode, seed) in enumerate(rotate(choices, 3 * i)):
        start = perf_counter_ns()
        shared = [branch(c, mode, seed) for c in layers]
        mx.eval([c.state[:2] for c in shared])
        mx.synchronize()
        setup = v.elapsed(start)
        size = sum(c.nbytes for c in shared)
        assert size == n * 36 * 8 * HEAD_BYTES[mode]
        hashes = [sign_digest(c) for c in (shared[0].key_codec, shared[0].value_codec)]
        for j in [1] if warm else rotate(list(range(1, len(LABELS))), i + ix):
            name, target, question = qs[j]
            old = anchors[j, mode]
            assert (name, target) == (old["key"], old["target"])
            assert digest([prefix, question]) == old["input_sha256"]
            cache = [copy(c) for c in shared]
            for c in cache:
                c.state = c.state
                assert c.offset == c.keys.norms.shape[2] == n
            tokens, response, first, wall = v.answer(
                model, tok, cache, question, n, 2 if warm else v.LIMIT
            )
            del cache
            assert all(c.offset == n for c in shared + layers)
            yield {
                "model": key,
                "index": i,
                "asked": j,
                "mode": mode,
                "seed": seed,
                "order": ix,
                "sign_hashes": hashes,
                "prefix": n,
                "question": len(question),
                "input_sha256": old["input_sha256"],
                "key": name,
                "target": target,
                "cache_bytes": size,
                "prefill_ms": prefill,
                "prefill_peak": peak,
                "setup_ms": setup,
                "first_ms": first,
                "wall_ms": wall,
                "tokens": tokens,
                "response": response,
                "cap": v.LIMIT,
                "stop": "cap" if len(tokens) == v.LIMIT else "eog",
                "score": int(first_number(response) == target),
            }
        del shared


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=("vl4", "vl8"))
    parser.add_argument("model", type=Path)
    parser.add_argument("prompts", type=Path)
    parser.add_argument("output", type=Path)
    run(parser.parse_args(), trial)
