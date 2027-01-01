"""Run a controlled post-prefill selection experiment on Qwen3-VL text decoders."""

import argparse
import hashlib
import json
import os
import sys
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

from design import (
    BLOCKS,
    FAMILIES,
    HEADS,
    LAYERS,
    PROBES,
    SAMPLES,
    SINKS,
    WIDTH,
    WINDOW,
    bin_edges,
    condition,
    sequence,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "transfer"))
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import mlx.core as mx
import numpy as np
from measure import KVCache, elapsed, forward, load_model, replay
from mlx_vlm.models.qwen3_vl import language
from protocol import EXTENDED, INPUT_HASH, LIMIT, RETEST, STOP, score
from tokenizers import Tokenizer


@contextmanager
def observe():
    """Tap post-RoPE queries before native attention. Attention and its output stay unchanged."""
    original = language.scaled_dot_product_attention
    observations = []

    def tap(q, k, v, *args, **kwargs):
        assert q.shape[0] == 1 and q.shape[-1] == WIDTH
        assert kwargs["scale"] == WIDTH**-0.5 and k.shape[1] == HEADS
        observations.append(q[:, :, -WINDOW:, :])
        return original(q, k, v, *args, **kwargs)

    language.scaled_dot_product_attention = tap
    try:
        yield observations
    finally:
        language.scaled_dot_product_attention = original


def prefill(model, ids):
    layers = [KVCache() for _ in model.layers]
    mx.synchronize()
    mx.reset_peak_memory()
    start = perf_counter_ns()
    previous = []
    for pos in range(0, len(ids), 512):
        with observe() as tail:
            forward(model, layers, ids[pos : pos + 512], pos)
        assert len(tail) == LAYERS
        if tail[0].shape[2] < WINDOW:
            tail = [
                mx.concatenate([a, b], axis=2)[:, :, -WINDOW:, :]
                for a, b in zip(previous, tail, strict=True)
            ]
        previous = tail
    for layer in layers:
        assert layer.offset == len(ids)
        layer.state = (*layer.keys_and_values(), len(ids))
    mx.eval([c.state[:2] for c in layers], previous)
    mx.synchronize()
    return layers, previous, elapsed(start), mx.get_peak_memory()


def probe_suffix(model, layers, ids):
    """The disposable probe can only return queries. The answer branch never sees its KV."""
    assert len(ids) >= WINDOW
    start = perf_counter_ns()
    branch = [replay.branch(c, "full") for c in layers]
    with observe() as queries:
        forward(model, branch, ids, layers[0].offset)
    mx.eval(queries)
    mx.synchronize()
    assert len(queries) == LAYERS
    return queries, elapsed(start)


def ranking(q, layer):
    # Each KV head gets votes from its own group of query heads. All query windows
    # can attend every candidate. Both the four sinks and the tail are protected.
    k = layer.keys_and_values()[0][0, :, SINKS:-WINDOW, :]
    assert q.shape[2] >= WINDOW and q.shape[2] % WINDOW == q.shape[1] % HEADS == 0
    queries = q.reshape(HEADS, -1, WIDTH).astype(mx.float32)
    logits = queries @ k.astype(mx.float32).swapaxes(-2, -1) * WIDTH**-0.5
    mass = mx.mean(mx.softmax(logits, axis=-1, precise=True), axis=1)
    pad = mx.pad(mass, ((0, 0), (2, 2)))
    votes = sum(pad[:, i : i + mass.shape[-1]] for i in range(5)) / 5
    return mx.argsort(-votes, axis=-1) + SINKS


def rankings(queries, layers):
    start = perf_counter_ns()
    order = []
    for q, layer in zip(queries, layers, strict=True):
        ids = ranking(q, layer)
        mx.eval(ids)
        order.append(ids)
    mx.synchronize()
    return order, elapsed(start)


def compact(layers, order, size):
    """Restore original order and use identical per-head indices for keys and values."""
    start = perf_counter_ns()
    selected = []
    states = []
    for i, layer in enumerate(layers):
        if order is None:
            states.append(replay.branch(layer, "full"))
            continue
        n = layer.offset
        assert SINKS + WINDOW < size < n
        mid = mx.sort(order[i][:, : size - WINDOW - SINKS], axis=1)
        pos = mx.concatenate(
            [
                mx.broadcast_to(mx.arange(SINKS, dtype=mx.uint32), (HEADS, SINKS)),
                mid,
                mx.broadcast_to(
                    mx.arange(n - WINDOW, n, dtype=mx.uint32), (HEADS, WINDOW)
                ),
            ],
            axis=1,
        )
        selected.append(pos)
        k, v = layer.keys_and_values()
        indices = pos[None, :, :, None]
        cache = KVCache()
        cache.state = (
            mx.take_along_axis(k, indices, axis=2),
            mx.take_along_axis(v, indices, axis=2),
            size,
        )
        states.append(cache)
    mx.eval([c.state[:2] for c in states])
    mx.synchronize()
    return states, selected, elapsed(start)


def answer(model, tok, cache, question, n, limit, *, stop_when=None):
    start = perf_counter_ns()
    t = forward(model, cache, question, n)
    first = elapsed(start)
    output = []
    while t not in STOP:
        output.append(t)
        if stop_when is not None and stop_when(output):
            break
        if len(output) == limit:
            break
        t = forward(model, cache, [t], n + len(question) + len(output) - 1)
    duration = elapsed(start)
    return output, tok.decode(output, skip_special_tokens=False), first, duration


def gold_spans(case, encoded):
    """Identify token intervals only after selection, solely for the numeric diagnostic."""
    if not case["task"].startswith("niah_"):
        return []
    intervals = []
    for target in case["targets"]:
        assert case["prefix"].count(target) == 1
        start = case["prefix"].index(target)
        end = start + len(target)
        matched = [
            i for i, (lo, hi) in enumerate(encoded.offsets) if lo < end and hi > start
        ]
        assert len(matched) == len(target) == 7
        assert [encoded.tokens[i] for i in matched] == list(target)
        intervals.append([matched[0], matched[-1] + 1])
    return intervals


def diagnostics(selected, n, spans):
    if not selected:
        return {}
    idx = np.asarray(mx.stack(selected), dtype=np.int32)
    assert idx.shape[:2] == (LAYERS, HEADS)
    assert np.all(np.diff(idx, axis=-1) > 0)
    assert np.all(idx[:, :, SINKS - 1] == SINKS - 1) and np.all(
        idx[:, :, -WINDOW] == n - WINDOW
    )
    mask = np.zeros((LAYERS, HEADS, n), dtype=bool)
    np.put_along_axis(mask, idx, True, axis=2)
    edges = bin_edges(n)
    counts = np.add.reduceat(
        mask.reshape(BLOCKS, -1, n).sum(axis=1), edges[:-1], axis=1
    )
    complete = [mask[:, :, lo:hi].all(axis=2).sum(axis=1).tolist() for lo, hi in spans]
    return {
        "selection_sha256": hashlib.sha256(idx.astype("<i4").tobytes()).hexdigest(),
        "hist": counts.tolist(),
        "complete": complete,
    }


def trial(model, tok, key, case, other, ix):
    def encode(text):
        return tok.encode(text, add_special_tokens=False)

    encoded = encode(case["prefix"])
    prefix = encoded.ids
    question = encode(case["suffix"]).ids
    wrong = encode(other["suffix"]).ids
    assert question != wrong and len(prefix) > WINDOW
    n = len(prefix)
    limit = EXTENDED if case["task"] == RETEST else LIMIT
    layers, tail, prefill_ms, peak = prefill(model, prefix)
    assert all(c.keys.dtype == mx.bfloat16 for c in layers)
    probes = {"tail": (tail, 0)}
    for name in ["asked", "other"] if ix % 2 else ["other", "asked"]:
        probes[name] = probe_suffix(
            model, layers, question if name == "asked" else wrong
        )
    rank = {name: rankings(probes[name][0], layers) for name in PROBES}

    def fingerprint(data):
        return hashlib.sha256(
            json.dumps(data, separators=(",", ":")).encode()
        ).hexdigest()

    shared = {
        "model": key,
        "task": case["task"],
        "index": case["index"],
        "source_id": case["source_id"],
        "prefix": n,
        "question": len(question),
        "other_length": len(wrong),
        "other_index": other["index"],
        "input_sha256": fingerprint([prefix, question]),
        "other_sha256": fingerprint(wrong),
        "question_sha256": fingerprint(question),
        "prefill_ms": prefill_ms,
        "prefill_peak": peak,
        "cap": limit,
    }
    for offset, mode in enumerate(sequence(ix)):
        name, divisor = condition(mode)
        slots = n // divisor
        order, cost = rank.get(name, (None, 0))
        cache, positions, setup = compact(layers, order, slots)
        assert all(c.offset == slots for c in cache)
        payload = sum(c.nbytes for c in cache)
        tokens, text, first, wall = answer(model, tok, cache, question, n, limit)
        del cache
        assert all(c.offset == n for c in layers)
        spans = gold_spans(case, encoded)
        yield {
            **shared,
            "order": offset,
            "mode": mode,
            "kept": slots,
            "cache_bytes": payload,
            "probe_ms": probes[name][1] if name != "full" else 0,
            "rank_ms": cost,
            "setup_ms": setup,
            "first_ms": first,
            "wall_ms": wall,
            "tokens": tokens,
            "response": text,
            "stop": "cap" if len(tokens) == limit else "eog",
            "score": score(case["task"], case["targets"], text),
            "spans": spans,
            **diagnostics(positions, n, spans),
        }


def run(args):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert mx.metal.is_available() and mx.default_device() == mx.gpu
    mx.random.seed(467)
    mx.set_cache_limit(512 * 2**20)
    data = args.prompts.read_bytes()
    assert hashlib.sha256(data).hexdigest() == INPUT_HASH
    examples = [r for r in json.loads(data) if r["task"] in FAMILIES]
    assert len(examples) == len(FAMILIES) * SAMPLES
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
    warm = dict(examples[0], prefix=examples[0]["prefix"][:4200], task="vt")
    print(
        "Warm-up",
        [
            (r["mode"], r["cache_bytes"])
            for r in trial(model, tok, args.key, warm, examples[1], 0)
        ],
        flush=True,
    )
    with args.output.open("x") as file:
        for i, case in enumerate(examples):
            j = i - i % SAMPLES + (i + 1) % SAMPLES
            other = examples[j]
            assert other["task"] == case["task"]
            print("Begin", i, case["task"], flush=True)
            for row in trial(model, tok, args.key, case, other, i):
                print(
                    i,
                    row["mode"],
                    row["score"],
                    len(row["tokens"]),
                    row["rank_ms"],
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
