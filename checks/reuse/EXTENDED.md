# 📏 What changes when the answer can run longer?

[Inspect the answers](https://dmoliveira.github.io/kv-cache-atlas/#extended) · [36 matched pairs](../../docs/data/extended.csv) · [Original pilot](QA.md) · [4B raw runs](runs/vl4-extended.jsonl) · [8B raw runs](runs/vl8-extended.jsonl)

## Results

**A longer answer helped most on a list.** All 36 reruns reproduced the earlier token prefix. All 18 capped answers continued and stopped before 128 tokens. The 18 controls produced identical outputs. Of the 18 extensions, nine gained F1, eight lost F1 and one tied.

| Six questions × six configurations | Output tokens | Mean F1 / 100 | Exact / 36 | At limit |
| --- | ---: | ---: | ---: | ---: |
| 32 measured | 809 | 39.93 | 1 | 18 |
| Dataset limits replayed | 1,115 | 40.29 | 5 | 8 |
| 128 measured | 1,392 | 40.05 | 5 | 0 |

The longer run used 583 extra output tokens (+72.1%). The dataset replay used 277 fewer than the longer run and retained all five exact matches. The six model-by-layout comparisons all raised token and latency flags in the matched efficiency check, including two with latency flags at individual question level. No comparison added a turn.

- [Qasper question 5](https://dmoliveira.github.io/kv-cache-atlas/#extended?case=4) asked for a list. It took 43–45 tokens to complete. All six scores improved. This one question accounted for all four new exact matches. Excluding its six pairs, the other 30 answers averaged 30.56 F1 at 32 tokens and 28.45 at 128. This is a post hoc sensitivity check.
- [8B split, 2Wiki question 1](https://dmoliveira.github.io/kv-cache-atlas/#extended?model=vl8&mode=first-92&case=12) eventually gives the reference place, Ozalj, after initially saying it cannot tell. The answer earns only 4.44 F1 because the scorer evaluates all 85 tokens. The dataset limit of 32 cuts off that correction.
- [8B uniform, MultiFieldQA question 5](https://dmoliveira.github.io/kv-cache-atlas/#extended?model=vl8&mode=tq42&case=10) goes from 43.75 at 32 tokens to 25.45 at 64 and 20.78 at 94. A drop in overlap alone does not establish a factual error.

## Effect on the original pilot

For each row, keep the 12 unaffected scores and replace just the six selected scores. This reconstructs a full-pilot comparison without rerunning the early stops. Each mean covers 18 questions. The models share the questions, so these are repeated observations on a small sample.

| Qwen3-VL | KV layout | 32 | Dataset limits | 128 |
| --- | --- | ---: | ---: | ---: |
| 4B | BF16 | 46.23 | 46.39 | 46.33 |
| 4B | Uniform | 42.95 | 43.52 | 43.52 |
| 4B | Split | 34.84 | 36.03 | 36.03 |
| 8B | BF16 | 41.98 | 42.87 | 42.87 |
| 8B | Uniform | 40.10 | 39.27 | 38.93 |
| 8B | Split | 41.98 | 40.70 | 40.64 |

The original 8B near tie is sensitive to the answer budget. At 128 tokens BF16 leads split by 2.23 points. On 4B, split still trails BF16 by 10.30 points. Keep the answer budget fixed across layouts and report how often each layout hits the ceiling.

## Selection and controls

The [original pilot](QA.md) has 18 questions × two checkpoints × three layouts. Eighteen answers used all 32 available tokens. Before running the follow-up we selected the union of the affected questions across every model and layout. We repeated each selected question on **both** models with **all three** layouts, including 18 answers that had finished early. The six-question subset overrepresents long answers.

| LongBench v1 dataset | Question numbers in file order, starting at 1 | Dataset generation limit |
| --- | --- | ---: |
| Qasper | 5 | 128 |
| MultiFieldQA English | 4, 5, 6 | 64 |
| 2WikiMultiHopQA | 1, 2 | 32 |

The 32-token answers come from the original run. We generated 36 fresh answers with a 128-token ceiling. Both use greedy text decoding on the same 64 GiB M5 Pro, the same 4-bit Qwen3-VL Instruct weights and MLX-VLM 0.8.1. BF16 keeps the original cache. Uniform uses TurboQuant K4/V2 for all 36 layers. Split switches from K4/V2 to K3/V2 halfway through. Both use seed zero. The document, suffix, order of layouts and prefix storage stayed fixed.

**Replay** uses [LongBench’s per-dataset output limits](https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/config/dataset2maxlen.json). We slice generated token IDs before decoding. Qasper uses the long answer, MultiFieldQA uses up to 64 tokens and 2Wiki uses the original answer. The replay has no timing measurements. The sample, model template and prompt boundaries remain specific to this pilot. See the [LongBench paper](https://arxiv.org/abs/2308.14508) for the broader evaluation.

**Validation** checks the original and new input hashes, token counts, layouts, cache bytes, sign digests, reference answers and token prefixes. The shorter answer must match the first 32 tokens of its rerun or the full output if shorter. An answer can reach the limit just before it would have stopped, so we count actual extensions separately. The tokenizer audit checks the saved text and produces the replay files. The [offline builder](../../scripts/extended_data.py) recomputes normalized word F1 and exact match. The CSV stores F1 fractions. The page and tables use a 0–100 scale.

## Reproduction

Follow the [original input preparation and model instructions](QA.md#reproduce) through creation of `qa.json`. Use the same `dir`, `VL4_DIR` and `VL8_DIR` variables. The runner refuses to overwrite an existing output. Set different output names for repeated runs.

~~~bash
set -eu
p=/Applications/oMLX.app/Contents/Resources/Python
for key in vl4 vl8; do
  model="$VL4_DIR"
  if [ "$key" = vl8 ]; then model="$VL8_DIR"; fi
  output="$dir/$key-extended.jsonl"
  bash checks/reuse/apple.sh --qa "$key" "$model" "$dir/qa.json" "$output" --extended
  PYTHONPATH="$p/framework-mlx-base/lib/python3.11/site-packages" \
    "$p/cpython-3.11/bin/python3" -B checks/reuse/audit_qa.py \
    "$key" "$model" "$dir/qa.json" "$output" --replay "$dir/$key-replay.json"
done
python3 scripts/export_seed_pairs.py --extended dist/extended-pairs
~~~

To verify only the published answers, skip the generation command, point `output` at `checks/reuse/runs/$key-extended.jsonl` and compare the saved replay with `checks/reuse/runs/$key-replay.json`. The final export reads the published rows. Each model and cache combination yields one comparison of six matched inputs. Exact match determines pass or fail. Each answer costs one turn. Elapsed time includes layout setup and decoding with the document already cached. Different run times and concurrent work on the Mac prevent reliable speed comparisons.
