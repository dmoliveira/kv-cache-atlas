"""Cross four selectors with four independent questions per shared document."""

import argparse
import hashlib
import json
import sys
from copy import copy
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

from panels import BASE, MODES, SOURCES, TASK, first_number, questions, rotate

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visibility"))
import observe as v
from observe import mx


def digest(items):
    return hashlib.sha256(json.dumps(items, separators=(",", ":")).encode()).hexdigest()


def trial(model, tokenizer, key, case, warm=False):
    def encode(text):
        return tokenizer.encode(text, add_special_tokens=False)

    encoded = encode(case["prefix"])
    prefix = encoded.ids
    n = len(prefix)
    qs = [(k, target, encode(s).ids) for k, target, s in questions(case)]
    assert len({tuple(q) for _, _, q in qs}) == 4
    i = case["index"]
    layers, tail, prefill, peak = v.prefill(model, prefix)
    assert all(c.keys.dtype == mx.bfloat16 for c in layers)
    probes = {"tail": (tail, 0)}
    for j in rotate(list(range(4)), i):
        probes[f"q{j}"] = v.probe_suffix(model, layers, qs[j][2])
    # Equal voting weight per question. Grouped query heads stay together.
    start = perf_counter_ns()
    pooled = [
        mx.concatenate(list(group), axis=2)
        for group in zip(*(probes[f"q{j}"][0] for j in range(4)), strict=True)
    ]
    mx.eval(pooled)
    mx.synchronize()
    join = v.elapsed(start)
    probes["pool"] = (pooled, round(join + sum(p[1] for p in probes.values()), 5))
    ranks = {s: v.rankings(probes[s][0], layers) for s in SOURCES}
    spans = v.gold_spans(dict(case, targets=[q[1] for q in qs]), encoded)
    for ix, mode in enumerate(rotate(MODES, i * 5)):
        if warm and mode not in BASE + ["pool-16"]:
            continue
        if mode in BASE:
            kept = n
            start = perf_counter_ns()
            shared = [v.replay.branch(c, mode) for c in layers]
            mx.eval([c.state[:2] for c in shared])
            mx.synchronize()
            setup = v.elapsed(start)
            probe = rank = 0
            diag = {}
        else:
            source, divisor = mode.split("-")
            kept = n // int(divisor)
            _, probe = probes[source]
            order, rank = ranks[source]
            shared, pos, setup = v.compact(layers, order, kept)
            diag = v.diagnostics(pos, n, spans)
        payload = sum(c.nbytes for c in shared)
        for j in rotate(list(range(4)), i + ix) if not warm else [0]:
            name, target, question = qs[j]
            # The source cache has exactly 'kept' slots. Appending requires
            # fresh storage on the branch. The shared prefix stays read-only.
            cache = [copy(c) for c in shared]
            for c in cache:
                assert c.offset == kept
                if mode == "tq4":
                    c.state = c.state
                elif mode == "a4":
                    assert c.keys[0].shape[2] == kept
                else:
                    assert c.keys.shape[2] == kept
            tokens, response, first, wall = v.answer(
                model, tokenizer, cache, question, n, v.LIMIT
            )
            del cache
            assert all(c.offset == kept for c in shared) and all(
                c.offset == n for c in layers
            )
            yield {
                "model": key,
                "index": i,
                "source_id": case["source_id"],
                "prefix": n,
                "prefix_sha256": digest(prefix),
                "asked": j,
                "key": name,
                "target": target,
                "span": spans[j],
                "question": len(question),
                "question_sha256": digest(question),
                "input_sha256": digest([prefix, question]),
                "mode": mode,
                "order": ix,
                "kept": kept,
                "cache_bytes": payload,
                "selection_sha256": diag.get("selection_sha256"),
                "complete": sum(diag["complete"][j]) if diag else None,
                "prefill_ms": prefill,
                "prefill_peak": peak,
                "probe_ms": probe,
                "rank_ms": rank,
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


def run(args):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert mx.metal.is_available() and mx.default_device() == mx.gpu
    mx.random.seed(467)
    mx.set_cache_limit(256 * 2**20)
    data = args.prompts.read_bytes()
    assert hashlib.sha256(data).hexdigest() == v.INPUT_HASH
    cases = [r for r in json.loads(data) if r["task"] == TASK]
    assert len(cases) == 3
    print(
        "Runtime",
        {p: version(p) for p in ("mlx", "mlx-lm", "mlx-vlm", "tokenizers", "numpy")},
        flush=True,
    )
    v.replay.validate(args.model, v.replay.MODELS[args.key])
    print("Verified", args.key, flush=True)
    model = v.load_model(args.model).language_model
    model.eval()
    tok = v.Tokenizer.from_file(str(args.model / "tokenizer.json"))
    print(
        "Warm-up",
        [(r["mode"], r["score"]) for r in trial(model, tok, args.key, cases[0], True)],
        flush=True,
    )
    with args.output.open("x") as file:
        for case in cases:
            for row in trial(model, tok, args.key, case):
                print(
                    row["index"],
                    row["mode"],
                    row["asked"],
                    row["score"],
                    row["wall_ms"],
                    flush=True,
                )
                print(json.dumps(row, allow_nan=False), file=file, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=("vl4", "vl8"))
    parser.add_argument("model", type=Path)
    parser.add_argument("prompts", type=Path)
    parser.add_argument("output", type=Path)
    run(parser.parse_args())
