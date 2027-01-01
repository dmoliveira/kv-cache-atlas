"""No prompt or weights, only tiny synthetic attention tensors. Read-only oMLX runtime."""

import json
import math
import os
import sys
from pathlib import Path

app = Path("/Applications/oMLX.app/Contents/Resources")
root = app / "Python/framework-mlx-base/lib/python3.11/site-packages"
sys.path.insert(0, str(root))
os.environ["HF_HUB_OFFLINE"] = "1"
import mlx.core as mx

print("device", mx.default_device(), mx.metal.is_available(), flush=True)
from mlx_lm.models.base import scaled_dot_product_attention
from mlx_lm.models.cache import KVCache, QuantizedKVCache, RotatingKVCache
from mlx_vlm.turboquant import TurboQuantKVCache

res = []
for name, hkv, hq, d in [
    ("Phi-4-reasoning", 10, 40, 128),
    ("Llama 3.1 8B / Qwen3-4B", 8, 32, 128),
    ("Qwen4 global", 2, 16, 256),
]:
    mx.random.seed(467)
    k, v = [mx.random.normal((1, hkv, 512, d)).astype(mx.float16) for _ in (0, 1)]
    q = mx.random.normal((1, hq, 1, d)).astype(mx.float16)
    scale = 1 / math.sqrt(d)
    ref = mx.fast.scaled_dot_product_attention(q, k, v, scale=scale)
    mx.eval(ref)
    for tag, c in [
        ("FP16", KVCache()),
        ("MLX affine 8", QuantizedKVCache(64, 8)),
        ("MLX affine 4", QuantizedKVCache(64, 4)),
        ("TurboQuant 4", TurboQuantKVCache(bits=4)),
        ("Rotating 256", RotatingKVCache(256, keep=4)),
    ]:
        try:
            for start, end in [(0, 255), (255, 256), (256, 511), (511, 512)]:
                a, b = c.update_and_fetch(k[:, :, start:end, :], v[:, :, start:end, :])
            if tag.startswith("Turbo"):
                y = c.decode_attention(q, a, b, scale=scale)
            else:
                y = scaled_dot_product_attention(
                    q, a, b, cache=c, scale=scale, mask=None
                )
            mx.eval(y)
            assert y.shape == ref.shape and mx.all(mx.isfinite(y)).item()
            print(name, tag, c.offset, c.nbytes, flush=True)
            res.append(
                {
                    "shape": name,
                    "mode": tag,
                    "n": c.offset,
                    "hkv": hkv,
                    "hq": hq,
                    "width": d,
                    "bytes": c.nbytes,
                    "finite": True,
                }
            )
        except Exception as e:  # noqa: BLE001 - record each failing case before asserting the suite
            print(type(e).__name__, str(e)[:176], flush=True)
            res.append(
                {"shape": name, "mode": tag, "finite": False, "error": str(e)[:144]}
            )
(Path(__file__).parent / "smoke.json").write_text(json.dumps(res, indent=2))
assert all(t["finite"] for t in res)
