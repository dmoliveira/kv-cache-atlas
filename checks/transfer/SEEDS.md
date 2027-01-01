# Does the TurboQuant result depend on the seed?

[Six tasks](https://dmoliveira.github.io/kv-cache-atlas/#seeds) · [24 lookups](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups) · [Tables](SEEDS-RESULTS.md) · [Task responses](../../docs/data/seeds.csv) · [Lookup responses](../../docs/data/seed-lookups.csv) · [142 comparisons](../../docs/data/seed-pairs.csv)

The [bit grid](../reuse/BUDGET.md) gave 4-bit keys and 2-bit values full credit on 24 lookups per model with seed zero. We tested how much that finding depends on the quantizer's random signs, the type of question and the permitted answer length. The same prompt can pass at every seed even when the text varies. We report changes in full credit, partial scores and text separately.

## What changed

The [design](seed_design.py) tests four key/value splits in MLX-VLM's `TurboQuantKVCache`. Each split runs at **0, 17 and 42**. Full BF16 runs once per prompt as a shared control. Greedy decoding, the model files, the input tokens, absolute positions, weight precision, prefill and stopping rules stay fixed within each comparison. The initial MLX seed is 467 throughout.

Here the seed selects sign vectors for the randomized Hadamard transform in the two MSE codecs. Changing it changes the representation of both cached keys and cached values. We use `key_bits=K`, `value_bits=V` and `bits=(K+V)/2`. MLX-VLM 0.8.1 uses `s` for keys and `s+1` for values. For width 128 the independent [CPU check](audit_seeds.py) draws 128 signs from `numpy.random.default_rng(s + 128 * 7919)` for each effective seed. It compares the SHA-256 of little-endian float32 signs to the pair read from the first layer of every new quantized branch. All six vectors are distinct. The same pair is used across bit splits for each seed.

| Keys / values | Bytes per position per KV head | Bytes across all 36 layers and 8 KV heads | Share of BF16 |
| --- | ---: | ---: | ---: |
| BF16 | 512 | 147,456 | 100% |
| 4 / 4 | 132 | 38,016 | 25.78% |
| 4 / 2, 3 / 3 or 2 / 4 | 100 | 28,800 | 19.53% |

Every split keeps every position. A packed head includes two 16-bit norms and 128 coordinates per array. Each runner checks the measured cache size after conversion and before the question. These are active prefix bytes. Peak application memory also includes model weights, temporary arrays, allocator capacity, transform state and the original dense cache.

## Which answers are new?

**804 new generations** include 468 for the six tasks and 336 additional lookups. Each checkpoint has 39 distinct questions across the two views, since question A on each of three documents also appears in the task panel. Do not sum the panels to estimate accuracy or the number of launches.

| View and source | Calculation across both checkpoints | Rows |
| --- | --- | ---: |
| Six tasks, [fresh task runs](runs/) | 2 × 18 prompts × 13 conditions | 468 |
| Lookups, [earlier grid](../reuse/runs/) | 2 × 24 prompts × (BF16 + four splits at seed 0) | 240 |
| Lookups, question A from the fresh task runs | 2 × 3 documents × 4 splits × 2 additional seeds | 48 |
| Lookups, [new questions B–H at seeds 17 and 42](../reuse/measure_seed_lookups.py) | 2 × 3 documents × 7 questions × 4 splits × 2 seeds | 336 |

The lookup CSV therefore contains 624 rows. Its `origin` field distinguishes `allocation`, `tasks` and `lookup`. We added the 24-question comparison after seeing a change on a 4B single-key prompt. This is an exploratory follow-up. The 24 questions are clustered in three documents.

The task CSV checks 72 answers against the [original task run](README.md) at 32 tokens, including 12 also checked against its 128-token retest. A second check compares 30 question A answers with the earlier bit grid. Twelve of those also have a task control, so the union covers 90 repeated conditions. The remaining **714** generations test previously unmeasured combinations. A blank `repeat_32`, `repeat_128` or `repeat_grid` means that the corresponding control does not exist. A false flag means that the saved generated token IDs differ. Archived rows have no sign hashes.

## Inputs, execution and scoring

- **Hardware and software**. Apple M5 Pro with 64 GiB of unified memory, Metal, 1 January 2027 UTC. Python 3.11 from oMLX 0.8.9, MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1, tokenizers 0.23.3 and NumPy 2.3.5. The harness uses the Python classes directly. Server settings can differ.
- **Checkpoints**. [Qwen3-VL 4B Instruct 4-bit](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) and [8B Instruct 4-bit](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457), text decoder only. The [manifest](../manifest.json) pins the model and tokenizer files.
- **Tasks**. The [original sources and preparation](README.md) fix three prompts per task from [RULER](https://arxiv.org/abs/2404.06654) and [LongBench](https://arxiv.org/abs/2308.14508), with 7,503–16,289 prefix tokens. The [runner](measure_seeds.py) excludes a warm-up, prefills each example once in 512-token BF16 chunks, then rotates the 13 conditions by five places per prompt. Each cache branch receives the same question and appends its own continuation. The original digest includes the task pilot's eight reference tokens for compatibility. The seed run never feeds those tokens to the model.
- **Length**. Stop on token 151645 or 151643, or after 32 output tokens. Only the three four-value prompts allow up to 128 tokens. For these we record both the first 32 tokens and the final answer from the same generation. An earlier end token leaves both views identical. Neither count includes the stop token. The 32-token view is a truncation test.
- **Task grade**. The [scorer](protocol.py) measures the fraction of reference strings found as case-insensitive substrings on the four RULER tasks. LongBench uses the fraction of digit runs equal to the reference number, with zero credit for no number. Extra wording can change the score. A score of one earns full credit. These are small samples under a shared prompt format.
- **Lookups**. The [question generator](../reuse/budget.py) selects eight unique numbers per document. For each new seed, the task run provides A, then the [lookup runner](../reuse/measure_seed_lookups.py) forks clean copies of one converted prefix for B–H. It rotates conversion and question order. Each answer has a 32-token limit. The raw lookup JSONL grades the first uninterrupted digit run. The combined CSV keeps this as `strict_score`. Its default `score` accepts correctly grouped thousands commas in the first number. The [two functions](../reuse/panels.py) ignore later corrections. The task and lookup digests use different schemas. The CPU check verifies A against both using the same token IDs.
- **Interpretation**. The chart counts distinct prompts with full credit on all, some or none of the three seeds. A changed score includes partial-credit changes. Gains and losses count transitions across the full-credit threshold. A seed repeats the same inputs. These three draws cannot establish a failure probability or rank all model families, decode settings, long contexts or implementations.

### When the same text gets two scores

On [8B, document 3, question A, 4/2 at seed 0](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multikey_2&index=2), the first number was `8,725,762`. The full response did not contain the contiguous target `8725762`. RULER scores this zero. The [numeric lookup rule](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups&model=vl8&index=2&asked=0) accepts it, while the [strict rule](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups&model=vl8&index=2&asked=0&grade=strict) reads only the initial `8`. The token sequence agrees with the archived run. All three grades describe the same output.

## Cost and matched comparisons

The [CSV generator](../../scripts/seed_data.py) aligns each pair by checkpoint, panel and input digest. Each checkpoint has 29 comparisons per panel. Twelve compare BF16 with each quantized condition, nine compare an alternative split with 4/2 at the same seed and eight compare seed zero with one other seed at fixed precision. Another 13 compare the two limits on the three four-value inputs. This gives 71 pairs per checkpoint. The task comparisons use the longer four-value answers. Lookup comparisons use numeric grading.

Each prompt takes one turn. Count the prefix as cached and the question as new input. `prefill_ms` and `prefill_peak` describe the shared prefill. `first_ms` and `wall_ms` start with the cache ready. The latter includes the first token. The limit comparison uses `short_ms` at token 32, or the full duration on shorter answers. For the paired CSV, elapsed time sums answer time and `setup_ms / setup_uses`. A task conversion serves one question, the original grid conversion serves eight and each new lookup conversion serves seven. The CSV excludes the shared prefill. The sessions had other workloads on the Mac, including overlapping measurement processes. Use the output-token counts for work comparisons. Timing differences cannot establish a speedup.

### Matched cost audit

The independent comparison of 142 exported pairs found **no increase in turns**. In 107 comparisons the candidate equaled or exceeded the baseline's full-credit count. Of those, 77 generated more output tokens and 10 lost at least one previously correct prompt. The [tables](SEEDS-RESULTS.md) separate the two models, the task and lookup panels, and the length checks.

A stricter check flagged 140 of 142 comparisons for at least one lost answer, increase in generated tokens or increase in measured time, including individual prompt regressions. A single slower prompt can trigger this screen. Across all comparisons, 45 lost at least one previously correct answer. These diagnostics describe overlapping comparisons of the same inputs. They cannot estimate a population failure rate. In particular, the six numeric 4/4 → 4/2 lookup comparisons preserved every answer and each generated more tokens.

## Reproduce

Follow [the preparation steps](README.md#reproduce) to build `dist/task-inputs/prompts.json` and set `VL4_DIR` and `VL8_DIR` to the two checkpoint folders. Use fresh output paths. Measurement and audit work offline once the input files are available.

~~~bash
prompts=dist/task-inputs/prompts.json
bash checks/transfer/apple.sh --seeds vl4 "$VL4_DIR" "$prompts" dist/vl4-seeds.jsonl
bash checks/reuse/apple.sh --seeds vl4 "$VL4_DIR" "$prompts" dist/vl4-lookup.jsonl
bash checks/transfer/apple.sh --seeds vl8 "$VL8_DIR" "$prompts" dist/vl8-seeds.jsonl
bash checks/reuse/apple.sh --seeds vl8 "$VL8_DIR" "$prompts" dist/vl8-lookup.jsonl
~~~

With NumPy and tokenizers installed, verify your local results independently. Omit both optional flags to audit the published raw files instead. Repeat for `vl8` and its matching files.

~~~bash
python3 checks/transfer/audit_seeds.py vl4 "$VL4_DIR" "$prompts" \
  --tasks dist/vl4-seeds.jsonl --lookups dist/vl4-lookup.jsonl
python3 scripts/export_seed_pairs.py dist/seed-comparisons
python3 tests/verify.py
~~~

The exporter reads the published data and writes a new folder of JSON files with separate matched baseline and candidate rows. The CSV encodes token arrays, targets, sign digests and response strings as JSON so that whitespace and empty outputs survive export. The [raw task records](runs/) and [raw lookup records](../reuse/runs/) retain original timings and token IDs.
