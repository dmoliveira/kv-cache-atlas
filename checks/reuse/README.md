# 🔁 One document, four questions

[All question sets](https://dmoliveira.github.io/kv-cache-atlas/#guides) · [Open the original grid](https://dmoliveira.github.io/kv-cache-atlas/#reuse) · [Results](RESULTS.md) · [360 observations](../../docs/data/reuse.csv) · [4B raw answers](runs/vl4.jsonl) · [8B raw answers](runs/vl8.jsonl)

The [layer placement study](DEPTH.md) tests fixed key widths across layers on six documents. [Compare the answers](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [Audit the results](DEPTH-RESULTS.md)

The [three-seed follow-up](../transfer/SEEDS.md) checks the same prompts at four key/value bit splits. [Inspect full and partial scores](../transfer/SEEDS-RESULTS.md).

**Follow-up with eight questions per document.** Compare [nine key/value bit pairs](https://dmoliveira.github.io/kv-cache-atlas/#allocation) and three ways to share a position budget. The [protocol](BUDGET.md) covers the extra facts, rank rules, fixed-input attention checks and shuffled control. See [the full tables](ALLOCATION.md).

If a cache selects tokens to answer one question, can it still answer another question about the same document? The earlier [question visibility experiment](../visibility/README.md) used a control from another document. Here all four questions are valid for the same prefix. Each answer branches from a saved state. A previous answer never enters the next prompt.

[KVzip](https://arxiv.org/abs/2505.23416) and [ContrastKV](https://aclanthology.org/2026.acl-long.417/) study reusable caches. Our selector is a small implementation inspired by [SnapKV](https://arxiv.org/abs/2404.14469). We vary its observation window and pool four windows for a separate comparison. The numbers below refer only to this implementation and workload.

## Documents and score

- Use the first three `niah_multikey_2` examples in the [pinned lighteval RULER generation](https://huggingface.co/datasets/lighteval/RULER-8192-Qwen-3). Their document prefixes contain 7,706, 7,723 and 7,686 tokens, respectively, with the Qwen3-VL tokenizer.
- A repeats the original question. B, C and D use facts nearest 15%, 50% and 85% of the prefix by character offset, among unchosen keys with unique seven-digit values. Replace both references to the key in the question and answer cue. The prompt never states the answer outside the source fact. See [panels.py](panels.py).
- Score the first uninterrupted sequence of digits in the response. It must equal the entire reference number. A later correction cannot earn credit. Use greedy decoding, the same two stop IDs as the earlier test and a maximum of 32 generated tokens. A correct answer can still hit the limit.
- **Formatting check added after inspecting the logs.** Two correct 8B affine answers used comma separators. The recorded `score` reads only `9` from `9,646,460`. The derived `numeric_score` accepts correctly grouped thousands separators, so this becomes `9646460`. Both rules ignore later numbers. The other comma-formatted response was genuinely wrong. Switch between [numeric](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&source=a4&index=2&asked=2) and [strict digits](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&source=a4&index=2&asked=2&grade=strict) to inspect it. The original JSONL remains unchanged.
- Only 12 distinct questions occur per model. Nine are derived. The 36 different-question outcomes per budget repeat those 12 under three other selections. This is a paired diagnostic, with shared documents and correlated answers. It is unsuitable for inferring a population accuracy or a general score on RULER.

## What changes

| Policy | Before selection | Stored positions | Uses per document |
| --- | --- | ---: | ---: |
| Full KV | No question | All, BF16 | 4 |
| Affine 4-bit | No question | All, group size 64 | 4 |
| TurboQuant 4-bit | No question | All, MLX-VLM seed 0 | 4 |
| Document tail | Last 32 queries of the prefix | 25% or 6.25% | 4 per budget |
| One question | Last 32 queries of that question | 25% or 6.25% | 4 per guide and budget |
| Two or three known | Equal 32-query windows from each selected question | 4 per set and budget |
| All four known | Four equal 32-query windows | 25% or 6.25% | 4 per budget |

1. Prefill the document once in BF16 with 512-token chunks. The model weights use 4-bit quantization throughout. For each question, observe post-RoPE queries on a disposable full-cache branch. Discard that branch, including the question KV. The all-four rule requires the full question set up front.
2. Use [the same ranking function](../visibility/observe.py) in each layer and KV head. Average separately normalized attention probabilities over grouped query heads and positions. Smooth with width five. Always keep the first four positions and final 32. Fill the remaining slots in score order, then restore chronological order. Round the final position budget down. A single rank order supplies both budgets.
3. Fork every compressed prefix for four independent questions. On append, the MLX caches allocate new backing storage for a full buffer. Keep the absolute rotary position at the original document length, including when the physical cache is shorter. Each diagonal cell measures the guiding question. Off-diagonal cells test a different request for another key.
4. Measure retained bytes before appending. For each position and KV head, K plus V use 512 bytes in BF16, 144 in affine 4-bit and 132 in this TurboQuant implementation. Across 36 layers and eight KV heads, the two quantizers occupy 28.125% and 25.78125% of BF16 prefix bytes. The selectors save whole positions. These comparisons cover stored prefixes, excluding weights, temporary allocations and any full copy held by the harness.
5. For the **seven-digit span** diagnostic, count how many of the 288 layer and KV-head pairs kept all seven original token positions. Reference positions only enter diagnostics. Contextual information in other tokens can still carry the answer.

## All sixteen question sets

[Toggle A–D](https://dmoliveira.github.io/kv-cache-atlas/#guides) · [Counts and changes](GUIDES.md) · [Combined CSV](../../docs/data/guides.csv) · [4B additions](runs/vl4-subsets.jsonl) · [8B additions](runs/vl8-subsets.jsonl)

The extension asks how much of a document survives when we know only some requests ahead of time. It reuses the three documents, two checkpoints, four questions and two budgets above. Per document the original run measured zero known questions (the document tail), each single question and all four. The second run fills in the six pairs and four triples. Ten additional sets × four questions × two budgets × three documents × two models gives 480 new generations. The 840-row CSV includes the original 360 and both quantized controls.

Each new ranking pools 32 query vectors per selected question in A–D order. The harness computes all four probes to reuse them across combinations. Only the selected probes enter each ranking. The model sees the original question again for the answer, on a fresh branch of that compressed document. For example, `ac-16` selects using A and C and keeps one sixteenth per head. Asking B or D tests held-out evidence. `guide_keys`, `ask_key` and `role` describe this split in the CSV. `control` denotes full KV or a quantizer. The `tail` rule holds out every question.

The second session loads the same hashed weights and inputs and rebuilds the two all-four rankings for each document. It checks their selected position digests against the original logs before generating answers. The two runs have independent prefill times and peak allocations. Within a run, selection digests, byte counts and shared timing fields must match across all four requests.

### Interpret the counts

- The 25% and 6.25% panels repeat the same 12 prompts per model. Across the six pairs, each question appears in three pairs and is held out of three. Both denominators are 36. Across triples the denominators are 36 and 12.
- To measure the effect of adding one question, enumerate every starting set of size one to three and each possible addition. For each document, compare the two responses to that question and the responses to every previously known question. This gives 84 and 144 comparisons respectively per budget and checkpoint. These are paired changes. Some answers appear in multiple comparisons.
- The storage comparison uses four dedicated caches from the original single-question runs. Sum their prefix bytes, including duplicate positions. Compare with one shared quarter-cache on the same four prompts. The two allocations differ slightly due to rounding. A real service would need to keep all four branches available and route each question correctly. We measured the branches separately. The comparison estimates stored prefix bytes and says nothing about peak allocation or serving speed.


## Reproduce

The 1 January 2027 UTC run used the text decoder on an Apple M5 Pro with 64 GiB unified memory, Metal and oMLX 0.8.9's Python 3.11 runtime. The packages were MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1, tokenizers 0.23.3 and NumPy 2.3.5. Set `VL4_DIR` and `VL8_DIR` to the local folders in the [checkpoint manifest](../manifest.json). The [runner](measure_reuse.py) verifies their file hashes and the prepared input digest. Its output path must be new.

~~~bash
python3.11 -m venv dist/reuse-env
dist/reuse-env/bin/python -m pip install duckdb==1.4.4
dist/reuse-env/bin/python checks/transfer/prepare.py dist/reuse-inputs
prompts=dist/reuse-inputs/prompts.json
bash checks/reuse/apple.sh vl4 "$VL4_DIR" "$prompts" dist/reuse-4b.jsonl
bash checks/reuse/apple.sh vl8 "$VL8_DIR" "$prompts" dist/reuse-8b.jsonl
bash checks/reuse/apple.sh --subsets vl4 "$VL4_DIR" "$prompts" dist/subsets-4b.jsonl
bash checks/reuse/apple.sh --subsets vl8 "$VL8_DIR" "$prompts" dist/subsets-8b.jsonl
~~~

Reuse an existing `prompts.json` from the [task pilot](../transfer/README.md) to skip input preparation. With a matching standalone Python environment, call `checks/reuse/measure_reuse.py` directly with the same arguments after `apple.sh`. No model or document download is performed by the measurement script.

## Audit the comparisons

The [validator](../../scripts/reuse_data.py) checks every combination, grades the responses, recalculates storage, checks mask identity across questions and repeats the original A comparisons against previous model runs. It also checks the two models received identical tokenized inputs. The response JSONL includes token IDs. Columns `index` and `asked` use zero-based numbering. A selector called `q2-16` means “guide C, retain one sixteenth”. Timing columns in the CSV give durations in milliseconds. `wall_ms` includes the first token. The shared probe and setup costs repeat across rows. Avoid summing them four times.

[paired.py](paired.py) exports JSON with a full-cache reference and a matched candidate. For example, `python3 checks/reuse/paired.py checks/reuse/runs/vl4.jsonl different --divisor 4` covers all 36 changed-question pairs at 25%. Replace `different` with `same`, `pool`, `tail`, `a4` or `tq4` for 12-question comparisons. The default is the original strict grade. Add `--numeric` for comma-aware scoring. Choose `--divisor 16` for the tighter selection. Each row has one answer turn. Probe tokens are charged once per mask and shared preparation is amortized over the included requests. The original full prefill is treated as cached. This is accounting for the comparison, independent of test execution order.

In the matched comparison the 4B routed answers used 174 output tokens versus 216 shared. The 8B answers used 384 tokens in both layouts, reaching the 32-token cap on all twelve prompts. The 8B net gain of one includes a regression on document 1, question C. Only the first number is scored. Both layouts used twelve answer turns per model.

The runs shared the machine with other work. Output lengths and observed times varied substantially. Use the timings to inspect individual traces, and rerun under controlled load before making speed or deployment claims.

### Reproduce a subset or the routing comparison

The paired exporter accepts lower-case groups in alphabetical order, such as `ac` and `bcd`. It compares the four requests per document against full KV. The `routed` comparison always uses one shared quarter-cache as its baseline and one sixteenth per question as its candidate. Each strategy pays for exactly four probes per document.

~~~bash
python3 checks/reuse/paired.py checks/reuse/runs/vl4.jsonl ac \
  --divisor 16 --numeric --subsets checks/reuse/runs/vl4-subsets.jsonl
python3 checks/reuse/paired.py checks/reuse/runs/vl8.jsonl routed --numeric
~~~

Each command writes a matched JSON object to standard output. The [report generator](../../scripts/guide_data.py) computes the scores and storage directly from the validated observations.
