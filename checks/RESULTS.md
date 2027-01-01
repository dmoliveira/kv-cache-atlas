# 🍎 M5 Pro · text retrieval

[Interactive view](https://dmoliveira.github.io/kv-cache-atlas/#mac) · [Procedure](README.md) · [All 360 observations](../docs/data/mac.csv)

Each row covers 12 four-choice lookups, split evenly across three depths. Within each block, all five policies start from the same prefill. The first row is the 16-bit baseline.

KV counts cache buffers at the end of setup. Timings and rates are medians. Each decode consists of 20 fixed question tokens. The MLX decode peak includes the model and the shared full prefix. A standalone server can have a different peak.

## Qwen3-VL-4B-Instruct-4bit

[Pinned weights](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) · [Raw measurements](runs/vl4.jsonl)

### 1,024 tokens · 432.0 ms prefill

| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=1024&mode=full) | 144 | 0.17 | 44.89 | 2.45 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=1024&mode=a8) | 76.5 | 6.85 | 25.48 | 2.36 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=1024&mode=a4) | 40.5 | 6.37 | 36.45 | 2.31 | 4/4 | 4/4 | 4/4 | **12/12** |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=1024&mode=tq4) | 37.125 | 83.27 | 21.79 | 2.31 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Rotating 512](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=1024&mode=ring) | 72 | 8.74 | 54.51 | 2.32 | 2/4 | 1/4 | 4/4 | **7/12** |

### 4,096 tokens · 3,396.0 ms prefill

| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=full) | 576 | 1.76 | 22.72 | 3.30 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=a8) | 306 | 24.00 | 18.38 | 3.07 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=a4) | 162 | 29.76 | 20.38 | 2.89 | 4/4 | 4/4 | 4/4 | **12/12** |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=tq4) | 148.5 | 255.22 | 13.17 | 2.91 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Rotating 512](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=ring) | 72 | 32.46 | 25.59 | 2.75 | 0/4 | 1/4 | 4/4 | **5/12** |

## Qwen3-VL-8B-Instruct-4bit

[Pinned weights](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457) · [Raw measurements](runs/vl8.jsonl)

### 1,024 tokens · 1,626.5 ms prefill

| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=1024&mode=full) | 144 | 0.24 | 20.67 | 4.64 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=1024&mode=a8) | 76.5 | 13.71 | 13.96 | 4.56 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=1024&mode=a4) | 40.5 | 15.08 | 14.95 | 4.50 | 4/4 | 4/4 | 4/4 | **12/12** |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=1024&mode=tq4) | 37.125 | 136.63 | 15.90 | 4.50 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Rotating 512](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=1024&mode=ring) | 72 | 10.93 | 15.05 | 4.51 | 1/4 | 3/4 | 4/4 | **8/12** |

### 4,096 tokens · 5,857.3 ms prefill

| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=4096&mode=full) | 576 | 1.93 | 18.01 | 5.47 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=4096&mode=a8) | 306 | 33.63 | 19.19 | 5.28 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=4096&mode=a4) | 162 | 19.66 | 18.56 | 5.08 | 4/4 | 4/4 | 4/4 | **12/12** |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=4096&mode=tq4) | 148.5 | 289.47 | 9.80 | 5.09 | 4/4 | 4/4 | 4/4 | **12/12** |
| [Rotating 512](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8&prefix=4096&mode=ring) | 72 | 34.66 | 19.63 | 4.93 | 1/4 | 1/4 | 4/4 | **6/12** |

## Phi-4-reasoning-4bit

[Pinned weights](https://huggingface.co/mlx-community/Phi-4-reasoning-4bit/tree/9af311f3374d0089c3803c4f072c2c5ae9fdd8ba) · [Raw measurements](runs/phi.jsonl)

The Phi experiment uses a local MLX-VLM adapter to decode with TurboQuant.

### 1,024 tokens · 2,566.4 ms prefill

| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=1024&mode=full) | 200 | 2.66 | 13.18 | 8.23 | 3/4 | 4/4 | 4/4 | **11/12** |
| [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=1024&mode=a8) | 106.25 | 19.72 | 12.07 | 8.14 | 3/4 | 4/4 | 4/4 | **11/12** |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=1024&mode=a4) | 56.25 | 23.78 | 11.81 | 8.06 | 4/4 | 4/4 | 4/4 | **12/12** |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=1024&mode=tq4) | 51.5625 | 189.12 | 10.00 | 8.06 | 3/4 | 4/4 | 4/4 | **11/12** |
| [Rotating 512](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=1024&mode=ring) | 100 | 29.59 | 14.72 | 8.07 | 2/4 | 1/4 | 4/4 | **7/12** |

### 4,096 tokens · 9,293.5 ms prefill

| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=4096&mode=full) | 800 | 1.07 | 10.53 | 9.41 | 4/4 | 3/4 | 4/4 | **11/12** |
| [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=4096&mode=a8) | 425 | 89.26 | 10.76 | 9.13 | 4/4 | 3/4 | 4/4 | **11/12** |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=4096&mode=a4) | 225 | 84.23 | 11.12 | 8.86 | 4/4 | 4/4 | 4/4 | **12/12** |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=4096&mode=tq4) | 206.25 | 419.21 | 11.14 | 8.87 | 4/4 | 3/4 | 4/4 | **11/12** |
| [Rotating 512](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi&prefix=4096&mode=ring) | 100 | 40.27 | 20.25 | 8.66 | 1/4 | 1/4 | 4/4 | **6/12** |
