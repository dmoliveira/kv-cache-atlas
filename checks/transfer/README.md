# 🧪 RULER and LongBench samples on Apple silicon

[Explore individual answers](https://dmoliveira.github.io/kv-cache-atlas/#tasks) · [Results and costs](RESULTS.md) · [Download the CSV](../../docs/data/task-runs.csv) · [Raw JSONL](runs/) · [Input manifest](inputs.json)

The [three-seed follow-up](../transfer/SEEDS.md) checks the same prompts at four key/value bit splits. [Inspect full and partial scores](../transfer/SEEDS-RESULTS.md).

**Question.** At roughly one quarter of the original cache size, how much does it matter whether a policy keeps all positions or discards three quarters of them?

This is an exploratory sample of 18 prompts. The 216 original answers are two text decoders × six policies × 18 prompts. A follow-up repeats the same three four-value prompts at a longer output limit for **every** policy and model. The 36 repeated answers are separate from the original scores. The benchmark names identify the source tasks. Official leaderboard results use other prompts, datasets, lengths, sample counts and generation settings.

## Source material

- [RULER paper](https://arxiv.org/abs/2404.06654) and [NVIDIA scoring functions](https://github.com/NVIDIA/RULER/blob/db43f92ff634bbce1c33d1fb15858aec4bba509a/scripts/eval/synthetic/constants.py). We use [lighteval’s Qwen 8K generation](https://huggingface.co/datasets/lighteval/RULER-8192-Qwen-3/tree/20332844dad052074010dc43056402f179ee2be2). Take indices 0–2 from each of `niah_single_1`, `niah_multikey_2`, `niah_multivalue` and `vt`.
- [LongBench paper](https://arxiv.org/abs/2308.14508), [original archive](https://huggingface.co/datasets/zai-org/LongBench/tree/5e628be450b7e67fb7ae6e201bd6d8f7056f7672), [prompt templates](https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/config/dataset2prompt.json) and [metrics](https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/metrics.py). Take the first three records in file order for each of `passage_retrieval_en` and `passage_count`. This uses the original LongBench release.
- We selected tasks and indices before scoring. The local [preparation script](prepare.py) checks the size and SHA-256 digest of every downloaded input. The public records include source IDs, targets, prompt token digests and generated continuations. Source documents, prepared prompts and model files stay local.
- [4B Instruct 4-bit weights](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) and [8B Instruct 4-bit weights](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457). Both are Qwen3-VL text decoders. [File checks](../manifest.json) cover the config, tokenizer and each weight shard. There are no images.

## Reproduce

The recorded environment was an M5 Pro with 64 GiB unified memory on 1 January 2027 UTC. It used Metal, Python 3.11 from oMLX 0.8.9, MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1 and tokenizers 0.23.3. DuckDB 1.4.4 is only needed to read the source parquet files. Run from the repository root. Set `VL4_DIR` and `VL8_DIR` to local directories containing the pinned models.

~~~bash
python3.11 -m venv dist/task-env
dist/task-env/bin/python -m pip install duckdb==1.4.4
dist/task-env/bin/python checks/transfer/prepare.py dist/task-inputs
prompts=dist/task-inputs/prompts.json
bash checks/transfer/apple.sh vl4 "$VL4_DIR" "$prompts" dist/vl4.jsonl
bash checks/transfer/apple.sh vl8 "$VL8_DIR" "$prompts" dist/vl8.jsonl
bash checks/transfer/apple.sh vl4 "$VL4_DIR" "$prompts" dist/vl4-128.jsonl --retest
bash checks/transfer/apple.sh vl8 "$VL8_DIR" "$prompts" dist/vl8-128.jsonl --retest
~~~

The first step fetches the pinned datasets. [apple.sh](apple.sh) invokes the installed oMLX Python environment. With the same packages available in a separate environment, invoke [measure.py](measure.py) directly. Measurement runs offline. The runner checks the prepared prompt digest, verifies the weights and refuses to overwrite results. Choose fresh output paths for a repeat. Use `--limit 1` without `--retest` for a quick check. The [offline validation](../../scripts/transfer_data.py) runs during the normal atlas build without a GPU, network, DuckDB or model files.

## What stays fixed

1. Split each original example into a shared prefix, question and answer cue. Wrap it as a single Qwen user turn followed by the assistant cue. Tokenize prefix and suffix separately. The prefix spans 7,503 to 16,289 tokens before the question. Both models see identical token IDs. Each digest covers the JSON array of prefix, suffix and forced-trace IDs.
2. Exclude a short warm-up through every policy. Prefill one full BF16 cache per example in 512-token chunks. Branch from that state before asking the question. Rotate policy order by one place per example. Keep absolute rotary positions even if the stored cache shrinks. A policy cannot choose its retained tokens by looking at the question.
3. Decode greedily for one turn. Stop on token 151645 or 151643 or after 32 generated tokens. Save generated token IDs, text and stop reason. The displayed text starts **after** the supplied cue. Formatting and explanations can consume most of the budget.
4. All four-value answers under full KV and both quantizers hit the output cap. Repeat that entire task at 128 tokens, preserving the original order, prompts, scoring and cache settings. Check every original token sequence against the start of its longer repeat. The repeats test sensitivity to output length. Reusing the same inputs adds no independent examples. The extended answers consumed 4,360 tokens in total, up from 1,152 on the matched originals. No comparison added turns. Even at the longer limit 29 of the 36 outputs were capped.

## Policies

Both models use 36 layers, eight KV heads and width 128. The byte counts include key and value storage for a single retained position across all layers. The last three rules apply once after dense prefill. They keep `floor(prefix / 4)` positions per KV head and then append the question and generated tokens normally.

| Policy | Retention and representation | Bytes per retained position |
| --- | --- | ---: |
| Full KV | All positions in BF16 | 147,456 |
| Affine 4-bit | All positions, groups of 64 with scale and bias | 41,472 |
| TurboQuant 4-bit | MLX-VLM cache, seed 0, all positions with per-vector metadata | 38,016 |
| Recent only | Latest quarter of the prefix in BF16 | 147,456 |
| Sinks + recent | First four positions, then the most recent positions within budget | 147,456 |
| Key norm | First four, last 64 and the smallest middle key norms per layer and KV head | 147,456 |

The [selection code](measure.py) gathers matching values in the original order and the [quantizer adapter](../replay.py) reuses the shorter lookup experiment. The eviction rules are controlled variants inspired by windows, attention sinks and key-norm selection. A streaming implementation can evict during prefill and after every new token. This protocol freezes selection at one boundary.

## Scores and costs

- **RULER** uses the fraction of expected strings found in the response, ignoring case. A substring match can receive credit despite unrelated surrounding text. **LongBench** uses the fraction of extracted digit sequences matching the reference number. A response with no number earns zero. The [scorer](protocol.py) retains partial credit. A score of one means full credit under that rule. It does not guarantee clean formatting or factual explanations.
- `cache_bytes` is the logical cache payload before the question. It excludes model weights, unused capacity, rotation tables, temporary workspace and the dense source cache that remains available for the other branches. The experiment cannot establish a reduction in peak application memory.
- `prefill_ms` and `prefill_peak` describe the shared prefill and repeat across all six rows. Count them once per prompt and model. `setup_ms` times conversion or selection. `first_ms` starts with a ready cache and ends at the first predicted token. `wall_ms` includes that first step through generation stop. `additional_peak_bytes` is the MLX peak increase over active memory immediately after setup.
- `trace_ms` records three synchronized eight-step replays for example zero of each task. Before each replay the cache is trimmed back to its post-selection length. The explorer shows eight divided by the median duration in seconds. These forced steps use identical tokens. Natural answers can differ in length. The Mac was shared and load varied considerably.
- The [report](RESULTS.md) includes answer time and output tokens for each policy. Each comparison used one turn per prompt. On 4B both quantizers generated more tokens and took longer overall than full KV. On 8B TurboQuant also took longer, while affine 4-bit used fewer tokens with similar total time. Treat latency as a diagnostic. Compare more seeds, larger task slices and repeated runs on an idle machine before making a deployment decision.
