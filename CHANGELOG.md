# Release notes

## v1.18.0 · 1 January 2027 UTC

### 📏 Output limits on a 64 GiB Mac

[Inspect extra text](https://dmoliveira.github.io/kv-cache-atlas/#extended) · [Download paired CSV](https://dmoliveira.github.io/kv-cache-atlas/data/extended.csv) · [Results and reproduction](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.18.0/checks/reuse/EXTENDED.md)

We reran six LongBench questions on Qwen3-VL 4B and 8B across BF16 and two TurboQuant layouts. All 36 original token prefixes matched. Raising the output limit from 32 to 128 used 72% more generated tokens. Exact matches rose from one to five, all gains on one list question.

- Inspect the added words and compare measured limits with a replay of dataset-specific limits.
- See reconstructed results for all 18 original questions, carrying forward the 12 unaffected questions.
- Reproduce the tokenizer checks and export matched comparisons from the offline ZIP.

The original 8B near tie became a 2.23-point F1 gap in favor of BF16 at 128 tokens. The sample is small and selected for truncation. Word overlap can penalize useful explanations.

## v1.17.0 · 1 January 2027 UTC

### 📖 Document questions on a 64 GiB Mac

[Explore 108 answers](https://dmoliveira.github.io/kv-cache-atlas/#qa) · [Download CSV](https://dmoliveira.github.io/kv-cache-atlas/data/qa.csv) · [Protocol and engine evidence](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.17.0/checks/reuse/QA.md)

The split TurboQuant cache used 18% of BF16 prefix storage. On Qwen3-VL 8B, both layouts rounded to 41.98 mean word F1 despite 11 changed answers. On 4B, split scored 34.84 against 46.23 for BF16.

- Inspect the reference and three responses for every question in a text-only LongBench v1 sample.
- Switch models and see how leaving one question out changes the mean difference.
- Check raw tokens, matched efficiency exports, tokenizer audits and engine compatibility.

The first six examples per dataset and a 32-token answer cap limit generalization. Cache size excludes model weights and temporary allocations. The offline ZIP includes the atlas and measured answers. Download source documents and weights separately.

## v1.16.0 · 1 January 2027 UTC

[🔬 Inspect live stops](https://dmoliveira.github.io/kv-cache-atlas/#live) · [📥 Download 162 pairs](https://dmoliveira.github.io/kv-cache-atlas/data/live.csv) · [Protocol and engine notes](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.16.0/checks/reuse/LIVE.md)

### Did the replay predict live generation?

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

## v1.15.0 · 1 January 2027 UTC

[Compare 4B and 8B](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=tq42&fact=2&model=vl4) · [Protocol and answers](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.15.0/checks/reuse/MOVE.md) · [CSV](https://dmoliveira.github.io/kv-cache-atlas/data/move.csv)

### Does the smaller cache work the same way on both models?

**The 4B model recovered two correct answers with the smaller cache. The 8B model lost six completions.** We ran 81 new generations on Qwen3-VL 4B Instruct and matched them to the previous 81 on 8B. Each cache answered nine questions at three positions. A finished hit requires the right first number and a natural stop before 32 tokens.

| Model | Cache | Correct | Correct and finished | Output tokens | Replayed stop |
| --- | --- | ---: | ---: | ---: | ---: |
| 4B | BF16 · 512 B | 27 | 27 | 297 | 270 |
| 4B | Uniform · 100 B | 25 | 21 | 378 | 264 |
| 4B | Split · 92 B | 27 | 22 | 399 | 265 |
| 8B | BF16 · 512 B | 27 | 27 | 274 | 247 |
| 8B | Uniform · 100 B | 27 | 16 | 512 | 245 |
| 8B | Split · 92 B | 27 | 10 | 644 | 243 |

Both 4B misses involved [the same fact](https://dmoliveira.github.io/kv-cache-atlas/#move?model=vl4&mode=tq42&fact=2). Uniform four-bit keys returned `2488285` at the beginning and middle, then `2485285` at the end. The split layout kept four-bit keys in the first half and three-bit keys in the second. It retrieved `2485285` at every position. Both compressed layouts used two-bit values and TurboQuant seed 0.

### How much output follows the number?

Replaying a stop at the closing bold marker would have reduced the 8B split output from 644 to 243 tokens. This is a simulation on saved tokens. The rule also accepted both wrong 4B answers. Across [16 earlier cache layouts](https://dmoliveira.github.io/kv-cache-atlas/#move?model=vl4&study=tq32), 209 of 1,019 matched fields were wrong.

All 54 repeat controls matched earlier output tokens. The study uses three synthetic documents, one retrieval task and two 4-bit checkpoints on a 64 GiB M5 Pro. The comparison does not establish a speed ranking.

## v1.14.0 · 1 January 2027 UTC

[🔬 Move one fact](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=2) · [📚 Search papers with GitHub links](https://dmoliveira.github.io/kv-cache-atlas/#papers?withCode=1) · [📥 Download the 81 answers](https://dmoliveira.github.io/kv-cache-atlas/data/move.csv)

### Does moving a fact change the answer?

**All 81 responses gave the correct first number.** We asked Qwen3-VL 8B the same nine questions with the evidence near 15%, 50% and 85% of the prefix. These counts show correct answers that stopped before the 32-token limit.

| Cache per KV head and position | First | Middle | Last | Total finished | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| BF16 · 512 B | 9/9 | 9/9 | 9/9 | 27/27 | 274 |
| Uniform four-bit keys · 100 B | 7/9 | 4/9 | 5/9 | 16/27 | 512 |
| Four-bit then three-bit keys · 92 B | 6/9 | 2/9 | 2/9 | 10/27 | 644 |

The split layout saved 8% of the stored cache compared with uniform four-bit keys. It generated 132 more tokens. Four questions finished only when the fact appeared early. [Inspect one response](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=2) to see the model continue explaining after giving the correct number.

Both compressed caches use two-bit values and TurboQuant seed 0. All 27 repeated controls matched. The other 54 trials used 18 edited prompts across three caches. This is a small text-only retrieval experiment on three documents with 4-bit weights on a 64 GiB M5 Pro. [Read the protocol and limitations](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.14.0/checks/reuse/MOVE.md).

### Research index

Search by repository or filter to **231 papers with 444 distinct GitHub links**. Evidence includes code, engineering discussions and documentation. Five added evaluation studies bring the bibliography to 1,192 papers. [Browse the additions in chronological order](https://dmoliveira.github.io/kv-cache-atlas/#papers?selection=Position+study&old=1).

## v1.13.0 · 1 January 2027 UTC

[Explore the 8B answers](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&grade=finished&doc=1&asked=0) · [Download the CSV](https://dmoliveira.github.io/kv-cache-atlas/data/depth.csv)

**Where was the answer in the document?** Pick the first, middle or last third to step through its questions. Compare scores and inspect both responses alongside the target’s token position.

On three held-out documents, Qwen3-VL 8B retrieved all 24 numbers with either 100 or 92 bytes per KV head per position. Among the seven targets in the last third, **six answers finished correctly at 100 bytes and one at 92 bytes**. The shorter cache kept four-bit keys in the first 18 layers and used three bits in the rest. Both settings used two-bit values.

This reanalysis adds verified positions to 1,536 existing responses. Both tokenizers agreed on all 48 locations. The groups contain different keys, so the result cannot establish that position caused the gap. [See the table and reproduce the audit](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.13.0/checks/reuse/DEPTH.md#target-position).

## v1.12.0 · 1 January 2027 UTC

[🔬 Inspect all six layouts](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [🍏 Compare 8B](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8) · [📊 Check numeric hits that also finished](https://dmoliveira.github.io/kv-cache-atlas/#depth?grade=finished)

### Where do four-bit keys help?

**At equal storage, four-bit keys in the first half helped on both models.** At 84 bytes per head and position, the first 18 layers used four-bit keys and the last 18 used two-bit keys. On the 24 new lookups, accuracy rose from 0 to 20 correct on 4B and from 17 to 23 on 8B compared with uniform three-bit keys. The 8B layout [gained seven answers and lost one](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84&doc=2&asked=4).

**Saving 8% had a cost on 8B.** At 92 bytes, keeping three-bit keys in the second half matched uniform four-bit keys at 100 bytes on both models, with 24/24 correct first numbers. On 8B, [correct answers that also finished](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&grade=finished) fell from 19 to 9 and output tokens rose from 350 to 570. On 4B, finished hits rose from 19 to 20 and output tokens fell from 368 to 343.

### How to read this run

- We chose a placement for each model and budget on 24 original questions. The first half of the model won all four selections. On 8B, output-token counts broke two accuracy ties.
- We tested those choices on 24 questions from three new documents, with two-bit values and TurboQuant seed 0. **Finished** is a post hoc score for numeric hits that stopped before the 32-token cap.
- Independent CPU checks verified every decoded answer and input digest. All 192 repeated controls matched earlier token sequences.
- All 96 matched comparisons used one turn per prompt. Of 58 pairings with equal or better accuracy, 39 required more output tokens. Every comparison lost a previously correct answer or increased a measured cost overall or on a single prompt. [Read the strict audit](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.12.0/checks/reuse/DEPTH.md#efficiency-audit). Concurrent work precludes speed rankings.

The measurements cover the text decoders of Qwen3-VL 4B and 8B Instruct with 4-bit weights on a 64 GiB M5 Pro. They describe one synthetic retrieval task. Fixed schedules test the effect of placement separately from published calibration methods.

[Protocol](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.12.0/checks/reuse/DEPTH.md) · [All scores](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.12.0/checks/reuse/DEPTH-RESULTS.md) · [1,536 answers](https://dmoliveira.github.io/kv-cache-atlas/data/depth.csv) · [96 comparisons](https://dmoliveira.github.io/kv-cache-atlas/data/depth-pairs.csv)

The ZIP includes the offline site, logs, scripts and reports. Verify the SHA-256 checksum before opening `docs/index.html`.

## v1.11.0 · 1 January 2027 UTC

[📊 Choose a baseline](https://dmoliveira.github.io/kv-cache-atlas/#results?study=multialloc&base=2) · [🧩 Check engine evidence](https://dmoliveira.github.io/kv-cache-atlas/#test/ratequant?engine=VeloxQuant-MLX) · [📚 Compare the AsymKV papers](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=asymbits&b=asymmerge&c=none)

### Which method makes better use of the same space?

Select any baseline in a published test, pick another row and use **Swap** to reverse the comparison. A shared link keeps the study, model and pair. The chart below the table compares settings that contain both methods.

- **KVmix** scores 13.25% on GSM8K versus 11.97% for random placement at the same mean widths. WikiText-2 perplexity differs by just 0.02. [Change the baseline](https://dmoliveira.github.io/kv-cache-atlas/#results?study=kvmix&base=2) · [Table 3](https://arxiv.org/html/2506.08018v3#Sx4.T3)
- **MultiAlloc** scores 46.35% versus PM-KVQ’s 44.95% on Llama 3 8B Instruct at a reported 423 MB. Compare all five models under each model’s budget. [Explore](https://dmoliveira.github.io/kv-cache-atlas/#results?study=multialloc&base=2) · [Table 1](https://arxiv.org/html/2610.18642v1#S5.T1)
- **RateQuant** allocates by head in the [paper](https://arxiv.org/abs/2605.06675). The [VeloxQuant-MLX adaptation](https://github.com/rajveer43/VeloxQuant-MLX/blob/a4a1386f486b33d9aca3081bec89d59bab22042a/veloxquant_mlx/allocators/ratequant.py) uses layer-level activation norms. **Allotrope** has [reported experiments](https://dmoliveira.github.io/kv-cache-atlas/#test/allotrope?engine=vLLM) on vLLM and SGLang. Public adapters remain unverified.

### Coverage

Seven detailed entries, nine new comparisons, 18 settings and 66 configuration rows. The atlas now covers 235 techniques, 73 milestones, 429 technique–project assessments, 768 GitHub links and 449 model references. The 67 published comparisons contain 714 rows across 163 settings.

These measurements come from the linked papers. The Apple Silicon experiments have their own results and raw observations.

The attached ZIP includes the offline site, tables, test code and reports. Verify the archive with the attached SHA-256 file and open `docs/index.html`.

## v1.10.0 · 1 January 2027 UTC

[🎲 Compare three seeds](https://dmoliveira.github.io/kv-cache-atlas/#seeds) · [🔎 Inspect 24 lookups](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups) · [📊 All tables](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.10.0/checks/transfer/SEEDS-RESULTS.md) · [🧪 Protocol](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.10.0/checks/transfer/SEEDS.md)

### Does the answer survive a change of seed?

With fixed 4-bit Qwen3-VL weights and greedy decoding, we changed the sign vectors that MLX-VLM uses to quantize the KV cache. Both checkpoints ran on a 64 GiB Apple M5 Pro. We tested 4/4, 4/2, 3/3 and 2/4 key/value bits at seeds 0, 17 and 42 with a shared BF16 control.

### What did 100 bytes buy?

Both 4/4 and 4/2 retrieved the correct first number on 24/24 prompts at every seed on both models. Numeric scoring accepts correctly grouped commas. With strict scoring, 4/2 on 8B earned 22, 23 and 23 out of 24.

| Key / value bits | Bytes per position per KV head | 4B correct at seeds 0, 17, 42 | 8B correct at seeds 0, 17, 42 |
| --- | ---: | ---: | ---: |
| 4 / 4 | 132 | 24, 24, 24 | 24, 24, 24 |
| 4 / 2 | 100 | 24, 24, 24 | 24, 24, 24 |
| 3 / 3 | 100 | 0, 2, 4 | 18, 19, 23 |
| 2 / 4 | 100 | 0, 0, 0 | 0, 0, 0 |

Switching from 4/4 to 4/2 saved 24.24% of the prefix bytes. It also generated 62–197 more tokens per 24-question set. Across the 142 paired comparisons, the candidate earned the same or more full-credit answers in 107. Of those, 77 used more output tokens and 10 lost at least one previously correct prompt. No comparison added a turn.

### What the totals hide

- **4B** scored 12/18 at every seed with either 4/4 or 4/2 at a 32-token cap. Giving three four-value prompts up to 128 tokens put 4/4 ahead by one at seed 0 and 4/2 ahead by two at seed 17. [See which number went missing](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=niah_multivalue&index=0).
- **8B** scored 15/18 with both splits at seed 17. The 4/2 cache gained [one paragraph count](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=passage_count&index=0&seed=17) and lost full credit for [one four-value answer](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multivalue&index=1&seed=17). Across all three seeds, 14 prompts always passed with 4/4 and 12 with 4/2.
- **Scoring** changed the verdict on an [identical 8B response](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multikey_2&index=2). The numeric lookup rule accepted `8,725,762`. Neither the RULER substring check nor the strict first-number rule matched `8725762`.

### Explore and reproduce

- Choose a model, seed and baseline. Compare answers side by side, check matched target strings and step through each gain or loss. Switch the four-value limit or the first-number scoring rule.
- Audit [468 task answers](https://dmoliveira.github.io/kv-cache-atlas/data/seeds.csv), [624 lookup rows](https://dmoliveira.github.io/kv-cache-atlas/data/seed-lookups.csv) and [142 matched comparisons](https://dmoliveira.github.io/kv-cache-atlas/data/seed-pairs.csv). The 804 measured generations include 90 repeated conditions. All 90 reproduced the saved token IDs. The lookup table reuses 240 archived controls and 48 task rows alongside 336 additional generations.
- The prompts come from six small task samples and three synthetic documents. Each seed repeats the same inputs. Shared system load limits timing comparisons. Cache sizes describe the stored prefix before the question.

For offline use, verify the attached ZIP with its SHA-256 file, extract it and open `docs/index.html`. The archive includes the runners, raw responses, CSVs and website. Model weights and source documents stay outside the release.

## v1.9.0 · 1 January 2027 UTC

[🧮 Explore the bit grid](https://dmoliveira.github.io/kv-cache-atlas/#allocation) · [🔬 Read the protocol](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.9.0/checks/reuse/BUDGET.md) · [📋 Review every comparison](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.9.0/checks/reuse/ALLOCATION.md)

### How should we divide 100 bytes?

We tested all nine combinations of 2, 3 and 4 bits for TurboQuant keys and values. The 4-bit Qwen3-VL checkpoints answered the same 24 text lookups from three synthetic documents on a 64 GiB Apple M5 Pro. These three settings each used 100 bytes per position in one KV head, or 19.53% of the BF16 prefix.

| Key bits | Value bits | Qwen3-VL 4B | Qwen3-VL 8B |
| ---: | ---: | ---: | ---: |
| 4 | 2 | 24/24 | 24/24 |
| 3 | 3 | 0/24 | 18/24 |
| 2 | 4 | 0/24 | 0/24 |

- **Output length mattered.** Compared with 4/4, the 4/2 setting saved 24.24% of prefix storage. It added 101 output tokens on 4B and 150 on 8B over 24 prompts. Eight responses on each model reached the 32-token cap. Numeric scoring accepts comma separators. The 8B score for 4/2 falls to 22/24 with [strict digits](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq42&base=full&index=2&asked=0&grade=strict).
- **Selecting neighbors helped known questions.** At 6.25% retention, switching from mean scores to 16-token blocks improved known answers from 1 to 12 of 12 on 4B and 4 to 10 of 12 on 8B. Both selectors missed all held-out questions at that budget. The 8B gain included [one lost answer](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tile-16&base=pool-16&index=2&asked=1). At 25%, the blocks also retrieved 3/12 held-out answers on 4B and 1/12 on 8B.
- **All 120 repeat controls matched the prior token IDs.** The new inspector compares any two policies on one prompt. It shows first numbers, complete outputs, stored bytes, gains and losses. A shuffled control estimates how often the seven digits stay together by chance.
- **Attention checks isolate a single step.** We held real model inputs fixed and compared key-only reconstruction, value-only reconstruction, both arrays unpacked, and native packed decode. Median relative L2 error for native decode versus unpacked attention was 0.64% on 4B and 0.56% on 8B before projection.

This release covers a small matched panel, one quantizer seed and the MLX-VLM Python implementation. Other workloads ran on the same Mac. Use the timings for audit only. All 72 comparisons use 24 turns per side.

[816 answers](https://dmoliveira.github.io/kv-cache-atlas/data/allocation.csv) · [432 attention checks](https://dmoliveira.github.io/kv-cache-atlas/data/attention.csv) · [72 paired comparisons](https://dmoliveira.github.io/kv-cache-atlas/data/allocation-pairs.csv)

The release ZIP includes the offline site, raw observations and reproducibility scripts. Verify the SHA-256 checksum before unpacking, then open `docs/index.html`.

## v1.8.0 · 1 January 2027 UTC

[🎯 Explore all 16 question sets](https://dmoliveira.github.io/kv-cache-atlas/#guides) · [📊 Published comparisons](https://dmoliveira.github.io/kv-cache-atlas/#results) · [🧩 Inference matrix](https://dmoliveira.github.io/kv-cache-atlas/#engines)

### How much does the selector need to know?

We added 480 generations on a 64 GiB Apple M5 Pro. Each text decoder saw the same three documents and four independent questions per document. The new pairs and triples complete the set of every possible combination, including the original tail and all-four controls.

| Question-guided selection at 25% retention | Qwen3-VL 4B | Qwen3-VL 8B |
| --- | ---: | ---: |
| Known questions across all pairs | 33/36 | 30/36 |
| Known questions across all triples | 27/36 | 27/36 |
| Held out across all singletons, pairs and triples | 0/84 | 0/84 |

Adding a third question recovered 27 of 36 new requests per model. It also displaced 12 of 72 earlier answers on 4B and six on 8B. The same twelve prompts occur repeatedly. These counts describe one custom selector on a small synthetic workload.

### A different way to spend a quarter of the cache

Four question-specific caches occupied 24.971% of the original prefix in total. They answered 10/12 on 4B and 9/12 on 8B. A shared quarter-cache achieved 7/12 and 8/12. The 8B comparison gained two answers and lost one. Both layouts need the questions ahead of time. TurboQuant 4-bit stored 25.781% and answered 12/12 on both models without those questions.

Each comparison used one generation turn per answer. Both 8B routing layouts hit the output cap on every request. The experiment measures stored prefix bytes and first-number retrieval. Timing under shared machine load does not establish a speedup.

### Research and reproducibility

- Ten new technique profiles cover KV Policy, counter-causal surprise, NOVA-KV, KV², LORE-KV, QueEn, FAS-KV, QUILL, DEFECT and SpillKV.
- Explore 155 new rows from 11 source tables, including [DEFECT and TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#results?study=defect), [known versus recoverable evidence](https://dmoliveira.github.io/kv-cache-atlas/#results?study=spill) and [retrieval over longer contexts](https://dmoliveira.github.io/kv-cache-atlas/#results?study=nova).
- The atlas now covers 228 techniques, 419 technique and project pairings, 750 GitHub references and 424 model links. All ten new methods have research code or an external integration. Their Mac test suggestions are prospective.
- Download [840 answers](https://dmoliveira.github.io/kv-cache-atlas/data/guides.csv), inspect [the paired changes](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.8.0/checks/reuse/GUIDES.md) or [reproduce the experiment](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.8.0/checks/reuse). The combined CSV includes the original 360 responses.

The attached ZIP includes the offline site, raw observations, scripts and research chapters. Verify the SHA-256 file and open `docs/index.html` in the extracted folder. Model weights are distributed separately.

## v1.7.0 · 1 January 2027 UTC

[🔁 Try the four-question grid](https://dmoliveira.github.io/kv-cache-atlas/#reuse) · [📋 Inspect the protocol and raw outputs](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.7.0/checks/reuse) · [📊 Compare published results](https://dmoliveira.github.io/kv-cache-atlas/#results?study=contrast)

### Can a cache selected for one question answer another?

We ran 360 greedy text generations on a 64 GiB Apple M5 Pro. Qwen3-VL 4B and 8B each saw three documents, with four independent questions per document. Each row in the grid reuses a cache across questions. Select any cell to inspect the target, model output, memory, timing and positions retained.

| Prefix cache | 4B | 8B |
| --- | ---: | ---: |
| Full BF16 | 12/12 | 12/12 |
| TurboQuant 4-bit | 12/12 | 12/12 |
| Affine 4-bit | 12/12 | 12/12 |
| Document tail, 25% | 3/12 | 1/12 |
| Four known questions pooled, 25% | 7/12 | 8/12 |
| Guided by the requested question, 25% | 11/12 | 11/12 |
| Guided by a different question, 25% | 0/36 | 0/36 |

The 36 outcomes reuse the same 12 questions under three other selections. The selector is a custom post-prefill experiment. The two 4-bit caches kept every position at roughly 26% and 28% of full prefix bytes. Both generated more tokens and took longer in these traces. The machine was under variable load.

The original scoring rule took the first uninterrupted run of digits. On inspection, two 8B affine answers contained correctly grouped commas. Switch between [the original 10/12](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&index=2&source=a4&asked=2&grade=strict) and the comma-aware 12/12 above. The original logs are unchanged. [Tighter 6.25% results](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&budget=16) and [both grades in CSV](https://dmoliveira.github.io/kv-cache-atlas/data/reuse.csv) are included.

### Published research and engine evidence

- Nine dated entries cover KVBoost, RedKnot, Tangram, ContrastKV, ReCache, Request Order Matters, KV-Repurpose, DARIC and BatonKV. Each includes the measured claim, limitations, model choices, related work and source links.
- Eight new comparisons add 15 settings and 68 measurements. Inspect [multi-hop QA](https://dmoliveira.github.io/kv-cache-atlas/#results?study=repurpose), [agentic coding](https://dmoliveira.github.io/kv-cache-atlas/#results?study=daric) and [visual follow-ups](https://dmoliveira.github.io/kv-cache-atlas/#results?study=baton).
- The [Tangram fork](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=Tangram+%28vLLM+fork%29) has its own column for six selectors and the allocator. [RedKnot](https://dmoliveira.github.io/kv-cache-atlas/#test/redknot) separates its SGLang implementation from the vLLM plugin.
- The atlas now covers 218 techniques, 73 other entries, 1,187 indexed papers, 710 GitHub links, 406 technique and project assessments, and 109 pinned reference revisions.

### Offline edition

Extract `kv-cache-atlas-v1.7.0.zip` and open `docs/index.html`. The archive includes the site, 18 CSV files, answer logs, reproduction scripts and research chapters. Model weights and complete evaluation documents are fetched separately. A SHA-256 file accompanies the download.

## v1.6.0 · 1 January 2027 UTC

[🗺️ Inspect the retained tokens](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&ref=other) · [🧪 Compare with TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=4&ref=tq4&task=niah_multivalue&index=1) · [📚 Research timeline](https://dmoliveira.github.io/kv-cache-atlas/#timeline)

### Does the cache selector need the question?

On a 64 GiB M5 Pro, two Qwen3-VL text decoders answered 15 prompts with full KV and six smaller caches. The selector ranked the same document using the document alone, another question from the same task or the actual question. Every branch answered the actual question.

| Model | Retained | Document only | Other question | Actual question | Full KV |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4B | 25% | 5/15 | 11/15 | 14/15 | 13/15 |
| 4B | 6.25% | 1/15 | 9/15 | 13/15 | 13/15 |
| 8B | 25% | 5/15 | 10/15 | 13/15 | 15/15 |
| 8B | 6.25% | 1/15 | 10/15 | 10/15 | 15/15 |

- **A tie hid six changed answers.** At 6.25% on 8B, switching from another question to the actual question gained three full-credit answers and lost three others. Click a plus or minus to inspect the answers and retained positions.
- **At similar storage on 4B**, TurboQuant and actual-question selection both reached 14/15. They missed different prompts. TurboQuant used 25.8% of full KV bytes. The selector used about 25% and needed an extra pass over the question with the full document available.
- **Scope.** Each task has three examples. The four-value task allows 128 output tokens, the rest allow 32. The SnapKV-inspired experiment measures active prefix bytes after full prefill. It does not establish a lower memory peak or a serving speedup.

[Download 210 observations](https://dmoliveira.github.io/kv-cache-atlas/data/visibility.csv) · [Read the protocol](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.6.0/checks/visibility) · [Inspect the matched comparisons](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.6.0/checks/visibility/RESULTS.md)

### New research and reproduction links

- **210 techniques and 72 related entries.** Added A²ATS, SparK, MixKVQ, C²KV, ResKV, TaskPress, GateSight, MEMENTO, ProofKV, TailKeep and a [matched-budget evaluation](https://dmoliveira.github.io/kv-cache-atlas/#results?study=visibility).
- **39 published comparisons across 97 settings.** New views include [TurboQuant retrieval through 256K](https://dmoliveira.github.io/kv-cache-atlas/#results?study=tqmrcr), [LastKV batch size and throughput through 1M](https://dmoliveira.github.io/kv-cache-atlas/#results?study=lastscale&set=3) and [KVBits task scores](https://dmoliveira.github.io/kv-cache-atlas/#results?study=bitsdetail&set=1) with links to all 12 result files.
- **391 reviewed technique and project pairs.** The [matrix](https://dmoliveira.github.io/kv-cache-atlas/#engines) distinguishes external plugins, research code and paper-reported engine experiments. The [checkpoint browser](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints) now separates 101 revisions from 99 repositories.
- **86 model records.** The [TailKeep test plan](https://dmoliveira.github.io/kv-cache-atlas/#test/tailkeep?engine=Metal) links the Apple silicon code and Qwen2.5-VL weights. Its authors used FP32 on a 128 GB M1 Ultra. The 64 GB fit remains untested.

The ZIP contains the offline site, research chapters, input manifests, raw Mac observations and checks. Compare its SHA-256 with the attached checksum, extract it and open `docs/index.html`.

## v1.5.0 · 1 January 2027 UTC

[🔎 Compare the Mac answers](https://dmoliveira.github.io/kv-cache-atlas/#tasks) · [📊 Search published results](https://dmoliveira.github.io/kv-cache-atlas/#results) · [🧩 Check engine support](https://dmoliveira.github.io/kv-cache-atlas/#engines)

### What fits in a quarter of the KV cache?

We compared six cache policies on Qwen3-VL 4B and 8B text decoders on an M5 Pro with 64 GiB of unified memory. Each model saw the same 18 prompts from four RULER tasks and two LongBench tasks. Select a cell to read the reference answers, generated text, stop reasons, cache bytes and timing.

- **Full KV, affine 4-bit and TurboQuant 4-bit** earned full credit on the same 12 of 18 prompts on each model. The quantizers used 28.1% and 25.8% of the BF16 prefix cache respectively. Three one-time eviction rules kept a quarter of the positions and earned full credit on at most one prompt per model.
- **A longer answer changed the score.** With a 32-token limit, 8B TurboQuant returned 4 of 12 requested values. [Allowing 128 tokens](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=tq4&task=niah_multivalue&cap=128) raised that to 11. Full KV and affine 4-bit each returned 12. All 36 follow-ups began with the original generated tokens. Twenty-nine still reached the longer limit.
- **The pilot has three examples per task.** Even full KV missed every paragraph count. The cache sizes describe active storage after dense prefill. TurboQuant took more total answer time on both models under varying load. These samples cannot establish a general quality or speed ranking.

[Download 216 original and 36 follow-up answers](https://dmoliveira.github.io/kv-cache-atlas/data/task-runs.csv) · [Read the protocol](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.5.0/checks/transfer) · [See scores and costs](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.5.0/checks/transfer/RESULTS.md)

### Research and implementation evidence

- The [timeline](https://dmoliveira.github.io/kv-cache-atlas/#timeline) now covers **200 techniques and 71 other entries**. Additions include SirLLM, Finch, MatryoshkaKV, Lexico, FastKV, Lookahead Q-Cache, ReCalKV, CompressKV, ForesightKV, LookaheadKV, GRKV and DropKV. New evaluation entries explain LongBench, RULER and the relationship between final answers and evidence.
- Search **25 studies, 66 settings and 284 published rows** by method, model or task. Every new technique has a source-linked comparison, including [DropKV across three models](https://dmoliveira.github.io/kv-cache-atlas/#results?study=dropkv) and [FastKV across five lengths](https://dmoliveira.github.io/kv-cache-atlas/#results?study=fastkv).
- The matrix covers **378 reviewed pairings across 48 projects**. Seven new [MLX-LM port candidates](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=MLX-LM&evidence=Port+candidate) describe missing implementation steps. The [reference browser](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints) links 331 model and codec references to 88 pinned repositories.

### Offline edition

Download `kv-cache-atlas-v1.5.0.zip` and its SHA-256 file. Extract the archive and open `docs/index.html`. The site includes its data, visualizations and fonts. The archive includes the benchmark code and observations. Model weights and source datasets stay with their publishers.

## v1.4.0 · 1 January 2027 UTC

[🧭 Explore 8K–64K](https://dmoliveira.github.io/kv-cache-atlas/#long) · [📊 Download results](https://dmoliveira.github.io/kv-cache-atlas/data/long-summary.csv) · [🔎 Inspect 252 answer pairs](https://dmoliveira.github.io/kv-cache-atlas/data/long-cases.csv) · [🧪 Reproduce the run](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.4.0/checks/long)

### One GGUF, two runtimes, seven KV settings

- Compare llama.cpp F16, Q8_0 and Q4_0 with MLX FP16, affine 8-bit, affine 4-bit and a TurboQuant adapter. The test used one Llama 3.2 1B Instruct GGUF on a 64 GiB M5 Pro.
- Choose 8K, 16K, 32K or 64K. Inspect the prefix payload, prefill time, conversion cost, fixed-token decode rate and warm latency. The chart keeps the full-cache reference in the same runtime.
- Open each lookup, arithmetic question, Python expression or conversation to see the 1K control and long answer together. The log preserves generated tokens, strict scores, formatting errors and stop reasons. Links retain the selected task, cache, length, chart metric and outcome filter.

### Findings at 65,536 tokens

- Both 16-bit caches used 2,048 MiB of active KV. Both passed all three lookups and both conversations. Neither passed the arithmetic or Python tasks under the requested formats, including on the short controls.
- llama.cpp Q8_0 and Q4_0 scored 4/9 at 1,088 and 576 MiB. Q8_0 missed [the middle record](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp8&case=middle). Q4_0 missed [the late record](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp4&case=late).
- [MLX with TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=tq4&metric=kv) used 544 MiB and passed one of three lookups. MLX FP16 passed all three. Median fixed-token decode rate fell from 25.64 to 4.37 steps/s. The three trial times are available for each row.
- This single sweep uses a small diagnostic workload on a working Mac. Timings vary. MLX compresses a shared FP16 prefix, while llama.cpp uses its selected format during prefill. Active KV omits reserved space, working buffers and weights.

### Across all four lengths

All 84 short lookups passed. Of 84 long lookups, 72 passed. The [same middle record at 16K](https://dmoliveira.github.io/kv-cache-atlas/#long?size=16384&mode=mlx16&case=middle) accounts for seven of the 12 misses. Each policy used 44 turns across 36 long tasks. MLX affine 8-bit matched its FP16 score but took longer. The other compressed settings each lost one or two tasks against their runtime’s 16-bit reference.

### Offline edition

Extract `kv-cache-atlas-v1.4.0.zip` and open `docs/index.html`. The archive includes all charts, tables, prompts, results, source code and verification scripts. Model weights and compiled libraries are excluded. The accompanying SHA-256 file verifies the download.

## v1.3.0 · 1 January 2027 UTC

[🍎 M5 Pro results](https://dmoliveira.github.io/kv-cache-atlas/#mac) · [🧩 Inference matrix](https://dmoliveira.github.io/kv-cache-atlas/#engines) · [🔗 Reference checkpoints](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints) · [📊 Published results](https://dmoliveira.github.io/kv-cache-atlas/#results)

### Measurements on Apple Silicon

- Compare full, affine 8-bit, affine 4-bit, TurboQuant 4-bit and 512-slot rotating caches on a 64 GiB M5 Pro. View the stored bytes, setup cost, decode rate, timing percentiles and answers at three positions.
- The [360 observations](https://dmoliveira.github.io/kv-cache-atlas/data/mac.csv) cover 72 matched cases at 1,024 and 4,096 tokens across Qwen3-VL 4B, Qwen3-VL 8B and Phi-4 Reasoning. Full KV and TurboQuant each scored 70/72. Affine 4-bit scored 72/72. Rotating KV retained all 24 late answers but only seven early ones.
- On Qwen3-VL 4B at 4,096 tokens, TurboQuant reduced stored KV by 74.2% while median decode rate fell by 42.0%. All three quantized settings took longer than full KV in aggregate. Each run used 4-bit model weights.
- Inspect the [protocol, raw logs, model revisions and replay script](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.3.0/checks). Scores come from four-choice text retrieval with a shared prefill and fixed question tokens. The Phi experiment uses a local adapter for TurboQuant. Performance on open-ended generation remains unmeasured.

### Research and implementation evidence

- The [matrix](https://dmoliveira.github.io/kv-cache-atlas/#engines) now covers 356 reviewed pairs across 48 projects. Of 188 techniques, 163 have at least one named implementation including research code. The [remaining 25](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=project) need implementation evidence.
- Added 104 GitHub references, a research preset and a separate label for 11 reported experiments with unverified code. Linked HAPC’s probe sets and KVpress extension. Flagged the reviewed KV-Direct and KV-Distill repositories as awaiting code.
- Added [NVFP4 MLA results](https://dmoliveira.github.io/kv-cache-atlas/#results?study=nvfp4mla) for DeepSeek-R1 and Kimi-K3, bringing the published comparisons to 109 rows in 31 settings.
- Every technique now includes two proposed models or controls. Browse 300 reference links to 84 repositories across 187 techniques. [Family-only references](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=familyonly) still need exact revision checks. [DepthWeave-KV](https://dmoliveira.github.io/kv-cache-atlas/#test/depthweave) has no verified reference files.

### Offline edition

Extract `kv-cache-atlas-v1.3.0.zip` and open `docs/index.html`. Charts, filters, the chronological archive and the data work offline. Model weights are excluded. A SHA-256 checksum accompanies the archive.

## v1.2.0 · 1 January 2027 UTC

[🧩 Inference matrix](https://dmoliveira.github.io/kv-cache-atlas/#engines) · [⚖️ Compare techniques](https://dmoliveira.github.io/kv-cache-atlas/#compare) · [🍎 Mac options](https://dmoliveira.github.io/kv-cache-atlas/#engines?view=Mac&mac=1) · [🔎 Missing references](https://dmoliveira.github.io/kv-cache-atlas/#gaps)

### 🧩 Find an implementation

- Explore **188 techniques across 42 projects**. Select a cell for the code or documentation, the reviewed date and any limitations. Filter by project, evidence, family or Mac feasibility.
- Inspect **287 reviewed pairings**. Labels distinguish built-in features, architecture support, libraries, external integrations, adaptations and research code. The matrix also marks 14 port ideas, nine related features and two unmerged proposals. A dash means the pairing is unverified.
- See which [75 techniques lack a mapped implementation](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=project) and which [23 have paper-only evidence](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=paper). The [reference index](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.2.0/docs/data/github.csv) now contains 465 GitHub links. The [full directory](https://dmoliveira.github.io/kv-cache-atlas/#directory) includes 52 projects with milestones.

### ⚖️ Plan a comparison

- Compare any two or three techniques. Change context and budget to recalculate estimated memory. [Try TurboQuant, KIVI and KVQuant](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=tq&b=kivi&c=kvquant).
- Follow pinned checkpoint links for all 188 techniques, with second options for 176. Inspect 39 additional links between techniques and reference models, codecs or trained weights, including [three KVBits model and codec pairs](https://dmoliveira.github.io/kv-cache-atlas/#test/bits?engine=Transformers).
- Review [external MLX-LM integrations](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=MLX-LM&evidence=External+integration) separately from [potential ports](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=MLX-LM&evidence=Port+candidate). The standalone CommVQ quantizer still needs cache integration.

### 🧪 Scope and verification

The timeline ends on 31 December 2026 UTC. The project review was completed on 1 January 2027 UTC. Checkpoints include controls and adaptation candidates. The default 40 GiB budget on a 64 GiB Mac covers weights and one 16-bit cache. Runtime allocations and prefill can raise peak memory. This update adds no new pretrained-model benchmarks.

Tests cover the data joins, matrix export, all 188 plans, evidence links, comparison controls, 29 benchmark settings and layouts at 320, 390, 900 and 1,350 pixels.

### 📥 Offline edition

Extract the ZIP and open **docs/index.html**. It includes all 12 CSV files, diagrams, research chapters and reproduction scripts. The SHA-256 file verifies the download. [Download just the matrix](https://raw.githubusercontent.com/dmoliveira/kv-cache-atlas/v1.2.0/docs/data/matrix.csv) to work in a spreadsheet.

## v1.1.0 · 1 January 2027 UTC

[📊 Explore benchmark results](https://dmoliveira.github.io/kv-cache-atlas/#results) · [🍎 Inspect the Mac checks](https://dmoliveira.github.io/kv-cache-atlas/#measurements) · [📖 Search all findings](https://dmoliveira.github.io/kv-cache-atlas/#findings)

### 📊 Follow a result back to its source

- Explore **103 rows across 29 settings** in 11 comparisons. Each chart pairs two measures, reports changes against a named baseline and links to the original table or project report.
- Select a model, context length, hardware configuration or workload where available. Copy a link to the selected comparison.
- Compare [TurboQuant slot size and accuracy](https://dmoliveira.github.io/kv-cache-atlas/#results), [LastKV concurrency and throughput](https://dmoliveira.github.io/kv-cache-atlas/#results?study=agents), [KVBits across models](https://dmoliveira.github.io/kv-cache-atlas/#results?study=kvbits) and [stored versus peak memory on an M1 Max](https://dmoliveira.github.io/kv-cache-atlas/#results?study=peak).
- Search outcomes, study models and limitations across 256 timeline records. Filter to entries with charts.
- Inspect 15 synthetic cache checks and five single-layer layout checks in a separate Mac view.

### 🧪 Evidence and verification

The research cutoff remains 31 December 2026 UTC. The comparisons use published measurements and explicitly labeled estimates. The Mac checks use synthetic inputs and random weights. This release adds no new pretrained-model runs.

Browser tests cover all 29 chart settings, scale consistency, source links, selection changes, navigation, filters and layouts at 320, 390, 900 and 1,350 pixels.

### 📥 Offline edition

Extract the ZIP and open **docs/index.html**. The bundle includes all ten CSV datasets and the reproduction scripts. The attached SHA-256 file verifies the ZIP. The [benchmark CSV](https://github.com/dmoliveira/kv-cache-atlas/blob/v1.1.0/docs/data/benchmarks.csv) is also available separately.

## v1.0.0 · 31 December 2026 UTC

The first public edition of **KV Cache Atlas** follows the path from a research claim to an implementation and a model you can test.

[🌐 Explore the atlas](https://dmoliveira.github.io/kv-cache-atlas/) · [📚 Browse by year](https://github.com/dmoliveira/kv-cache-atlas/tree/v1.0.0/research)

### 🧭 What’s included

- **Timeline** with 256 records spanning 2017–2026. Filter 188 techniques and 68 milestones by year, family, engine, evidence level or Mac feasibility.
- **Implementation index** with 210 paths across 44 engines and libraries, plus 314 GitHub references.
- **Literature search** covering 1,184 paper records. Search by paper identifier, author or title.
- **Model planner** with 85 records, a choice or control for every technique and a second comparison for 176 techniques.
- **Source model index** connecting 90 overlapping groups to 241 entries. The reported base model remains unclear for DepthWeave.
- **Memory lab** with interactive [TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#lab?case=tq), [LastKV](https://dmoliveira.github.io/kv-cache-atlas/#lab?case=last) and [KVBits](https://dmoliveira.github.io/kv-cache-atlas/#lab?case=bits) examples.
- **Offline edition** with the full site, nine CSVs, research chapters, diagrams and reproducible check scripts.

### 🧪 Verification

The 15 cache checks and five single-layer checks returned finite results of the expected shape. The website passed navigation, filtering, calculator and responsive layout tests at 320, 390, 900 and 1,350 pixels.

### ⚠️ Interpretation

The research snapshot ends on 31 December 2026 UTC. The broad bibliography includes discovery leads. Paper results come from their cited sources. The local checks use synthetic inputs and random layer weights. Memory estimates exclude peak runtime allocations. Proposed test models may require an adaptation, trained weights or a different accelerator.

### 📥 Use the download

Extract the attached ZIP and open **docs/index.html** in a browser. The SHA-256 file verifies the ZIP. No model weights are included.
