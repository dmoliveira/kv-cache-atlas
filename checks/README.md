# 🍎 Reproduce the Apple Silicon results

[Interactive M5 Pro results](https://dmoliveira.github.io/kv-cache-atlas/#mac) · [All 30 comparisons](RESULTS.md) · [360 rows of CSV](../docs/data/mac.csv) · [Raw JSONL](runs/) · [File manifest](manifest.json)

For **output limits**, see the [32 vs 128 protocol](reuse/EXTENDED.md), [36 matched pairs](../docs/data/extended.csv) and [highlighted continuations](https://dmoliveira.github.io/kv-cache-atlas/#extended).

For **document questions**, see [the LongBench pilot](reuse/QA.md), [108 answers](../docs/data/qa.csv) and [per-question changes](https://dmoliveira.github.io/kv-cache-atlas/#qa).

For **live stopping after a seven-digit answer**, see the [paired protocol](reuse/LIVE.md), [162 pairs](../docs/data/live.csv) and [interactive results](https://dmoliveira.github.io/kv-cache-atlas/#live).

For **the same facts at different positions**, see the [rotation protocol](reuse/MOVE.md), [162 answers](../docs/data/move.csv) and [interactive results](https://dmoliveira.github.io/kv-cache-atlas/#move).

For **mixed precision by layer**, compare [six placements and four controls](https://dmoliveira.github.io/kv-cache-atlas/#depth). See the [protocol](reuse/DEPTH.md) and [all results](reuse/DEPTH-RESULTS.md).

For **three TurboQuant seeds**, see the [protocol](transfer/SEEDS.md), [all scores](transfer/SEEDS-RESULTS.md) and [interactive comparisons](https://dmoliveira.github.io/kv-cache-atlas/#seeds).

For **key versus value precision** and **16-token selection**, see the [bit grid and matched controls](reuse/ALLOCATION.md), [protocol and commands](reuse/BUDGET.md), [816 generations](../docs/data/allocation.csv), and [432 attention checks](../docs/data/attention.csv).

For **partially known questions**, see the [16 question sets](reuse/GUIDES.md) and [840 answers](../docs/data/guides.csv). The combined file includes the 360 original answers.

For **one document and several questions**, see the [cache reuse protocol](reuse/README.md), [shared-cache scores](reuse/RESULTS.md) and [interactive answer grid](https://dmoliveira.github.io/kv-cache-atlas/#reuse).

For **question visibility**, see the [three selection rules](visibility/README.md), [paired answer changes](visibility/RESULTS.md) and [layer and position maps](https://dmoliveira.github.io/kv-cache-atlas/#visibility).

For **RULER and LongBench samples**, see the [six-policy experiment](transfer/README.md), [scores and answer costs](transfer/RESULTS.md) and [interactive task comparison](https://dmoliveira.github.io/kv-cache-atlas/#tasks).

For **greedy generation over 8K–64K tokens**, see the [paired llama.cpp and MLX protocol](long/README.md), [all 28 configurations](long/RESULTS.md) and [interactive answers](https://dmoliveira.github.io/kv-cache-atlas/#long).

The pretrained benchmark and the single-layer checks below answer different questions. The first scores a fixed question on a text decoder. The second isolates tensor shapes and storage with small synthetic inputs.

## Text retrieval on three pretrained models

We evaluated an Apple M5 Pro with 64 GiB of unified memory on 1 January 2027 UTC. The run used the Metal GPU, Python 3.11 from oMLX 0.8.9, MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1 and tokenizers 0.23.3. The command below invokes that Python environment directly. It does not send requests to an inference server.

| Key | Pinned MLX files | Route | Stored KV at 4,096 tokens, full → TurboQuant |
| --- | --- | --- | ---: |
| `vl4` | [Qwen3-VL 4B Instruct](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) | MLX-VLM text decoder | 576 → 148.5 MiB |
| `vl8` | [Qwen3-VL 8B Instruct](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457) | MLX-VLM text decoder | 576 → 148.5 MiB |
| `phi` | [Phi-4 Reasoning](https://huggingface.co/mlx-community/Phi-4-reasoning-4bit/tree/9af311f3374d0089c3803c4f072c2c5ae9fdd8ba) | MLX-LM with the adapter below | 800 → 206.25 MiB |

All three checkpoints use 4-bit weights. No images, chat templates, tools, sampling or free-form generation enter the score. The Phi wrapper routes only TurboQuant attention through MLX-VLM inside this process. This is an experimental integration. The MLX-LM project itself has a [separate evidence record](https://dmoliveira.github.io/kv-cache-atlas/#test/tq?engine=MLX-LM).

### Run one checkpoint

Use the exact model folder from the table. The [manifest](manifest.json) lists the required config, tokenizer and safetensor shards. The script verifies byte sizes and SHA-256 digests or Git blob IDs before loading. A checkout containing only large-file pointers will fail validation. The benchmark runs offline once the model files are present.

~~~bash
mkdir -p dist/replay
weights="$HOME/models/Qwen3-VL-4B-Instruct-4bit"
bash checks/replay.sh vl4 "$weights" dist/replay/vl4.jsonl --quick
bash checks/replay.sh vl4 "$weights" dist/replay/vl4.jsonl
~~~

Use `--quick` for one warm-up through all five policies without writing a file. The full run writes a **new** file with 120 rows. Choose a new output name on subsequent runs. Change the key, model directory and output together for `vl8` or `phi`. To use another Python 3.11 environment with the same packages, substitute `python3 checks/replay.py` for `bash checks/replay.sh`. Different builds can change dispatch, memory accounting and timing.

### What is matched

1. The [prompt generator](replay.py) seeds the distractors with 467 plus the probe index. Each 1,024- or 4,096-token prefix contains a named registry entry starting around 10%, 50% or 95% of its length. The four correct labels A to D occur once each at every depth. Names repeat across checkpoints and lengths.
2. For each probe the model prefills one 16-bit KV cache in 512-token chunks. Five policies branch from this exact state. The question stays outside the prefix. All policies consume the same 20 question tokens, including any leading newline padding, one at a time. We record the SHA-256 of the JSON token ID list as `digest`.
3. We take the largest final logit among the four single-token choices with a leading space. The first maximum wins a tie. A correct answer by chance has probability 1/4 under uniform guessing. There are 72 matched cases and 360 policy observations. These are repeated variants of 12 prompts.
4. One 1,024-token warm-up per checkpoint exercises all policies and is excluded from the data. The recorded order rotates by one place per probe. This reduces ordering bias but leaves some compilation, background load and thermal effects. Each case runs once.
5. Full KV reuses the shared tensors. Affine KV uses 64-value groups and 8 or 4 bits. TurboQuant uses 4 bits, seed 0 and all layers. Rotating KV starts with the first four and latest 508 positions and maintains the original absolute offset. Every policy benefits from the full prefill. Evicting during prefill would be a different test.

### Read the measurements

- `cache_bytes` sums cache-reported sizes across layers immediately after setup. It includes affine metadata and excludes model weights, rotation tables, scratch space and future question tokens. Both prefix lengths align with the cache allocation blocks.
- `prefill_ms` and `prefill_peak` belong to **one shared prefill**, repeated in its five rows. Count them once per probe. `convert_ms` covers creating the branch and materializing the cache. `decode_ms` covers 20 fixed forward steps, including MLX evaluation and final synchronization. The chart shows the median of `20,000 / decode_ms`, in steps per second. It separates setup and prefill.
- `ready_bytes` is active MLX memory after branch creation. `peak_bytes` is the MLX peak after resetting the counter before decode. Both include resident weights and the original prefix. Neither is whole-system memory. A server that frees the original prefix or shares a batch will behave differently.
- The CSV includes raw bytes, timings, labels and logits. Probe and order indices start at zero in the files and probes start at one in the chart. Percentiles interpolate linearly between adjacent values at rank `p × (n − 1)`. With 12 samples the slowest observations dominate the high percentiles.

### Observed limits

Across the six model and length settings, full KV, affine 8-bit and TurboQuant each answered 70 of 72 correctly. Affine 4-bit answered 72, flipping two Phi misses. The rotating cache answered 39, including all 24 late probes and only 7 of 24 early ones. Surviving states can carry information about evicted positions. Differences on this small task do not demonstrate general quality gains.

Summing the same 1,440 fixed decode steps for each policy gives 89.08 s for full KV, 106.50 s for affine 8-bit, 102.92 s for affine 4-bit, 132.97 s for TurboQuant and 81.59 s for rotating KV. These totals exclude setup. All three quantized runs took longer in aggregate. The faster rotating run lost 31 correct answers. Every probe used one question, with no retries. Check the [individual settings](RESULTS.md) before selecting a policy.

## Single-layer checks

These scripts use Apple Silicon and the MLX environment packaged with oMLX 0.8.9. The reference versions were MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f and MLX-VLM 0.8.1. A different application build can change module locations, buffer layouts and supported attention masks.

Run the scripts from the repository root on a compatible Mac.

~~~bash
bash checks/smoke.sh
bash checks/layers.sh
~~~

- The first script appends 512 positions in four steps to five cache types, for each of three head geometries. It checks the shape and finiteness of a single attention result and records buffer sizes.
- The second runs a 255-position causal prefill and one decode step through five randomly initialized attention modules. The configuration file records the public source repository and exact revision of each layout.
- Results go to the ignored files `checks/smoke.json` and `checks/layers.json`. The published [cache results](../docs/data/cache-checks.csv) and [layer results](../docs/data/layer-checks.csv) stay unchanged.
- The tests require no pretrained weights. They cannot validate full-model accuracy, speed, energy use or peak memory.

[Inspect the results in the atlas](https://dmoliveira.github.io/kv-cache-atlas/#checks)
