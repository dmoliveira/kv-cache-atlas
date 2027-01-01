"""Replay a text lookup after a shared, full precision prefill. No network access."""

import argparse
import hashlib
import json
import math
import os
import random
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import mlx.core as mx
from mlx_lm.models.cache import KVCache, RotatingKVCache
from mlx_vlm.turboquant import TurboQuantKVCache
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
MODELS = json.loads((HERE / "manifest.json").read_text())
MODES = ("full", "a8", "a4", "tq4", "ring")
LABELS = "ABCD"
DEPTHS = (10, 50, 95)
STEPS = 20
SEED = 467


def validate(folder, info):
    names = {p.name for p in folder.glob("model*.safetensors")}
    assert names == {f for f in info["files"] if f.endswith(".safetensors")}
    for name, spec in info["files"].items():
        file = folder / name
        assert file.stat().st_size == spec["bytes"], name
        if spec["sha256"]:
            with file.open("rb") as stream:
                assert (
                    hashlib.file_digest(stream, "sha256").hexdigest() == spec["sha256"]
                ), name
        else:
            content = file.read_bytes()
            header = f"blob {len(content)}\0".encode()
            assert hashlib.sha1(header + content).hexdigest() == spec["git"], name


def load(key, folder):
    if key == "phi":
        from mlx_lm.models import phi3
        from mlx_lm.utils import load_model
        from mlx_vlm.models.base import scaled_dot_product_attention

        model, _ = load_model(folder)
        # Only this experiment routes TurboQuant decode through MLX-VLM.
        # Keep MLX-LM's usual dispatcher for all other modes.
        normal = phi3.scaled_dot_product_attention

        def dispatch(q, k, v, cache, scale, mask):
            op = (
                scaled_dot_product_attention
                if isinstance(cache, TurboQuantKVCache)
                else normal
            )
            return op(q, k, v, cache=cache, scale=scale, mask=mask)

        phi3.scaled_dot_product_attention = dispatch

        def forward(tokens, cache):
            return model(tokens, cache=cache)[:, -1, :]
    else:
        from mlx_vlm.utils import load_model

        model = load_model(folder).language_model

        def forward(tokens, cache):
            return model(tokens, cache=cache, logits_to_keep=1).logits[:, -1, :]

    model.eval()
    return (
        forward,
        len(model.layers),
        Tokenizer.from_file(str(folder / "tokenizer.json")),
    )


def prompt(tokenizer, size, index):
    """Answers are balanced at each location. The question is outside the prefill."""

    def encode(text):
        return tokenizer.encode(text, add_special_tokens=False).ids

    rng = random.Random(SEED + index)
    depth = DEPTHS[index % 3]
    label = LABELS[(index // 3 + index % 3) % 4]
    name = (
        "cedar",
        "pearl",
        "violet",
        "ocean",
        "stone",
        "amber",
        "tiger",
        "plum",
        "olive",
        "river",
        "maple",
        "lemon",
    )[index]
    choices = [encode(" " + x) for x in LABELS]
    assert all(len(c) == 1 for c in choices)
    question = encode(
        f"\nQuestion: What is the label for {name}? Give one letter.\nAnswer:"
    )
    assert len(question) <= STEPS
    question = encode("\n") * (STEPS - len(question)) + question
    assert len(question) == STEPS
    head = encode(
        "Read the registry. Find the requested item and copy its label exactly.\n"
    )
    entry = encode(f"\nItem {name} has label {label}.\n")
    pos = size * depth // 100
    noise = []
    for i in range(size // 4):
        noise.extend(encode(f"Item {i:04} has label {rng.choice(LABELS)}.\n"))
        if len(noise) >= size:
            break
    # Only truncate the surrounding distractors, never the registry entry.
    context = head + noise[: pos - len(head)] + entry + noise[pos + len(entry) : size]
    assert len(context) == size and context[pos : pos + len(entry)] == entry
    checksum = hashlib.sha256(json.dumps(context + question).encode()).hexdigest()
    return context, question, [c[0] for c in choices], label, depth, checksum


def branch(original, mode):
    if mode == "full":
        replica = KVCache()
        replica.state = original.state
        return replica
    if mode in ("a4", "a8"):
        return original.to_quantized(group_size=64, bits=int(mode[1]))
    keys, values = original.keys_and_values()
    if mode == "tq4":
        replica = TurboQuantKVCache(bits=4, seed=0)
        replica.update_and_fetch(keys, values)
        return replica
    assert mode == "ring" and original.offset >= 512
    replica = RotatingKVCache(max_size=512, keep=4)
    for attr, tensor in (("keys", keys), ("values", values)):
        setattr(
            replica,
            attr,
            mx.concatenate([tensor[..., :4, :], tensor[..., -508:, :]], axis=2),
        )
    # Preserve absolute rotary positions. The next write replaces slot four.
    replica.offset = original.offset
    replica._idx = 512
    return replica


def elapsed(start):
    return (perf_counter_ns() - start) / 1e6


def measure(forward, original, mode, suffix, choices):
    start = perf_counter_ns()
    cache = [branch(c, mode) for c in original]
    mx.eval([c.state[:2] for c in cache])
    mx.synchronize()
    convert_ms = elapsed(start)
    total = sum(c.nbytes for c in cache)
    mx.reset_peak_memory()
    ready = mx.get_active_memory()
    start = perf_counter_ns()
    for tokens in suffix:
        logits = forward(tokens, cache)
        mx.eval(logits)
    mx.synchronize()
    wall = elapsed(start)
    peak = mx.get_peak_memory()
    assert all(c.offset == original[0].offset + STEPS for c in cache)
    assert mx.all(mx.isfinite(logits)).item()
    scores = logits[0, mx.array(choices)].astype(mx.float32).tolist()
    pred = LABELS[scores.index(max(scores))]
    return {
        "mode": mode,
        "cache_bytes": total,
        "prediction": pred,
        "logits": scores,
        "convert_ms": round(convert_ms, 4),
        "decode_ms": round(wall, 4),
        "ready_bytes": ready,
        "peak_bytes": peak,
    }


def trial(forward, layers, tokenizer, key, size, index):
    ids, question, choices, expected, depth, digest = prompt(tokenizer, size, index)
    suffix = [mx.array([[i]]) for i in question]
    context = mx.array([ids])
    mx.eval(context, suffix)
    original = [KVCache() for _ in range(layers)]
    mx.synchronize()
    mx.reset_peak_memory()
    start = perf_counter_ns()
    for offset in range(0, size, 512):
        logits = forward(context[:, offset : offset + 512], original)
        mx.eval(logits, [layer.state[:2] for layer in original])
    mx.synchronize()
    prefill_ms = elapsed(start)
    prefill_peak = mx.get_peak_memory()
    assert mx.all(mx.isfinite(logits)).item()
    dtype = str(original[0].keys.dtype).split(".")[-1]
    assert dtype in ("float16", "bfloat16")
    # Rotate the starting position across trials to distribute warm-cache effects.
    turn = index % len(MODES)
    order = MODES[turn:] + MODES[:turn]
    for place, mode in enumerate(order):
        data = measure(forward, original, mode, suffix, choices)
        assert all(layer.offset == size for layer in original)
        assert math.isfinite(data["decode_ms"]) and data["decode_ms"] > 0
        yield dict(
            model=key,
            prefix=size,
            probe=index,
            depth=depth,
            digest=digest,
            answer=expected,
            layers=layers,
            dtype=dtype,
            steps=STEPS,
            prefill_ms=round(prefill_ms, 4),
            prefill_peak=prefill_peak,
            order=place,
            **data,
        )


def run(key, folder, output, quick=False):
    assert mx.metal.is_available() and mx.default_device() == mx.gpu
    mx.random.seed(SEED)
    print(
        {p: version(p) for p in ["mlx", "mlx-lm", "mlx-vlm", "tokenizers"]}, flush=True
    )
    forward, layers, tokenizer = load(key, folder)
    print("Loaded", key, layers, "layers", flush=True)
    warm = list(trial(forward, layers, tokenizer, key, 1024, 0))
    print(
        "Excluded warm-up",
        [(r["mode"], r["cache_bytes"], r["prediction"]) for r in warm],
        flush=True,
    )
    if quick:
        return
    with output.open("x") as stream:
        for size in (1024, 4096):
            for i in range(12):
                rows = list(trial(forward, layers, tokenizer, key, size, i))
                for r in rows:
                    print(json.dumps(r, allow_nan=False), file=stream)
                stream.flush()
                print(
                    key,
                    size,
                    i,
                    rows[0]["answer"],
                    {r["mode"]: r["prediction"] for r in rows},
                    flush=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=MODELS)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    validate(args.folder, MODELS[args.key])
    run(args.key, args.folder, args.output, args.quick)
