# Stop as soon as the number closes

[Live results](https://dmoliveira.github.io/kv-cache-atlas/#live) · [162 pairs](../../docs/data/live.csv) · [4B observations](runs/vl4-live.jsonl) · [8B observations](runs/vl8-live.jsonl) · [Earlier replay](MOVE.md#replay-a-stop-after-the-number)

## Results

**All 162 live stops matched the predicted tokens exactly.** On a 64 GiB M5 Pro, we ran each prompt twice from the same prepared cache. Stopping at the first complete bold number reduced output from 2,504 to 1,534 tokens. Both decoders got 160 of 162 first numbers right. They made [the same two mistakes](https://dmoliveira.github.io/kv-cache-atlas/#live?model=vl4&mode=tq42&case=6).

| Qwen3-VL | Cache | Normal → live tokens | Faster pairs | Median time change |
| --- | --- | ---: | ---: | ---: |
| 4B | BF16 | 297 → 270 | 18/27 | −27 ms |
| 4B | Uniform | 378 → 264 | 20/27 | −52 ms |
| 4B | Split | 399 → 265 | 24/27 | −68 ms |
| 8B | BF16 | 274 → 247 | 24/27 | −95 ms |
| 8B | Uniform | 512 → 245 | 19/27 | −421 ms |
| 8B | Split | 644 → 243 | 23/27 | −1,019 ms |

**Most savings came from the 37 normal responses that hit the 32-token limit.** They accounted for 846 of the 970 saved tokens. All 37 were faster with the live stop. Across the other 125 pairs, 34 took longer. [Inspect a slower answer](https://dmoliveira.github.io/kv-cache-atlas/#live?model=vl8&mode=tq42&case=21).

The table reports median within-pair changes for cached questions. Timing excludes loading, prefill and cache setup. Both compressed caches use two-bit values and TurboQuant seed 0. Uniform uses four-bit keys. Split uses four-bit keys in the first half and three-bit keys in the rest. Each cache saw nine questions at three positions on one synthetic task. Each pair ran once on a shared machine.

All 162 fresh normal token sequences matched the archived runs. Every stopped sequence matched both the saved prediction and the prefix of its fresh control. All live responses closed a field. Neither wrong number was corrected by stopping. Both mistakes came from the same 4B uniform key appearing in two positions.

The aggregate cached answer time fell from 190.15 to 113.90 seconds. Large changes in a few long responses affect that total. The median per-pair difference was −67 ms. The order subsets below show how much variation remains. The units are milliseconds, computed from unrounded observations.

| Checkpoint | Cache | Normal ran first | Live stop ran first |
| --- | --- | ---: | ---: |
| 4B | BF16 | −36 | −21 |
| 4B | Uniform | −52 | −27 |
| 4B | Split | −59 | −84 |
| 8B | BF16 | −64 | −127 |
| 8B | Uniform | −850 | −171 |
| 8B | Split | −1,019 | −1,270 |

Under strict per-question efficiency checks, all 18 comparison groups preserved numeric accuracy, used one turn per question and had at least one slower live answer. No live answer used more output tokens. This assessment counts the six full groups and their two order subsets separately.

## What changed

We ran both decoders again. In each pair, the model received the same question with two separate copies of the same prefix cache. The normal decoder generated until an end token or the 32-token limit. The live decoder checked the text after every generated token and stopped as soon as the [existing rule](field_stop.py) matched. The rule never reads the expected value. On a miss it leaves normal generation in place.

The response must begin with an optional colon, a space and a bold number with seven digits. Valid comma grouping is allowed. Both closing asterisks must arrive, and we keep any other characters emitted in that token. The code decodes the full generated prefix for every check. This is manageable with the short limit. Longer fields would warrant benchmarking an incremental parser.

**Scoring.** Compare the first number with the target after normalizing comma groups. We also check the complete output token sequence of each normal run against the archive, the live sequence against the predicted prefix and the live sequence against its fresh control. A successful match means the parser found the field. It says nothing about the correctness of the digits. An application that requires explanation or a natural end of generation should not use this shortcut.

**What stayed fixed.** We used the [three fact rotations](MOVE.md#design) of three documents, with three questions per prefix, on both Qwen3-VL Instruct checkpoints. This is one text-only RULER task with nine distinct questions. Each model used 4-bit weights on the same 64 GiB M5 Pro. The cache options were BF16, uniform four-bit keys and a split with four-bit keys in the first 18 layers and three-bit keys in the last 18. Both compressed configurations use two-bit values and TurboQuant seed 0. The decoder is the Atlas loop over MLX-VLM, using greedy selection. These runs test a rule selected after inspecting the earlier responses. They do not test generalization to unseen formats.

## How to read timing

The [timer](../visibility/observe.py) starts before the question forward pass on a prepared cache. It stops when the loop exits. It includes the repeated text checks, synchronized token predictions and any end-token prediction. It excludes model loading, shared prefill, cache conversion and copying, final text decoding, grading and file writes. The evaluator compares the same interval. Timings are in milliseconds in the CSV. Both response columns contain JSON strings to preserve spaces and line breaks. Shared preparation costs are repeated in raw logs and must not be summed over questions.

- `natural_tokens` and `field_tokens` exclude end tokens. A normal answer ending naturally needs one extra model call for the end token. The `_calls` counts include the question call and that final prediction when applicable.
- `saved_ms` is normal minus live, so a positive value indicates time saved. The chart labels the change in the other direction, live minus normal. It uses the median of individual differences. Aggregate times include the occasional very long answer.
- We alternated first decoder by parity of the document index, rotation, question and cache index. Each model and cache has 13 or 14 examples per order. The subsets differ in content. Select **Normal first** and **Stop first** to check the direction of the result in each subset.
- Each pair ran once on a shared machine. The rows reuse the same documents. Results cannot establish a general engine speedup or provide independent latency replicates.

## Engine notes

Only the first row was executed here. The other rows describe source-level integration options. The referenced repositories may differ from installed builds.

| Runtime | Evidence | What to test |
| --- | --- | --- |
| MLX-VLM via Atlas | [Paired loop](measure_depth.py) and [token check](../visibility/observe.py) | The live callback runs before requesting another prediction. Keep a new cache branch for each answer. |
| MLX-LM | [Generation loop](https://github.com/ml-explore/mlx-lm/blob/bd0c171d51c5791b9640688ae23b915cf3fdf4b5/mlx_lm/generate.py#L475-L496) | The loop queues the next step before yielding the current token. Breaking at a streamed field may leave work in flight. Count executed steps independently. |
| Transformers | [Stopping criteria interface](https://github.com/huggingface/transformers/blob/bca8e2bce57fcb10b418a54c37b8585d35449c16/src/transformers/generation/stopping_criteria.py#L48) | A custom criterion could check only generated tokens and track completion separately per batch row. Check that matches cannot start in the prompt. |
| vLLM | [Sampling controls](https://github.com/vllm-project/vllm/blob/deac4a4f50e71fe4e80bd55021f483d49e33aa2a/vllm/sampling_params.py#L388-L402) | Literal stop strings and returned text are separate concerns. Check whether the delimiter is included when comparing output tokens. |
| llama.cpp server | [Completion API](https://github.com/ggml-org/llama.cpp/blob/af9545a50850bd6ccde01ff25f4b419139dacd29/tools/server/README.md#L601) | A stop string of two asterisks could match the opening marker. Use a distinct closing delimiter for a separate experiment and rerun a matched normal control. |

## Reproduce

Use the [pinned input preparation](DEPTH.md#reproduce-and-audit) and the local MLX environment from the earlier run. Set `VL4_DIR` and `VL8_DIR` to the respective checkpoint folders. Choose unused output paths. The CPU audit can verify the committed logs without loading weights by omitting `--runs`.

```bash
prompts=dist/depth-inputs/depth.json
bash checks/reuse/apple.sh --move --paired --key vl4 "$VL4_DIR" "$prompts" dist/vl4-live.jsonl
bash checks/reuse/apple.sh --move --paired --key vl8 "$VL8_DIR" "$prompts" dist/vl8-live.jsonl
python3 checks/reuse/audit_move.py --live --key vl4 "$VL4_DIR" "$prompts" --runs dist/vl4-live.jsonl
python3 checks/reuse/audit_move.py --live --key vl8 "$VL8_DIR" "$prompts" --runs dist/vl8-live.jsonl
python3 scripts/export_seed_pairs.py --live dist/live-pairs
python3 tests/verify.py
```

The exporter uses the committed runs. Its 18 comparisons consist of six full groups and twelve order subsets. Do not add those rows together.
