"""Read the same Llama 3.2 GGUF in MLX and reuse the full prefix for conversion."""

import ctypes as c

import mlx.core as mx
from mlx import nn
from mlx_lm.models import llama
from mlx_lm.models.cache import KVCache
from mlx_vlm.models.base import scaled_dot_product_attention as vlm_attention
from mlx_vlm.turboquant import TurboQuantKVCache

NAMES = {
    "attn_q": "self_attn.q_proj",
    "attn_k": "self_attn.k_proj",
    "attn_v": "self_attn.v_proj",
    "attn_output": "self_attn.o_proj",
    "attn_norm": "input_layernorm",
    "ffn_down": "mlp.down_proj",
    "ffn_up": "mlp.up_proj",
    "ffn_gate": "mlp.gate_proj",
    "ffn_norm": "post_attention_layernorm",
}


def rename(name):
    if name == "token_embd.weight":
        return "embed_tokens.weight"
    if name == "output_norm.weight":
        return "norm.weight"
    kind, n, key, part = name.split(".")
    assert kind == "blk"
    return f"layers.{n}.{NAMES[key]}.{part}"


original_attention = llama.scaled_dot_product_attention


def dispatch(q, k, v, cache, scale, mask):
    fn = vlm_attention if isinstance(cache, TurboQuantKVCache) else original_attention
    return fn(q, k, v, cache=cache, scale=scale, mask=mask)


class Apple:
    options = ("mlx16", "mlx8", "mlx4", "tq4")

    def __init__(self, model, cache):
        self.model = model
        self.cache = cache

    @classmethod
    def load(cls, file):
        assert mx.metal.is_available() and mx.default_device() == mx.gpu
        mx.set_cache_limit(256 * 1024**2)
        mx.random.seed(489)
        args = llama.ModelArgs(
            model_type="llama",
            hidden_size=2048,
            num_hidden_layers=16,
            intermediate_size=8192,
            num_attention_heads=32,
            num_key_value_heads=8,
            rms_norm_eps=1e-5,
            vocab_size=128256,
            head_dim=64,
            max_position_embeddings=131072,
            rope_theta=500000.0,
            rope_traditional=True,
            tie_word_embeddings=True,
            rope_scaling={
                "rope_type": "llama3",
                "factor": 32.0,
                "original_max_position_embeddings": 8192,
                "low_freq_factor": 1.0,
                "high_freq_factor": 4.0,
            },
        )
        # GGUF stores the Llama Q/K rows in adjacent-pair order. Cross-check the
        # frequency factors against this file before evaluating any prompts.
        arrays = mx.load(str(file))
        factors = arrays.pop("rope_freqs.weight")
        weights = {
            rename(k): v.astype(mx.float16) if v.dtype == mx.float32 else v
            for k, v in arrays.items()
        }
        model = llama.Model(args).model
        expected = factors * (
            args.rope_theta ** (mx.arange(0, args.head_dim, 2) / args.head_dim)
        )
        assert mx.allclose(
            expected, model.layers[0].self_attn.rope._freqs, rtol=1e-5
        ).item()
        nn.quantize(
            model,
            group_size=32,
            bits=4,
            class_predicate=lambda path, _: path + ".scales" in weights,
        )
        model.load_weights(list(weights.items()), strict=True)
        model.eval()
        mx.eval(model.parameters())
        llama.scaled_dot_product_attention = dispatch
        return cls(model, [KVCache() for _ in model.layers])

    @property
    def pos(self):
        return self.cache[0].offset

    def step(self, tokens, save=None):
        out = self.model(mx.array([tokens]), cache=self.cache)
        logits = self.model.embed_tokens.as_linear(out[:, -1, :])[0]
        pred = mx.argmax(logits)
        mx.eval(pred)
        if save is not None:
            import numpy as np

            data = np.asarray(logits.astype(mx.float32)).tobytes()
            assert len(data) == c.sizeof(save)
            c.memmove(save, data, len(data))
        return pred.item()

    def trim(self, n):
        for layer in self.cache:
            assert layer.offset >= n
            layer.trim(layer.offset - n)
            assert layer.offset == n

    def payload(self):
        return sum(layer.nbytes for layer in self.cache)

    def convert(self, mode):
        # Slice off capacity previously reserved for question tokens. Every
        # policy branches from the same populated positions in the full cache.
        for layer in self.cache:
            assert layer.offset == self.pos
            k, v = layer.keys_and_values()
            layer.state = (k, v, self.pos)
        if mode == "mlx16":
            return self

        def make(layer):
            if mode == "tq4":
                cache = TurboQuantKVCache(bits=4, seed=0)
                cache.update_and_fetch(*layer.keys_and_values())
            else:
                cache = layer.to_quantized(group_size=64, bits=int(mode[-1]))
            mx.eval(cache.state[:2])
            return cache

        cache = [make(layer) for layer in self.cache]
        mx.synchronize()
        return Apple(self.model, cache)
