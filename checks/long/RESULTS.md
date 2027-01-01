# 🧭 Long-context results on Apple Silicon

[Explore the charts](https://dmoliveira.github.io/kv-cache-atlas/#long) · [Reproduce](README.md) · [Summary CSV](../../docs/data/long-summary.csv) · [Matched answers](../../docs/data/long-cases.csv)

One Llama 3.2 1B Instruct GGUF, seven cache configurations and four archive lengths on a 64 GiB M5 Pro. Follow a policy name to inspect its answers. Every long trial has a 1,024-token control with the same target facts and questions.

**Read each column separately.** KV is the prefix payload. llama.cpp reserves room for 66,048 positions and stores its selected format during prefill. MLX shares a full prefill across policies, then converts the cache. The conversion cost appears under Setup. Neither size is a process peak.

Decode rate is the median of three timed 24-token replays. First is the median warm time to a first token across 11 user turns. Prefill adds the timed archive chunks up to that length. The nine tasks include three lookups, two arithmetic questions, two Python expressions and two conversations. A conversation needs two correct turns.

Lost counts tasks correct at 1K and wrong at the selected length. Gained counts the reverse. The archive and distractors change with length, and the sample is small. Scores alone cannot isolate a cache effect.

## Where did the answers change?

| Task family | 1K passed | Long passed | Pass at both | Only 1K | Only long | Miss at both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Retrieval | 84/84 | 72/84 | 72 | 12 | 0 | 0 |
| Reasoning | 0/56 | 0/56 | 0 | 0 | 0 | 56 |
| Python | 0/56 | 0/56 | 0 | 0 | 0 | 56 |
| Conversation | 55/56 | 56/56 | 55 | 0 | 1 | 0 |

The same [middle lookup at 16K](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp16&size=16384&case=middle) accounts for seven lost answers across the seven policies. At 64K the [MLX affine 4-bit locker exchange](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=mlx4&case=recall) passes after a miss at 1K. A higher score at a longer prefix can occur in this test.

## Compare each cache with its runtime baseline

Each row includes the same 36 long tasks in 44 user turns. Generation time sums the individual answer times, excluding archive prefill, conversion and the fixed replay. Answer lengths can differ. Compare timings with the observed output token count and use the fixed replays below to hold decode work constant.

| Runtime | Policy | Passed | Change vs 16-bit | Turns | Generated tokens | Total generation s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| llama.cpp | F16 | 19/36 | +0 | 44 | 121 | 10.46 |
| llama.cpp | Q8_0 | 18/36 | -1 | 44 | 137 | 9.82 |
| llama.cpp | Q4_0 | 18/36 | -1 | 44 | 120 | 9.17 |
| MLX | FP16 | 19/36 | +0 | 44 | 121 | 13.00 |
| MLX | Affine 8-bit | 19/36 | +0 | 44 | 121 | 27.38 |
| MLX | Affine 4-bit | 18/36 | -1 | 44 | 152 | 29.36 |
| MLX | TurboQuant 4-bit | 17/36 | -2 | 44 | 113 | 68.27 |

## 8,192 tokens

| Runtime | KV policy | KV MiB | Prefill s | Setup ms | Steps/s | First ms | 1K | Long | Lost | Gained |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llama.cpp | [F16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=cpp16) | 256 | 3.87 | — | 71.23 | 58.3 | 5/9 | **5/9** | 0 | 0 |
| llama.cpp | [Q8_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=cpp8) | 136 | 4.61 | — | 96.98 | 45.2 | 5/9 | **5/9** | 0 | 0 |
| llama.cpp | [Q4_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=cpp4) | 72 | 3.66 | — | 73.29 | 42.8 | 5/9 | **5/9** | 0 | 0 |
| MLX | [FP16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=mlx16) | 256 | 2.61 | — | 45.85 | 66.7 | 5/9 | **5/9** | 0 | 0 |
| MLX | [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=mlx8) | 136 | 2.61 | 55.5 | 25.32 | 83.6 | 5/9 | **5/9** | 0 | 0 |
| MLX | [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=mlx4) | 72 | 2.61 | 116.9 | 35.04 | 81.5 | 5/9 | **5/9** | 0 | 0 |
| MLX | [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=8192&mode=tq4) | 68 | 2.61 | 1498.7 | 5.33 | 690.6 | 5/9 | **5/9** | 0 | 0 |

## 16,384 tokens

| Runtime | KV policy | KV MiB | Prefill s | Setup ms | Steps/s | First ms | 1K | Long | Lost | Gained |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llama.cpp | [F16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=cpp16) | 512 | 10.00 | — | 41.06 | 72.7 | 5/9 | **4/9** | 1 | 0 |
| llama.cpp | [Q8_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=cpp8) | 272 | 10.45 | — | 53.36 | 70.6 | 5/9 | **4/9** | 1 | 0 |
| llama.cpp | [Q4_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=cpp4) | 144 | 9.03 | — | 42.58 | 74.5 | 5/9 | **4/9** | 1 | 0 |
| MLX | [FP16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=mlx16) | 512 | 7.47 | — | 16.13 | 87.8 | 5/9 | **4/9** | 1 | 0 |
| MLX | [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=mlx8) | 272 | 7.47 | 89.3 | 12.18 | 172.4 | 5/9 | **4/9** | 1 | 0 |
| MLX | [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=mlx4) | 144 | 7.47 | 214.9 | 10.99 | 115.8 | 5/9 | **4/9** | 1 | 0 |
| MLX | [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=tq4) | 136 | 7.47 | 536.7 | 9.18 | 504.2 | 5/9 | **4/9** | 1 | 0 |

## 32,768 tokens

| Runtime | KV policy | KV MiB | Prefill s | Setup ms | Steps/s | First ms | 1K | Long | Lost | Gained |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llama.cpp | [F16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=cpp16) | 1024 | 29.20 | — | 19.77 | 154.9 | 5/9 | **5/9** | 0 | 0 |
| llama.cpp | [Q8_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=cpp8) | 544 | 30.41 | — | 31.39 | 107.5 | 5/9 | **5/9** | 0 | 0 |
| llama.cpp | [Q4_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=cpp4) | 288 | 26.56 | — | 27.60 | 105.9 | 5/9 | **5/9** | 0 | 0 |
| MLX | [FP16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=mlx16) | 1024 | 21.03 | — | 12.06 | 112.2 | 5/9 | **5/9** | 0 | 0 |
| MLX | [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=mlx8) | 544 | 21.03 | 557.4 | 6.35 | 252.4 | 5/9 | **5/9** | 0 | 0 |
| MLX | [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=mlx4) | 288 | 21.03 | 328.7 | 12.46 | 305.4 | 5/9 | **5/9** | 0 | 0 |
| MLX | [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=32768&mode=tq4) | 272 | 21.03 | 862.0 | 5.26 | 828.0 | 5/9 | **5/9** | 0 | 0 |

## 65,536 tokens

| Runtime | KV policy | KV MiB | Prefill s | Setup ms | Steps/s | First ms | 1K | Long | Lost | Gained |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llama.cpp | [F16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=cpp16) | 2048 | 104.71 | — | 24.84 | 208.5 | 5/9 | **5/9** | 0 | 0 |
| llama.cpp | [Q8_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=cpp8) | 1088 | 93.11 | — | 28.18 | 201.4 | 5/9 | **4/9** | 1 | 0 |
| llama.cpp | [Q4_0](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=cpp4) | 576 | 94.79 | — | 32.77 | 202.8 | 5/9 | **4/9** | 1 | 0 |
| MLX | [FP16](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=mlx16) | 2048 | 55.50 | — | 25.64 | 95.8 | 5/9 | **5/9** | 0 | 0 |
| MLX | [Affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=mlx8) | 1088 | 55.50 | 337.2 | 10.27 | 437.0 | 5/9 | **5/9** | 0 | 0 |
| MLX | [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=mlx4) | 576 | 55.50 | 394.8 | 7.31 | 426.7 | 4/9 | **4/9** | 1 | 1 |
| MLX | [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?size=65536&mode=tq4) | 544 | 55.50 | 1547.1 | 4.37 | 1742.1 | 5/9 | **3/9** | 2 | 0 |
