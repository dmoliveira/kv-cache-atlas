"""Repeat the six-task pilot across TurboQuant bit splits and sign seeds."""

import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

import numpy as np
from measure import (
    HERE,
    Tokenizer,
    elapsed,
    forward,
    load_model,
    mx,
    prepare_case,
    replay,
)
from protocol import INPUT_HASH, LIMIT, RETEST, STOP, score
from seed_design import CODECS, HEAD_BYTES, PANEL, limit, order


def branch(layer, mode, seed):
    if mode == "full":
        return replay.branch(layer, mode)
    k, v = CODECS[mode]
    c = replay.TurboQuantKVCache(bits=(k + v) / 2, key_bits=k, value_bits=v, seed=seed)
    c.update_and_fetch(*layer.keys_and_values())
    return c


def sign_digest(codec):
    assert codec.use_rht and codec.signs.shape == (128,)
    signs = np.asarray(codec.signs, dtype="<f4")
    assert set(signs.tolist()) == {-1.0, 1.0}
    return hashlib.sha256(signs.tobytes()).hexdigest()


def test(model, tok, original, question, row, mode, seed, warm):
    n = row["prefix"]
    task = row["task"]
    cap = 2 if warm else limit(task)
    start = perf_counter_ns()
    cache = [branch(c, mode, seed) for c in original]
    mx.eval([c.state[:2] for c in cache])
    mx.synchronize()
    setup = elapsed(start)
    assert all(c.offset == n for c in cache)
    size = sum(c.nbytes for c in cache)
    assert size == n * 36 * 8 * HEAD_BYTES[mode]
    hashes = (
        []
        if mode == "full"
        else [sign_digest(c) for c in (cache[0].key_codec, cache[0].value_codec)]
    )
    start = perf_counter_ns()
    t = forward(model, cache, question, n)
    first = elapsed(start)
    tokens = []
    short_ms = None
    while t not in STOP:
        tokens.append(t)
        if len(tokens) == LIMIT and cap > LIMIT:
            short_ms = elapsed(start)
        if len(tokens) == cap:
            break
        t = forward(model, cache, [t], n + len(question) + len(tokens) - 1)
    duration = elapsed(start)
    assert all(c.offset == n for c in original)
    response = tok.decode(tokens, skip_special_tokens=False)
    early = tok.decode(tokens[:LIMIT], skip_special_tokens=False)
    return dict(
        **row,
        mode=mode,
        seed=seed,
        sign_hashes=hashes,
        cap=cap,
        cache_bytes=size,
        setup_ms=setup,
        first_ms=first,
        wall_ms=duration,
        short_ms=short_ms or duration,
        tokens=tokens,
        response=response,
        early=early,
        stop="cap" if len(tokens) == cap else "eog",
        score=score(task, row["targets"], response),
        short_score=score(task, row["targets"], early),
    )


def run(args):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert not args.output.exists()
    assert mx.metal.is_available() and mx.default_device() == mx.gpu
    mx.random.seed(467)
    mx.set_cache_limit(512 * 2**20)
    raw = args.prompts.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INPUT_HASH
    cases = json.loads(raw)
    assert len(cases) == 18
    print(
        "Runtime",
        {p: version(p) for p in ("mlx", "mlx-lm", "mlx-vlm", "tokenizers", "numpy")},
        flush=True,
    )
    replay.validate(args.model, replay.MODELS[args.key])
    print("Verified", args.key, flush=True)
    model = load_model(args.model).language_model
    model.eval()
    tok = Tokenizer.from_file(str(args.model / "tokenizer.json"))
    anchor = {}
    for suffix in ("", "-128"):
        for x in map(
            json.loads,
            (HERE / "runs" / f"{args.key}{suffix}.jsonl").read_text().splitlines(),
        ):
            anchor[x["task"], x["index"], x["mode"], suffix] = x
    layers, q, _, meta = prepare_case(
        model, tok, args.key, dict(cases[0], prefix=cases[0]["prefix"][:3000])
    )
    signs = {}
    for m, s in PANEL:
        r = test(model, tok, layers, q, meta, m, s, True)
        if s is not None:
            assert signs.setdefault(s, r["sign_hashes"]) == r["sign_hashes"]
    assert len({h for pair in signs.values() for h in pair}) == 6
    del layers
    print("Warm-up passed", len(PANEL), "conditions", flush=True)
    with args.output.open("x") as out:
        for ix, case in enumerate(cases):
            layers, q, _, meta = prepare_case(model, tok, args.key, case)
            task, j = case["task"], case["index"]
            assert meta["digest"] == anchor[task, j, "full", ""]["digest"]
            assert meta["layers"] == 36 and meta["dtype"] == "bfloat16"
            for pos, (m, s) in enumerate(order(ix)):
                r = test(model, tok, layers, q, dict(meta, order=pos), m, s, False)
                assert r["sign_hashes"] == signs.get(s, [])
                previous = anchor.get((task, j, m, "")) if s in (None, 0) else None
                r["repeat_32"] = (
                    r["tokens"][:LIMIT] == previous["tokens"] if previous else None
                )
                r["repeat_128"] = (
                    r["tokens"] == anchor[task, j, m, "-128"]["tokens"]
                    if previous and task == RETEST
                    else None
                )
                print(json.dumps(r, allow_nan=False), file=out, flush=True)
                print(
                    ix,
                    task,
                    j,
                    m,
                    s,
                    r["short_score"],
                    r["score"],
                    len(r["tokens"]),
                    r["wall_ms"],
                    flush=True,
                )
            del layers
    print("Completed", args.key, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=("vl4", "vl8"))
    parser.add_argument("model", type=Path)
    parser.add_argument("prompts", type=Path)
    parser.add_argument("output", type=Path)
    run(parser.parse_args())
