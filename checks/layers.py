"""Exercise one random attention module per model config on the bundled MLX. No downloaded weights."""

import json
import os
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(
    0,
    "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages",
)
import mlx.core as mx
from mlx_lm.models import deepseek_v2, kimi_linear, llama, phi3, qwen3
from mlx_lm.models.cache import KVCache

base = Path(__file__).resolve().parent
configs = json.loads((base / "configs.json").read_text())
res = []


def run(m, attention, key):
    c = configs[key]
    mx.random.seed(2067)
    args = m.ModelArgs.from_dict(c["cfg"])
    a = attention(args)
    a.set_dtype(mx.float16)
    x = mx.random.normal((1, 256, args.hidden_size)).astype(mx.float16) * 0.02
    kv = KVCache()
    y = a(
        x[:, :255, :], mask=mx.arange(255)[:, None] >= mx.arange(255)[None, :], cache=kv
    )
    z = a(x[:, 255:, :], cache=kv)
    mx.eval(y, z, *(kv.keys, kv.values))
    assert (
        bool(mx.all(mx.isfinite(z)).item())
        and z.shape == (1, 1, args.hidden_size)
        and kv.offset == 256
    )
    return {
        "model": c["repo"],
        "source": c["commit"],
        "attention": m.__name__ + "." + attention.__name__,
        "positions": kv.offset,
        "bytes": kv.nbytes,
        "bytes_per_token_per_layer": kv.nbytes // kv.offset,
        "tensors": [list(t.shape) for t in (kv.keys, kv.values)],
        "dtype": [str(t.dtype) for t in (kv.keys, kv.values)],
        "finite": True,
    }


for m, attention, key in [
    (deepseek_v2, deepseek_v2.DeepseekV2Attention, "ds"),
    (kimi_linear, kimi_linear.KimiMLAAttention, "kimi"),
    (llama, llama.Attention, "l31"),
    (qwen3, qwen3.Attention, "q4"),
    (phi3, phi3.Attention, "phi"),
]:
    try:
        r = run(m, attention, key)
    except Exception as e:  # noqa: BLE001 - record each failing case before asserting the suite
        r = {"model": key, "finite": False, "error": repr(e)[:380]}
    print(r, flush=True)
    res.append(r)
    mx.clear_cache()
(base / "layers.json").write_text(json.dumps(res, indent=2))
assert all(t["finite"] for t in res)
