"""Hold the document and questions fixed. Vary position ranks or K/V bits."""

import argparse
import json
from copy import copy
from functools import partial
from pathlib import Path
from time import perf_counter_ns

from budget import (
    CODECS,
    EXTRA,
    FORMATS,
    GUIDES,
    PER_HEAD,
    TILE,
    merge_orders,
    requests,
    sequence,
)
from measure_reuse import HERE, combine, digest, mx, run, v
from panels import LETTERS, first_number, rotate


def ranked_layers(probes, layers):
    pooled, pooled_ms = combine(probes, LETTERS)
    order, elapsed = v.rankings(pooled, layers)
    yield "pool", (order, pooled_ms, elapsed)
    del pooled
    probe_ms = round(sum(cost for _, cost in probes.values()), 5)
    start = perf_counter_ns()
    individual = [v.rankings(probes[f"q{j}"][0], layers)[0] for j in range(GUIDES)]
    arrays = [
        v.np.asarray(mx.stack(group), dtype=v.np.int32)
        for group in zip(*individual, strict=True)
    ]
    single_ms = v.elapsed(start)
    for rule, tile in (("reserve", 1), ("tile", TILE)):
        start = perf_counter_ns()
        order = [mx.array(merge_orders(x, v.SINKS, tile)) for x in arrays]
        mx.eval(order)
        mx.synchronize()
        yield rule, (order, probe_ms, round(single_ms + v.elapsed(start), 5))


def branch(layer, mode):
    if mode not in CODECS:
        return v.replay.branch(layer, mode)
    k, b = CODECS[mode]
    replica = v.replay.TurboQuantKVCache(
        bits=(k + b) / 2, key_bits=k, value_bits=b, seed=0
    )
    replica.update_and_fetch(*layer.keys_and_values())
    return replica


def trial(model, tok, key, case, warm=False, *, attention=None):
    encoded = tok.encode(case["prefix"], add_special_tokens=False)
    prefix = encoded.ids
    n = len(prefix)
    i = case["index"]
    qs = [
        (k, t, tok.encode(q, add_special_tokens=False).ids)
        for k, t, q in requests(case)
    ]
    layers, _, prefill, peak = v.prefill(model, prefix)
    assert all(c.keys.dtype == mx.bfloat16 for c in layers)
    if attention is None:
        modes = sequence(i)
        probes = {}
        # Only A through D can be seen by the selector. E through H are never probed.
        for j in rotate(list(range(GUIDES)), i):
            probes[f"q{j}"] = v.probe_suffix(model, layers, qs[j][2])
        ranks = dict(ranked_layers(probes, layers))
        del probes
    else:
        # A separate session fills the other four cells with the same input panel.
        from attention_check import probe

        modes = rotate(list(EXTRA), i)
        ranks = {}
        if not warm:
            probe(attention, model, key, layers, prefix, qs, i)
    spans = v.gold_spans(dict(case, targets=[t for _, t, _ in qs]), encoded)
    anchor = {
        (r["mode"], r["asked"]): r
        for r in map(
            json.loads, (HERE / "runs" / f"{key}.jsonl").read_text().splitlines()
        )
        if r["index"] == i
    }
    assert digest(prefix) == anchor["full", 0]["prefix_sha256"]
    for ix, mode in enumerate(modes):
        if (
            warm
            and attention is None
            and mode not in FORMATS + ["pool-16", "reserve-4", "tile-4"]
        ):
            continue
        if mode in FORMATS or mode in EXTRA:
            kept = n
            start = perf_counter_ns()
            shared = [branch(c, mode) for c in layers]
            mx.eval([c.state[:2] for c in shared])
            mx.synchronize()
            setup = v.elapsed(start)
            probe = rank = 0
            diag = {}
        else:
            rule, d = mode.split("-")
            kept = n // int(d)
            order, probe, rank = ranks[rule]
            shared, pos, setup = v.compact(layers, order, kept)
            diag = v.diagnostics(pos, n, spans)
            if rule == "pool":
                assert diag["selection_sha256"] == anchor[mode, 0]["selection_sha256"]
            del pos
        payload = sum(c.nbytes for c in shared)
        assert payload == kept * v.LAYERS * v.HEADS * PER_HEAD.get(mode, 512), (
            mode,
            payload,
        )
        for j in [0] if warm else rotate(list(range(len(qs))), i + ix):
            name, target, question = qs[j]
            cache = [copy(c) for c in shared]
            for c in cache:
                assert c.offset == kept
                if mode in CODECS:
                    c.state = c.state
                    assert c.keys.norms.shape[2] == kept
                elif mode == "a4":
                    assert c.keys[0].shape[2] == kept
                else:
                    assert c.keys.shape[2] == kept
            tokens, response, first, wall = v.answer(
                model, tok, cache, question, n, v.LIMIT
            )
            del cache
            assert all(c.offset == kept for c in shared) and all(
                c.offset == n for c in layers
            )
            previous = anchor.get((mode, j)) if j < GUIDES else None
            if j < GUIDES:
                assert digest([prefix, question]) == anchor["full", j]["input_sha256"]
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
                "repeat_match": tokens == previous["tokens"] if previous else None,
            }
        del shared


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("key", choices=("vl4", "vl8"))
    p.add_argument("model", type=Path)
    p.add_argument("prompts", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--complete-grid",
        type=Path,
        metavar="CHECKS",
        help="measure the remaining four bit pairs and write attention diagnostics to a second file",
    )
    args = p.parse_args()
    if args.complete_grid is not None:
        if (
            args.output.exists()
            or args.output.resolve() == args.complete_grid.resolve()
        ):
            p.error("choose distinct unused output files")
        with args.complete_grid.open("x") as out:
            run(args, partial(trial, attention=out))
    else:
        run(args, trial)
