# 🧮 Keys, values and positions

[Explore the bit grid](https://dmoliveira.github.io/kv-cache-atlas/#allocation) · [Tables](ALLOCATION.md) · [816 answers](../../docs/data/allocation.csv) · [432 attention checks](../../docs/data/attention.csv) · [72 matched comparisons](../../docs/data/allocation-pairs.csv)

**How should we divide a fixed cache budget?** We ran two experiments. One trades bits on each key for bits on each value. The other keeps BF16 precision and trades individual positions for groups of neighboring positions. All comparisons use the same prompts, model weights, greedy decoding and scoring rules within each checkpoint.

## What ran

- Apple M5 Pro with 64 GiB of unified memory, Metal, 1 January 2027 UTC. The oMLX 0.8.9 Python 3.11 runtime included MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1, tokenizers 0.23.3 and NumPy 2.3.5. We called the Python cache classes directly. A server or GUI may expose fewer options.
- [Qwen3-VL 4B](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) and [8B](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457), text decoder only. The [manifest](../manifest.json) pins the 4-bit model files independently of the KV formats. The harness verifies the inputs before warm-up. Each decoder has 36 layers, 8 KV heads per layer and 128 coordinates per vector.
- The first three `niah_multikey_2` documents in [lighteval’s RULER-8192-Qwen-3 snapshot](https://huggingface.co/datasets/lighteval/RULER-8192-Qwen-3/tree/20332844dad052074010dc43056402f179ee2be2) contain 351 key–number facts apiece. The prefixes contain 7,706, 7,723 and 7,686 tokens. Each answer occupies seven original positions.
- A is the original question. [B, C and D](panels.py) use other facts near 15%, 50% and 85% of the text. [E, F, G and H](budget.py) use previously unchosen facts near 6%, 24%, 59% and 94%. Target depth uses character offsets. Choose the nearest eligible fact with a unique number and replace both key references in the suffix. Selectors can only see A–D. All quantizers and full KV work without any questions in advance.
- The [first run](measure_budget.py) measures 13 policies. A second run on the same inputs fills the other four bit pairs (4/3, 3/4, 3/2, 2/3) and records fixed-input diagnostics. This extension followed inspection of the first 4B results. The grid is exploratory. A failed 8B warm-up in the first session was corrected before writing any answers. The saved 8B run began with a fresh warm-up.
- There are **24 distinct prompts** per checkpoint, each tested under 17 policies. The 816 generations include 120 direct repetitions from the [earlier panel](README.md), leaving 696 new model–policy–prompt combinations. Only the first four questions on full BF16, affine, 4/4 and the two means overlap. All 120 repeats compare output token IDs with those earlier runs. No extra credit comes from rerunning a prompt.

## Cache lifecycle and grading

Prefill a document once per session in BF16, in 512-token chunks. Rotate the order of policies by document and the order of questions by policy. For each policy, build a shared cache after prefill. Fork a clean branch for each question, preserving the original absolute rotary positions. Discard each response branch before the next request. Quantized branches continue to use their codec for the question and answer. The position selectors append new BF16 positions.

Stop on token 151645 or 151643 or after 32 generated tokens. The raw `score` compares the first continuous digit run to the entire target. The derived `numeric_score` also accepts correctly grouped comma separators. Neither rule searches later text for a correction. Reaching the limit and retrieving the right first number can both happen. Inspect the response when a later claim or explanation matters.

## Experiment 1 · Trading key bits for value bits

We used MLX-VLM’s `TurboQuantKVCache` with `key_bits=K`, `value_bits=V`, `bits=(K+V)/2` and seed zero. This implementation uses the MSE codec for both arrays. Each position in one KV head stores 128 key and 128 value coordinates plus two 16-bit norms. The harness checks the observed prefix payload for every cache.

| Key bits ↓ / Value bits → | 2 | 3 | 4 |
| --- | ---: | ---: | ---: |
| 4 | 100 B | 116 B | 132 B |
| 3 | 84 B | 100 B | 116 B |
| 2 | 68 B | 84 B | 100 B |

BF16 uses 512 B per position and head. Affine 4-bit with group size 64 uses 144 B. The 100 B diagonal keeps all positions using 19.53125% of the BF16 prefix bytes. All nine cells use 4-bit model weights. A change in K/V precision leaves the checkpoint unchanged.

**Storage scope.** Multiply by 288 and the actual retained length. The CSV reports prefix bytes before appending each request. A shared prefix counts once per document when summing storage. This excludes model weights, prefill state kept by the harness, temporary workspace, codec tables, allocator overhead, growth and any other copies. Measurements of total process memory would answer a different question.

### What the attention replay isolates

[attention_check.py](attention_check.py) captures the last post-RoPE query of A and E in zero-based layers 0, 11, 23 and 35 on full BF16 trajectories. This happens in a separate session from selection, so E cannot affect rankings. For each codec, append the prefix, the question except its last token, then the final token alone to exercise single-token decode. Every branch reuses the same original keys, values and query for that input. No activations are published.

Use relative L2 error `||test − reference||₂ / ||reference||₂` over the attention output across all 32 query heads before output projection. Compute the norms in float32. Each summary takes the median of three documents × two questions × four layers for one bit pair and model. The CSV stores ratios, so 0.01 is 1%.

| CSV field | Test output | Reference |
| --- | --- | --- |
| `key_only` | Reconstructed keys and original values | Full BF16 |
| `value_only` | Original keys and reconstructed values | Full BF16 |
| `both` | Both reconstructed, then BF16 attention | Full BF16 |
| `decode_vs_full` | Native packed decode | Full BF16 |
| `decode_vs_unpacked` | Native packed decode | Both reconstructed, then BF16 attention |

A small difference in the last row supports agreement on these particular inputs. The test cannot show how errors propagate across layers or time. The key-only and value-only measurements are local interventions. They do not measure end-to-end generations with one tensor held in BF16.

## Experiment 2 · Protecting individual positions or their neighbors

The total budget is the document length divided by 4 or 16, rounded down per layer and KV head. Protect the first four and last 32 positions. Let B be the remaining slots. Observe the final 32 post-RoPE query positions from each of A–D on disposable full-cache branches. The [ranker](../visibility/observe.py) normalizes attention over eligible keys separately for each query, averages over the grouped heads and queries, and applies a width-five mean filter.

| Rule | How the remaining slots are filled |
| --- | --- |
| `pool` | Average the four question windows together, then take the top B positions. Matches the earlier mean selector. |
| `reserve` | Rank positions separately per question. Order by best rank, then sum of all ranks, then document position. This includes the first floor(B/4) positions of every question even when their top lists are disjoint. |
| `tile` | Partition the eligible middle into fixed groups of 16 starting at position four. Rank each group for each question by its best token. Merge the four ordinal group rankings as above, expand groups in order and truncate to B. The final document group may be short. |

Each rule restores chronological order and uses the same ranking for both budgets. There is no extra slot for completing a group at the cutoff. A selector uses neither the target number nor its coordinates. The diagnostic `complete` counts layer–head pairs, out of 288, retaining all seven target positions. A model can use evidence from other positions even if none keeps the whole span.

### Shuffled control

We asked after seeing the counts how much of the span advantage follows from grouping neighbors. The [exact calculation](span_control.py) fills the same budget in uniformly shuffled order, including the identical protected ends. With N eligible positions, a random subset keeps all seven with probability `C(B, 7) / C(N, 7)`. For blocks, average over all possible ranks of the short last block. For each rank, count the ordered placements of the target blocks that fit within the remaining complete blocks and the possibly clipped final group. This accounts for an answer straddling a block boundary.

Multiply each probability by 288 for `shuffle_expected_heads`. Linearity of expectation requires no independence across heads. This is a storage reference only. There was no randomly shuffled generation run. [Tests](test_budget.py) compare the formula to exhaustive permutations on small examples and verify question disjointness, rank ordering, ties, quotas and clipping.

## Reproduce or audit

Prepare `dist/reuse-inputs/prompts.json` as in the [earlier experiment](README.md#reproduce). Set `VL4_DIR` and `VL8_DIR` to the two checkpoint directories. The local runner checks model files and the prompt digest, uses no network and requires unused output names. Keep the original four-question logs in place for checking the reused questions. The second run writes a separate diagnostics file.

~~~bash
prompts=dist/reuse-inputs/prompts.json
bash checks/reuse/apple.sh --budget vl4 "$VL4_DIR" "$prompts" dist/vl4-budget.jsonl
bash checks/reuse/apple.sh --budget vl4 "$VL4_DIR" "$prompts" dist/vl4-cross.jsonl --complete-grid dist/vl4-attention.jsonl
bash checks/reuse/apple.sh --budget vl8 "$VL8_DIR" "$prompts" dist/vl8-budget.jsonl
bash checks/reuse/apple.sh --budget vl8 "$VL8_DIR" "$prompts" dist/vl8-cross.jsonl --complete-grid dist/vl8-attention.jsonl
~~~

With a standalone matching Python environment, invoke `checks/reuse/measure_budget.py` directly with the arguments following `--budget`. Run `python3 checks/reuse/test_budget.py` with NumPy. The CSV and Markdown checks need only Python’s standard library.

| Checkpoint | First session | Extra bit pairs | Attention |
| --- | --- | --- | --- |
| 4B | [312 answers](runs/vl4-budget.jsonl) | [96 answers](runs/vl4-cross.jsonl) | [216 checks](runs/vl4-attention.jsonl) |
| 8B | [312 answers](runs/vl8-budget.jsonl) | [96 answers](runs/vl8-cross.jsonl) | [216 checks](runs/vl8-attention.jsonl) |

~~~bash
python3 scripts/build.py --check
python3 checks/reuse/compare_budget.py checks/reuse/runs/vl4-budget.jsonl tq3 tq42
python3 checks/reuse/compare_budget.py checks/reuse/runs/vl8-budget.jsonl pool-4 tile-4
python3 checks/reuse/compare_budget.py checks/reuse/runs/vl8-budget.jsonl tq34 tq43 \
  --cross checks/reuse/runs/vl8-cross.jsonl
~~~

The [CPU audit](audit_budget.py) requires only the pinned tokenizers package, the original prepared input and each matching `tokenizer.json`. It reconstructs A–H, checks the input digests, decodes the saved token spans back to the target and decodes every generated answer. It reads the public run logs by default. Supply `--runs DIRECTORY` to check new runs with the same filenames.

~~~bash
python3 checks/reuse/audit_budget.py vl4 "$VL4_DIR" "$prompts"
python3 checks/reuse/audit_budget.py vl8 "$VL8_DIR" "$prompts"
~~~

The [paired exporter](compare_budget.py) matches input token digests and targets and writes one record per question per side. Add `--strict` to use the original digit score. Each side gets 24 turns. A selector pays for four extra question probes per document, even if several policies shared the harness work. The common prefix counts as cached input. Charge conversion or selection once per document, distributed across eight answers, plus the measured time from suffix evaluation to stopping. Timings exclude initial prefill, warm-up, file loading and the separate attention checks. The Mac was busy with other jobs and some sessions overlapped. Changes in output length and system load make these times unsuitable for ranking speed.

The pairs CSV includes the change in correct answers by document in display order, then the minimum and maximum change when dropping one document at a time. This checks whether a single document accounts for a difference. Each omission leaves 16 prompts. These ranges are descriptive and carry no confidence level.

These requests share only three documents and come from one question template. Comparisons are paired, correlated and exploratory. The results do not estimate accuracy on the full RULER suite, other languages, visual inputs, larger models or another engine’s implementation.
