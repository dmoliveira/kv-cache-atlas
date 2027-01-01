# 🔍 Does the selector need the question?

[Inspect the maps](https://dmoliveira.github.io/kv-cache-atlas/#visibility) · [Scores and costs](RESULTS.md) · [210 answers in CSV](../../docs/data/visibility.csv) · [4B raw run](runs/vl4.jsonl) · [8B raw run](runs/vl8.jsonl)

We compared three ways of ranking the same prefilled document. The document-only rule is reusable before the user asks anything. The second rule gets a different question from the same task. The third gets the actual question. Every resulting cache then serves the actual question from scratch. A full-cache answer anchors each comparison.

This small, text-only experiment uses the [query visibility audit](https://arxiv.org/html/2607.11942v1#S4.T2) to frame the question. The selector borrows the recent-query window and pooling idea from [SnapKV](https://arxiv.org/abs/2404.14469) and its [KVpress implementation](https://github.com/NVIDIA/kvpress/blob/0c911702741198df6f5120efe9b4302b6969d849/kvpress/presses/snapkv_press.py). We changed the window inputs, protected positions, candidate normalization and model. The implementation lives in [observe.py](observe.py), outside the MLX-VLM distribution.

## Read the paired answers

- On [8B at 6.25%](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&budget=16&ref=other), both question probes earn full credit on 10 of 15 prompts. Switching to the actual question gains two competing-key cases and one four-value case. It loses two other four-value cases and one variable-tracking case. Mean credit rises from 70.0% to 78.7%.
- On [4B at 25%](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=4&mode=tail&task=niah_multikey_2), the document-only cache retains every digit of all 18 target numbers in at least one layer and head per target. The answers contain only two. An intact span alone cannot establish that a model can locate or use it.
- The [TurboQuant comparison](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=4&task=niah_multivalue&index=1&ref=tq4) joins the earlier task run by checkpoint, task and source index. It uses the 128-token four-value follow-up and the original 32-token responses elsewhere. All 30 full-cache answers reproduced the earlier token sequences. The results here use a different denominator from the earlier 18-prompt task page.

## Reproduce

The run on 1 January 2027 UTC used an Apple M5 Pro with 64 GiB of unified memory, Metal and the Python 3.11 environment in oMLX 0.8.9. Package versions were MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1, NumPy 2.3.5 and tokenizers 0.23.3. Set `VL4_DIR` and `VL8_DIR` to local folders containing the two Qwen3-VL Instruct 4-bit checkpoints from the [file manifest](../manifest.json). The runner checks file hashes and uses the text decoder only.

~~~bash
python3.11 -m venv dist/visibility-env
dist/visibility-env/bin/python -m pip install duckdb==1.4.4
dist/visibility-env/bin/python checks/transfer/prepare.py dist/visibility-inputs
prompts=dist/visibility-inputs/prompts.json
bash checks/visibility/apple.sh vl4 "$VL4_DIR" "$prompts" dist/visibility-4b.jsonl
bash checks/visibility/apple.sh vl8 "$VL8_DIR" "$prompts" dist/visibility-8b.jsonl
~~~

The [preparation script](../transfer/prepare.py) downloads the [pinned inputs](../transfer/inputs.json). If you already prepared them for the [original task experiment](../transfer/README.md), reuse its `prompts.json`. With a separate matching Python environment, call [observe.py](observe.py) directly with the same arguments. The runner checks the input digest, requires Metal and writes to a new file. Model weights and full prompts stay outside this repository.

## Design

1. Take the first three examples per task from four [RULER](https://arxiv.org/abs/2404.06654) tasks in [lighteval’s Qwen generation](https://huggingface.co/datasets/lighteval/RULER-8192-Qwen-3) and English passage retrieval in [LongBench](https://arxiv.org/abs/2308.14508). Counting uses the same question each time, so we exclude it. Keep the earlier chat wrapper and the split between prefix and suffix. The suffix contains the question and answer cue.
2. Discard a shorter warm-up. For each prompt, prefill the complete BF16 prefix once in 512-token chunks. Save the last 32 post-rotary query vectors per query head for the **document only** condition. The other conditions append the **next question** in the same task, cycling 1 → 2 → 3 → 1, or the **actual question**, to separate temporary copies of the full cache. Alternate probe order. Save the final 32 query vectors of each suffix. Discard the temporary KV and logits. No generated answer or reference label enters selection.
3. Work independently in each of 36 layers and eight KV heads. Protect the first four and last 32 prefix positions. Compute scaled, float32 query–key dot products and normalize over eligible positions only. Average the resulting probabilities across the 32 queries and the query heads sharing this KV head. Smooth with a five-position mean and zero padding. Rank once per probe. Both budgets include the protected positions.
4. Keep `floor(prefix / 4)` or `floor(prefix / 16)` positions per KV head. Gather identical K and V indices in original order. Input positions for the next forward pass start at the uncompressed prefix length. Rotate the order of the seven answer branches by example. Decode greedily until a stop token or the limit. Four-value retrieval allows 128 output tokens and all other tasks allow 32.
5. Regrade with the [shared scorer](../transfer/protocol.py). RULER credits the fraction of expected substrings in the answer, case-insensitive. LongBench retrieval credits the fraction of extracted numbers matching the expected paragraph. “Full credit” means a score of one, including answers that reached the cap. Extra text or guesses can receive credit. Inspect the responses before drawing conclusions.

## Stored bytes, costs and map data

The two decoders store 36 × 8 × 128 × 2 buffers × 2 bytes = **147,456 bytes per position** across all heads and layers. Active bytes are measured before adding the actual question. A full prefix and scratch arrays remain live while comparing branches. No result estimates the peak memory of a compact serving implementation.

- `prefill_ms` and `prefill_peak` describe the shared prefill. The peak is MLX allocator bytes. `probe_ms` covers a temporary suffix pass when present. `rank_ms` covers scoring and sorting. The budgets reuse one ranking, so do not sum the repeated probe and rank costs across them. `setup_ms` covers branching or gathering, `first_ms` covers the first answer forward pass and `wall_ms` covers the answer including that pass. Diagnostics are outside these timings.
- Each question probe processes an extra 1,027 suffix tokens across 15 prompts on each model, in the same single dialogue turn per prompt. In paired efficiency checks, the 4B actual-question run at 25% gained one full-credit answer over full KV but used those extra input tokens. The 8B run lost two answers. Timing also varies with output length and other activity on the Mac. This sample cannot support a general speed claim.
- `hist` counts retained positions in six consecutive blocks of six layers and 32 prefix intervals. Interval `i` is [floor(i × n / 32), floor((i + 1) × n / 32)). Divide a cell by 48 times its interval width to recover its fraction. The map uses square-root shading. Token labels in the UI start at one.
- `spans` contains zero-based half-open intervals for each unique seven-digit target after selection. `complete` counts KV heads retaining the entire span for each target and layer. The displayed total has 288 possible layer and head pairs. Variable tracking and paragraph retrieval have no numeric span diagnostic. The mask digest hashes the ordered little-endian int32 index array. It cannot recover individual masks.
- `input_sha256` hashes the compact JSON pair of prefix and suffix token lists. The earlier task digest also contains a forced timing trace. The build [checks the joins and mask aggregates](../../scripts/visibility_data.py) and exports a CSV with JSON fields for responses, targets, spans and diagnostics. Run `python3 tests/verify.py` to validate the recorded observations without loading models.

Question length, cue wording and the information shared by examples can all affect the ranking. There are only three examples per task and both checkpoints belong to the same family. These observations are a diagnostic for this selector and these prompts.
