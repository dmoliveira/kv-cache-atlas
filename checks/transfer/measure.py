"""Measure six cache policies on identical Qwen3-VL text prefixes. No network."""

import argparse
import hashlib
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

from protocol import (
    EXTENDED,
    INPUT_HASH,
    LIMIT,
    POLICIES,
    REPEATS,
    RETEST,
    STEPS,
    STOP,
    budget,
    score,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import mlx.core as mx
import replay
from mlx_lm.models.cache import KVCache
from mlx_vlm.utils import load_model
from tokenizers import Tokenizer


def elapsed(start):
    return round((perf_counter_ns() - start) / 1e6, 5)


def forward(model, cache, ids, absolute):
    # Absolute mRoPE position is independent of the compacted KV storage cursor.
    positions = mx.arange(absolute, absolute + len(ids), dtype=mx.int32)
    pos = mx.broadcast_to(positions[None, None, :], (3, 1, len(ids)))
    logits = model(
        mx.array([ids]), cache=cache, position_ids=pos, logits_to_keep=1
    ).logits[0, -1]
    prediction = mx.argmax(logits)
    mx.eval(prediction)
    return prediction.item()


def select(original, mode):
    if mode in ("full", "a4", "tq4"):
        return replay.branch(original, mode)
    k, v = original.keys_and_values()
    n = original.offset
    slots = budget(mode, n)
    assert slots > 68
    if mode == "norm":
        # Apply the same per-head indices to keys and values. Keep absolute RoPE.
        mid = k[:, :, 4:-64, :].astype(mx.float32)
        norms = mx.sum(mid * mid, axis=-1)
        take = slots - 68
        idx = (
            mx.sort(mx.argpartition(norms, kth=take - 1, axis=-1)[..., :take], axis=-1)
            + 4
        )

        def keep(x):
            gathered = mx.take_along_axis(x, idx[..., None], axis=2)
            return mx.concatenate((x[:, :, :4], gathered, x[:, :, -64:]), axis=2)
    else:
        first = 4 if mode == "sink" else 0
        assert mode in ("sink", "recent")

        def keep(x):
            return mx.concatenate(
                (x[:, :, :first], x[:, :, n - slots + first :]), axis=2
            )

    layer = KVCache()
    layer.state = (keep(k), keep(v), slots)
    assert layer.keys.shape[2] == layer.values.shape[2] == slots
    return layer


def test_policy(model, tok, original, mode, question, trace, row, cap):
    start = perf_counter_ns()
    cache = [select(layer, mode) for layer in original]
    mx.eval([c.state[:2] for c in cache])
    mx.synchronize()
    setup_ms = elapsed(start)
    payload = sum(c.nbytes for c in cache)
    n = row["prefix"]
    slots = budget(mode, n)
    assert all(layer.offset == slots for layer in cache)
    mx.reset_peak_memory()
    base = mx.get_active_memory()
    start = perf_counter_ns()
    token = forward(model, cache, question, n)
    first = elapsed(start)
    generated = []
    while token not in STOP:
        generated.append(token)
        if len(generated) == cap:
            break
        token = forward(model, cache, [token], n + len(question) + len(generated) - 1)
    duration = elapsed(start)
    extra = mx.get_peak_memory() - base
    response = tok.decode(generated, skip_special_tokens=False)
    timings = []
    if row["index"] == 0:
        for _ in range(REPEATS):
            for c in cache:
                c.trim(c.offset - slots)
                assert c.offset == slots
            start = perf_counter_ns()
            for j, t in enumerate(trace):
                forward(model, cache, [t], n + j)
            timings.append(elapsed(start))
            assert all(c.offset == slots + STEPS for c in cache)
    assert all(layer.offset == n for layer in original)
    return dict(
        **row,
        mode=mode,
        kept=slots,
        cache_bytes=payload,
        setup_ms=setup_ms,
        first_ms=first,
        wall_ms=duration,
        additional_peak_bytes=extra,
        trace_ms=timings,
        tokens=generated,
        response=response,
        stop="cap" if len(generated) == cap else "eog",
        score=score(row["task"], row["targets"], response),
    )


def prepare_case(model, tok, key, example):
    def encode(s):
        return tok.encode(s, add_special_tokens=False).ids

    prefix, question = encode(example["prefix"]), encode(example["suffix"])
    trace = encode(" Review each record in the archive and check the result.")[:STEPS]
    assert len(trace) == STEPS and question.count(151645) == 1 and prefix[0] == 151644
    original = [KVCache() for _ in model.layers]
    mx.synchronize()
    mx.reset_peak_memory()
    start = perf_counter_ns()
    for j in range(0, len(prefix), 512):
        forward(model, original, prefix[j : j + 512], j)
    for layer in original:
        assert layer.offset == len(prefix)
        layer.state = (*layer.keys_and_values(), len(prefix))
    mx.eval([c.state[:2] for c in original])
    mx.synchronize()
    prefill = elapsed(start)
    digest = hashlib.sha256(
        json.dumps([prefix, question, trace], separators=(",", ":")).encode()
    ).hexdigest()
    row = {
        "model": key,
        "task": example["task"],
        "index": example["index"],
        "source_id": example["source_id"],
        "targets": example["targets"],
        "prefix": len(prefix),
        "question": len(question),
        "digest": digest,
        "dtype": str(original[0].keys.dtype).split(".")[-1],
        "layers": len(original),
        "prefill_ms": prefill,
        "prefill_peak": mx.get_peak_memory(),
    }
    return original, question, trace, row


def trial(model, tok, key, example, ix, cap=LIMIT):
    original, question, trace, row = prepare_case(model, tok, key, example)
    modes = list(POLICIES)
    shift = ix % len(modes)
    for order, mode in enumerate(modes[shift:] + modes[:shift]):
        yield test_policy(
            model, tok, original, mode, question, trace, dict(**row, order=order), cap
        )


def run(args):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    assert mx.metal.is_available() and mx.default_device() == mx.gpu
    mx.random.seed(467)
    mx.set_cache_limit(512 * 2**20)
    raw = args.prompts.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == INPUT_HASH
    cases = json.loads(raw)
    print(
        "Runtime",
        {p: version(p) for p in ("mlx", "mlx-lm", "mlx-vlm", "tokenizers")},
        flush=True,
    )
    replay.validate(args.model, replay.MODELS[args.key])
    print("Verified", args.key, flush=True)
    model = load_model(args.model).language_model
    model.eval()
    tok = Tokenizer.from_file(str(args.model / "tokenizer.json"))
    # Exclude a short warm-up through all six paths.
    warm = dict(cases[0], prefix=cases[0]["prefix"][:3000], index=1)
    print(
        "Warm-up",
        [(r["mode"], r["cache_bytes"]) for r in trial(model, tok, args.key, warm, 0)],
        flush=True,
    )
    with args.output.open("x") as dst:
        for ix, case in enumerate(cases[: args.limit]):
            if args.retest and case["task"] != RETEST:
                continue
            print("Begin", ix, case["task"], flush=True)
            for row in trial(
                model, tok, args.key, case, ix, EXTENDED if args.retest else LIMIT
            ):
                print(
                    ix,
                    row["mode"],
                    row["prefix"],
                    row["score"],
                    len(row["tokens"]),
                    row["first_ms"],
                    row["wall_ms"],
                    flush=True,
                )
                print(json.dumps(row, allow_nan=False), file=dst, flush=True)
    print("Completed", args.key, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    p.add_argument("model", type=Path)
    p.add_argument("prompts", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--limit", type=int, default=18, choices=range(1, 19))
    p.add_argument(
        "--retest",
        action="store_true",
        help="Repeat only the four-value task with a 128-token output cap",
    )
    args = p.parse_args()
    if args.retest and args.limit != 18:
        p.error("--retest uses all three multi-value prompts")
    run(args)
