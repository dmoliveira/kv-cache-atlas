# Layer placement on shared documents

[Explore the 36 layers](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [Results](DEPTH-RESULTS.md) · [Policy definitions](depth.py) · [Every answer](../../docs/data/depth.csv) · [Matched costs](../../docs/data/depth-pairs.csv)

## Question and controls

If half the layers get four-bit keys, does it matter **which half**? Does the best placement on three familiar documents work on another three? We keep every token, hold the sign seed at zero and quantize values to two bits. Only the key schedule changes between compressed policies.

The two text decoders have 36 layers, eight KV heads per layer and 128 dimensions per head. Each compressed key or value stores a 16-bit norm. The mean bytes for one head at one position are `16 × (mean key bits + value bits) + 4`. We also check the runtime’s stored bytes for each layer before taking any answers.

| Schedule | Bytes per head | Share of BF16 | What it checks |
| --- | ---: | ---: | --- |
| BF16 keys and values | 512 | 100% | Full cache with the same 4-bit weights |
| All K2, V2 | 68 | 13.28% | Lower uniform control |
| All K3, V2 | 84 | 16.41% | Same size as the K2/K4 mixtures |
| Half K2, half K4, V2 | 84 | 16.41% | Placement at a mean of three key bits |
| Half K3, half K4, V2 | 92 | 17.97% | Raise the lower precision by one bit |
| All K4, V2 | 100 | 19.53% | Higher uniform control |

A 92-byte layout saves 8% against K4/V2. There is no uniform 3.5-bit setting. For a prefix of `n` positions multiply the per-head figure by `n × 36 × 8`. This describes the cache payload at the branch point. The experiment keeps the BF16 prefill alive to build comparable branches, so the storage fractions cannot predict peak memory or maximum context.

Each budget has six fixed placements for the 18 four-bit layers. Indices start at zero.

| Placement | Four-bit layers |
| --- | --- |
| First half | 0–17 |
| Last half | 18–35 |
| Middle | 9–26 |
| Both ends | 0–8 and 27–35 |
| Even layers | 0, 2, …, 34 |
| Odd layers | 1, 3, …, 35 |

[KVmix](https://arxiv.org/html/2506.08018v3#Sx4.T3) compares gradient-ranked and random placement. [RateQuant](https://arxiv.org/html/2605.06675v2#S4.T1) calibrates per head. [MultiAlloc](https://arxiv.org/html/2610.18642v1#S5.T1) jointly allocates precision and outlier retention. Our test isolates layer location with fixed bands. We did not use these papers’ calibrators or kernels.

## What counts as a new question?

[prepare_depth.py](prepare_depth.py) reads rows 0–5 in index order from the pinned [RULER](https://arxiv.org/abs/2404.06654) `niah_multikey_2` file. The [manifest](../transfer/inputs.json) gives the source, size and digest. [budget.py](budget.py) preserves the original lookup and chooses seven other facts with unique answers. Their target depths by character offset are 15%, 50%, 85%, 6%, 24%, 59% and 94%. Each question starts from its own copy of the shared document. There are 48 distinct query keys and 48 distinct answers.

* **Original** uses documents 0–2 from the [bit allocation study](BUDGET.md). Rank the six schedules separately for each model and budget by numeric hits out of 24. Break ties by fewer total completion tokens, then by the order above.
* **New** uses documents 3–5. Carry the original choice forward without tuning it on these 24 answers. All alternatives are measured for diagnostics. Choosing a different policy after seeing these scores would require another test set.

The primary grade uses the first number and permits valid thousands separators. Strict scoring uses only the first run of digits. Neither checks for later corrections. The additional **Finished** view counts numeric hits only when generation stops before the cap. We added this diagnostic after seeing some 4B responses continue past the correct answer. It checks termination without judging the rest of the text. The visual toggle leaves selection fixed. The 24 questions in a split share three documents. Treat them as correlated observations in one synthetic task. See the [three-seed study](../transfer/SEEDS-RESULTS.md) for another source of variability.

## Runtime and accounting

Run [the measurement script](measure_depth.py) with the pinned 4-bit Qwen3-VL 4B and 8B Instruct checkpoints from the [file manifest](../manifest.json). The Atlas uses text only on Metal, Apple M5 Pro with 64 GiB unified memory, oMLX 0.8.9 Python 3.11, MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1, tokenizers 0.23.3 and NumPy 2.3.5.

Each checkpoint has six excluded two-token warmups on the first document. Prefill in 512-token chunks once per document. Convert its BF16 state one schedule at a time using the MLX-VLM `TurboQuantKVCache`. Each question receives an independent branch. Decode greedily until token 151645 or 151643, or 32 generated tokens. Exclude stop tokens. Rotate the 16 schedules by five positions per document and rotate question order by the document index plus schedule position. No question changes the original cache offsets.

There are 1,536 fresh generations. Of these, 192 repeat earlier controls on the original prompts. The [builder](../../scripts/depth_data.py) checks prompt identities and prefix sizes against those earlier rows and reports exact token agreement. The two [raw files](runs/) contain per-request token IDs, grades, responses, elapsed time, prefix and prompt hashes, codec sign digests and the key width for each layer.

There are 24 matched comparisons per model and split. Twelve compare a uniform control with a mixed layout, six compare opposite placements at equal storage and six raise the lower width from K2 to K3 in the same positions. Prompt digests, model and split must match. The cost per question is `wall_ms + setup_ms / 8`. Count one turn, the shared document as cached input and the suffix as new input. Prefill time and its peak repeat on rows for the same document. Never sum those duplicate fields. Concurrent activity makes the timing columns unsuitable for speed rankings.

## Efficiency audit

We evaluated all 96 exported comparisons with strict per-question checks. None passed every check. There were two distinct cases.

* **48 comparisons lost at least one previously correct answer.** In ten of these, gains elsewhere offset the loss. On the new 8B questions at 84 B, the first-half layout gained seven hits but [missed one that uniform K3/V2 got right](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84&doc=2&asked=4).
* **48 preserved every correct answer.** In each, some cost increased overall or on an individual prompt. The evaluator flagged 36 for higher total token counts and 33 for higher total elapsed time. When the total did not rise for a metric, it also checked individual prompts, flagging 12 comparisons for token increases and 15 for elapsed time. The flags overlap.

All pairs used the same uncached input tokens and one turn per question. Thirty-nine of the 58 candidates with equal or better total accuracy generated more output tokens. Timing varied with background activity, so this audit cannot establish a speed ranking. The [pair table](../../docs/data/depth-pairs.csv) reports the raw totals, gains and losses. The last two columns count prompts where output tokens or elapsed time increased, even when another question offset that cost.

## Target position

[Inspect the last third](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&grade=finished&doc=1&asked=0) · [CSV](../../docs/data/depth.csv) · [Pinned offsets](positions.json)

The same 24 new questions appear in every row. Cells show **correct first numbers / correct numbers with a stop before 32 tokens**. Column headings give the number of questions. The first-half layouts use four-bit keys in layers 0–17. Values use two bits throughout.

| Model | Key bits by half | Bytes | First 9 | Middle 8 | Last 7 |
| --- | --- | ---: | ---: | ---: | ---: |
| 4B | 3 + 3 | 84 | 0 / 0 | 0 / 0 | 0 / 0 |
| 4B | 4 + 2 | 84 | 8 / 7 | 6 / 3 | 6 / 4 |
| 4B | 4 + 4 | 100 | 9 / 7 | 8 / 6 | 7 / 6 |
| 4B | 4 + 3 | 92 | 9 / 8 | 8 / 7 | 7 / 5 |
| 8B | 3 + 3 | 84 | 6 / 1 | 6 / 1 | 5 / 1 |
| 8B | 4 + 2 | 84 | 8 / 5 | 8 / 5 | 7 / 4 |
| 8B | 4 + 4 | 100 | 9 / 7 | 8 / 6 | 7 / 6 |
| 8B | 4 + 3 | 92 | 9 / 4 | 8 / 4 | 7 / 1 |

On 8B, five of the ten fewer finished hits at 92 bytes came from the final third. All five were in documents 4 and 5. Document 6 gave the same outcome on both late questions with either layout. The 4B model lost one late finish while gaining one in each earlier third.

[Liu et al. (6 July 2023)](https://arxiv.org/abs/2307.03172) varied evidence position to investigate retrieval. Here we instead group existing [RULER](https://arxiv.org/abs/2404.06654) lookups by the position of the first digit in the cached document. Each key occurs in one location. Key identity, wording and document content can all affect outcomes. The three documents share a synthetic format. Treat these slices as exploratory. A controlled follow-up would move each same key and value through all thirds while holding prompt length and distractors fixed.

The CSV field `target_token` is zero-based. The site counts from one. The bucket is `floor(3 × target_token / prefix)`. To verify the mapping after preparing the inputs below, run these CPU checks with the pinned tokenizers. Each run checks the prefix digest against every saved row, requires a unique target string and verifies a token boundary at its first character. No model inference is needed.

```bash
python3 checks/reuse/positions.py "$prompts" "$VL4_DIR" vl4 > dist/positions4.json
python3 checks/reuse/positions.py "$prompts" "$VL8_DIR" vl8 > dist/positions8.json
cmp dist/positions4.json dist/positions8.json
cmp dist/positions4.json checks/reuse/positions.json
```

## Reproduce and audit

Use the same verified weights and Python environments as the [earlier experiment](README.md#reproduce). Set `VL4_DIR` and `VL8_DIR` to your two local checkpoints. The input preparation step needs DuckDB 1.4.4. The independent audit needs tokenizers 0.23.3 and CPU only.

```bash
dist/reuse-env/bin/python checks/reuse/prepare_depth.py dist/depth-inputs
prompts=dist/depth-inputs/depth.json
bash checks/reuse/apple.sh --depth vl4 "$VL4_DIR" "$prompts" dist/vl4-depth.jsonl
bash checks/reuse/apple.sh --depth vl8 "$VL8_DIR" "$prompts" dist/vl8-depth.jsonl
python3 checks/reuse/audit_depth.py vl4 "$VL4_DIR" "$prompts" --runs dist/vl4-depth.jsonl
python3 checks/reuse/audit_depth.py vl8 "$VL8_DIR" "$prompts" --runs dist/vl8-depth.jsonl
```

The wrapper uses the local oMLX installation. A standalone environment can run `checks/reuse/measure_depth.py` with the arguments after `--depth`. Omit `--runs` from the audit to check the published logs. The audit verifies tokenizer and input hashes, rebuilds all prompt IDs, decodes every output and compares the codec signs with an independent CPU implementation.

```bash
python3 scripts/build.py --check
python3 scripts/export_seed_pairs.py --depth dist/depth-comparisons
python3 tests/verify.py
```

The exporter requires a fresh output directory. It writes an index and evaluator inputs containing paired question digests, token counts, elapsed seconds, grades and turns. In the observation CSV, responses, token lists and sign hashes are JSON encoded. The prompts, weights and tokenizer files stay outside the distribution.
