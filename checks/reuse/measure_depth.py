"""Measure a fixed key precision schedule on six disjoint RULER documents."""

import argparse
from copy import copy
from pathlib import Path
from time import perf_counter_ns

from budget import requests
from depth import INPUT, LAYERS, SCHEDULES, head_bytes, order, questions
from measure_budget import branch
from measure_reuse import digest, mx, run, v
from panels import first_number, numeric_answer

# isort: split
from measure_seeds import sign_digest


def trial(
    model,
    tok,
    key,
    case,
    warm=False,
    *,
    prompts=None,
    policies=None,
    paired_shift=None,
    limit=v.LIMIT,
):
    i = case["index"]
    prefix = tok.encode(case["prefix"], add_special_tokens=False).ids
    n = len(prefix)
    layers, _, prefill, peak = v.prefill(model, prefix)
    assert len(layers) == LAYERS and all(c.keys.dtype == mx.bfloat16 for c in layers)
    qs = [
        (label, target, tok.encode(text, add_special_tokens=False).ids)
        for label, target, text in (requests(case) if prompts is None else prompts)
    ]
    modes = ["full", "tq2", "tq32", "tq42", "even-84", "odd-92"] if warm else order(i)
    if policies is not None:
        modes = policies
    for pos, mode in enumerate(modes):
        keys = SCHEDULES[mode]
        names = {16: "full", 2: "tq2", 3: "tq32", 4: "tq42"}
        start = perf_counter_ns()
        shared = [branch(c, names[b]) for c, b in zip(layers, keys, strict=True)]
        mx.eval([c.state[:2] for c in shared])
        mx.synchronize()
        setup = v.elapsed(start)
        sizes = [c.nbytes for c in shared]
        assert sizes == [n * v.HEADS * head_bytes(b) for b in keys]
        signs = []
        if mode != "full":
            assert all(
                (c.key_bits, c.value_bits, c.seed) == (k, 2, 0)
                for c, k in zip(shared, keys, strict=True)
            )
            for bank in ("key_codec", "value_codec"):
                hashes = {sign_digest(getattr(c, bank)) for c in shared}
                assert len(hashes) == 1
                signs.append(hashes.pop())
        indices = questions(i, pos) if prompts is None else range(len(qs))
        for j in [0] if warm else indices:
            name, target, question = qs[j]
            arms = [None]
            if paired_shift is not None:
                from field_stop import FIELD

                arms = ["natural", "field"]
                if (
                    i + paired_shift + j + ("full", "tq42", "first-92").index(mode)
                ) % 2:
                    arms.reverse()
            for seq, arm in enumerate(arms):
                matched = False

                def closed(ids):
                    nonlocal matched
                    matched = bool(
                        FIELD.match(tok.decode(ids, skip_special_tokens=False))
                    )
                    return matched

                cache = [copy(c) for c in shared]
                for c in cache:
                    if mode != "full":
                        c.state = c.state
                        assert c.keys.norms.shape[2] == n
                    else:
                        assert c.keys.shape[2] == n
                tokens, response, first, wall = v.answer(
                    model,
                    tok,
                    cache,
                    question,
                    n,
                    2 if warm else limit,
                    stop_when=closed if arm == "field" else None,
                )
                del cache
                assert all(c.offset == n for c in shared + layers)
                yield {
                    "model": key,
                    "index": i,
                    "asked": j,
                    "mode": mode,
                    "order": pos,
                    "key_bits": "".join(map(str, keys)) if mode != "full" else "BF16",
                    "value_bits": 16 if mode == "full" else 2,
                    "seed": None if mode == "full" else 0,
                    "sign_hashes": signs,
                    "prefix": n,
                    "question": len(question),
                    "prefix_sha256": digest(prefix),
                    "input_sha256": digest([prefix, question]),
                    "key": name,
                    "target": target,
                    "cache_bytes": sum(sizes),
                    "prefill_ms": prefill,
                    "prefill_peak": peak,
                    "setup_ms": setup,
                    "first_ms": first,
                    "wall_ms": wall,
                    "cap": limit,
                    **({"arm": arm, "sequence": seq} if arm else {}),
                    "stop": "field"
                    if matched
                    else "cap"
                    if len(tokens) == limit
                    else "eog",
                    "tokens": tokens,
                    "response": response,
                    "score": int(first_number(response) == target),
                    "numeric_score": int(numeric_answer(response) == target),
                }
        del shared


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    p.add_argument("model", type=Path)
    p.add_argument("prompts", type=Path)
    p.add_argument("output", type=Path)
    run(p.parse_args(), trial, input_hash=INPUT, documents=6)
