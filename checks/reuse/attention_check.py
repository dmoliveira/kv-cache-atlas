"""One-token replay on fixed real queries from full-cache trajectories."""

import json

from budget import CODECS, LAYER_SAMPLE, PER_HEAD, PROBE_ASKS
from measure_reuse import digest, mx, v


def attention(query, k, vectors):
    return mx.fast.scaled_dot_product_attention(query, k, vectors, scale=v.WIDTH**-0.5)


def relative(value, ref):
    a, b = value.astype(mx.float32), ref.astype(mx.float32)
    return mx.linalg.norm(a - b) / mx.linalg.norm(b)


def sample_layer(query, keys, values, n, fields):
    assert query.shape == (1, 32, 1, 128)
    assert keys.shape == values.shape == (1, v.HEADS, n + fields["question"], v.WIDTH)
    assert query.dtype == keys.dtype == values.dtype == mx.bfloat16
    base = attention(query, keys, values)
    for mode, (kb, vb) in CODECS.items():
        # Same document and question states in all cases. Append the final
        # query token separately to exercise the single-token decode kernel.
        cache = v.replay.TurboQuantKVCache(
            bits=(kb + vb) / 2, key_bits=kb, value_bits=vb, seed=0
        )
        cache.update_and_fetch(keys[:, :, :n], values[:, :, :n])
        cache.update_and_fetch(keys[:, :, n:-1], values[:, :, n:-1])
        kstate, vstate = cache.update_and_fetch(keys[:, :, -1:], values[:, :, -1:])
        assert (
            cache.offset == keys.shape[2]
            and cache.nbytes == keys.shape[2] * v.HEADS * PER_HEAD[mode]
        )
        packed = v.language.scaled_dot_product_attention(
            query, kstate, vstate, cache=cache, scale=v.WIDTH**-0.5, mask=None
        )
        kq, vq = (x.astype(query.dtype) for x in cache.dequantize())
        both = attention(query, kq, vq)
        errors = {
            "key_only": relative(attention(query, kq, values), base),
            "value_only": relative(attention(query, keys, vq), base),
            "both": relative(both, base),
            "decode_vs_unpacked": relative(packed, both),
            "decode_vs_full": relative(packed, base),
        }
        mx.eval(list(errors.values()))
        yield dict(
            fields, mode=mode, **{k: value.item() for k, value in errors.items()}
        )


def probe(out, model, key, layers, prefix, qs, index):
    n = len(prefix)
    for j in PROBE_ASKS:
        question = qs[j][2]
        branch = [v.replay.branch(c, "full") for c in layers]
        with v.observe() as queries:
            v.forward(model, branch, question, n)
        for l in LAYER_SAMPLE:
            k, val = branch[l].keys_and_values()
            q = queries[l][:, :, -1:, :]
            fields = {
                "model": key,
                "index": index,
                "asked": j,
                "layer": l,
                "input_sha256": digest([prefix, question]),
                "question": len(question),
                "prefix": n,
            }
            for r in sample_layer(q, k, val, n, fields):
                print(json.dumps(r, allow_nan=False), file=out, flush=True)
        del branch, queries
        assert all(c.offset == n for c in layers)
