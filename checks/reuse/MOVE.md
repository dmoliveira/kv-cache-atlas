# What changes when the same fact moves?

[Explore all nine questions](https://dmoliveira.github.io/kv-cache-atlas/#move) · [CSV](../../docs/data/move.csv) · [4B log](runs/vl4-move.jsonl) · [8B log](runs/vl8-move.jsonl) · [Earlier position breakdown](DEPTH.md#target-position)

## Matched 4B and 8B results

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

The 4B split layout gained three finished hits and lost two. It used 21 more tokens overall. First, middle and last completion counts changed from 7, 5 and 9 to 8, 6 and 8 out of nine. The 8B disadvantage at the end did not carry over at the same magnitude to 4B. Both 4B errors involved one key, so a difference of two hits does not represent two independent facts.

Cache sizes are mean bytes per KV head and position. The replay column simulates stopping after the first complete bold number as detailed below. It preserves the observed first numbers in all 162 cases, including the two mistakes. The 401 output tokens following the 8B split fields account for 62.3% of its recorded output. We did not run a shorter live decode.

Both tokenizers produced identical input digests for all 27 prompts and every cache. All 54 original-position controls reproduced the previous token sequence. The CPU audit verified every response and replay boundary. Across 48 strict efficiency comparisons, 25 lost a previously correct answer under the selected score and 23 preserved all hits but increased token use or elapsed time overall or for individual prompts. All runs used one turn. The comparisons overlap and timing includes other activity on the Mac.

## Original 8B results

All 81 first numbers matched. This table counts hits that also stopped before the 32-token cap. All 27 controls matched their previous output token sequences exactly. All 54 trials on edited prefixes still retrieved the requested value. Three outputs used thousands separators. The unbroken-digit score therefore gives 25/27 for BF16, 26/27 for uniform and 27/27 for split.

| Cache per KV head and position | First | Middle | Last | Total finished | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| BF16 · 512 B | 9/9 | 9/9 | 9/9 | 27/27 | 274 |
| Uniform four-bit keys · 100 B | 7/9 | 4/9 | 5/9 | 16/27 | 512 |
| Four-bit then three-bit keys · 92 B | 6/9 | 2/9 | 2/9 | 10/27 | 644 |

**Four keys changed in the same direction at 92 bytes.** [Thoughtful-infarction](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=2), [difficult-dough](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=5), [aware-tofu](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=7) and [uppity-lie](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=8) finished only in the first third. Two other keys finished at all positions and three at none. The earlier last-third gap also appears in the middle here. This sample shows no uniquely late penalty.

**Moving from 100 B to 92 B lost seven finished answers and gained one.** The gain was [accessible-vendor in the middle](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=first-92&fact=4). The net loss of six cost 132 additional output tokens, a 25.8% increase. If a caller extracts only the first number, both caches retrieved it. A caller requiring a natural stop within 32 tokens had more successes with the uniform cache.

We ran strict per-question efficiency checks on all 24 exported pairs. All 12 numeric comparisons tied on hits and used one turn per question. Each flagged higher token use and elapsed time overall or for individual prompts. Each of the 12 completion comparisons lost at least one previously finished response. No pair used extra turns.

## Replay a stop after the number

The [live follow-up](LIVE.md) tests these predictions with two fresh decodes on each prompt.

[Explore the output tokens](https://dmoliveira.github.io/kv-cache-atlas/#move?model=vl4&mode=tq42&fact=2) · [Rule](field_stop.py) · [Earlier responses](../../docs/data/depth.csv)

**How much output would a number-only caller need?** This is a post hoc calculation on greedy generations. The replay reads the token stream from the start, allows an optional colon, then requires a space, an opening Markdown bold marker, seven digits and a closing marker. It accepts valid thousands separators. It stops at the first token that completes this pattern, including any trailing characters in that token. It never looks up the expected answer to decide when to stop. If no field closes, the replay charges every original token.

- `field_value` holds the extracted digits, or an empty cell if the pattern never matched.
- `replay_tokens` counts generated tokens through the closing marker or the full response on fallback. The CPU audit independently decodes successive prefixes with the pinned tokenizer to verify the first match.
- `field_correct` checks the extracted value against the expected number. It is zero for both wrong and absent fields. Filter on `field_value` to distinguish them. The existing numeric grade can also credit a correct answer without this markup.

A caller that wants explanations should keep the full response. A number-only caller could test a streaming parser with a fallback. The estimate excludes inference overhead and gives no wall-time guarantee. The token IDs in this implementation apply only to these checkpoints. A bare stop string of two asterisks could also match the opening marker.

### What a format check misses

We also applied this rule to all 1,536 saved outputs from the [earlier 16-layout study](DEPTH.md). These include weak configurations and overlap with the unedited position controls. Keep the two datasets separate. The earlier sample shows failure modes across a wider range of precision settings.

| Model | Correct closed field | Wrong closed field | No match | Correct first number despite no match |
| --- | ---: | ---: | ---: | ---: |
| 4B | 260 | 67 | 441 | 39 |
| 8B | 550 | 142 | 76 | 7 |
| Total | 810 | 209 | 517 | 46 |

The 517 unmatched responses include 82 immediate stops with no output tokens. Of 1,019 well-formed fields, 209 contained a wrong number. [Uniform three-bit keys on 4B](https://dmoliveira.github.io/kv-cache-atlas/#move?model=vl4&study=tq32) produced six complete fields and all six were wrong. Both BF16 controls returned all 48 fields correctly per model. This pooled fraction depends on how many weak policies are included. It cannot predict the error rate for a specific production cache.

[Geng et al., JSONSchemaBench](https://arxiv.org/abs/2501.10868) evaluate generation quality alongside format compliance and efficiency. Their [benchmark code](https://github.com/guidance-ai/jsonschemabench) covers constrained JSON generation. Our narrower test checks existing free-text responses without constraining the decoder.

## Design

The earlier test grouped 24 different questions by answer location. This time every third contains the **same nine questions**. We take questions B, C and D from documents 4–6 of the pinned [RULER sample](../transfer/inputs.json), task `niah_multikey_2`. These are the existing lookups nearest 15%, 50% and 85% of the document after reserving the original question. They were chosen by location. The earlier 8B result motivated this follow-up, so this is a targeted diagnostic on familiar material.

| Shift | First third | Middle third | Final third |
| --- | --- | --- | --- |
| 0 · original | B | C | D |
| 1 | D | B | C |
| 2 | C | D | B |

[Input construction](move.py) rotates whole fact sentences. Each key keeps its value and the exact same question. The set of facts, intervening text, total token count and multiplicity of each token stay fixed. The first digit can move a few tokens within its intended slot because keys have different lengths. `target_token` is zero-based in the CSV and the web page displays a one-based count. `index` 3–5 identifies the document and `asked` 0–2 identifies the original B–D question.

Each prefix gets one BF16 prefill. We rotate cache order, branch three independent caches and start each question from an isolated copy. The 27 original-position trials repeat earlier inputs. The remaining 54 use changed prefixes. We keep all responses, including those stopped by the cap. Compare positions **within a key** and policies **within an exact prompt**.

| Cache | Key width | Value width | Stored bytes per position per KV head |
| --- | --- | --- | ---: |
| BF16 | 16 | 16 | 512 |
| Uniform | 4 | 2 | 100 |
| Split | 4 for layers 0–17, 3 for 18–35 | 2 | 92 |

These are mean cache payload sizes across layers, including two 16-bit norms in the compressed cases. We hold weights fixed within each checkpoint, [Qwen3-VL 4B](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit) and [8B](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit) Instruct, both with 4-bit weights on the 64 GiB Apple M5 Pro. We use the text decoder, MLX-VLM and TurboQuant seed 0. See the [runtime and cache accounting](DEPTH.md#runtime-and-accounting).

A numeric hit means the first number matches, allowing valid comma groups. A finished hit also requires a natural stop before 32 generated tokens. The second score measures whether the response ended within budget. Extra explanation can consume the remaining tokens after a correct number. Neither metric evaluates the explanation. Three documents share a synthetic format, and rotating three sentences changes their neighbors together. Only three of the six possible permutations were tested. A change within a key reveals sensitivity to this edit. It cannot separate absolute position from local context.

## Research behind the controls

| First public version | Study and code | What it tests | Connection to this experiment |
| --- | --- | --- | --- |
| 6 July 2023 | [Liu et al. · Lost in the Middle](https://arxiv.org/abs/2307.03172) · [Code](https://github.com/nelson-liu/lost-in-the-middle) | How retrieval and multi-document QA change when relevant information moves | Compare the same question at several positions. |
| 9 April 2024 | [Hsieh et al. · RULER](https://arxiv.org/abs/2404.06654) · [Code](https://github.com/NVIDIA/RULER) | Retrieval, tracing, aggregation and QA at different lengths | This study adapts one retrieval task. It cannot estimate a model’s effective context length. |
| 14 June 2024 | [Kuratov et al. · BABILong](https://arxiv.org/abs/2406.10149) · [Code](https://github.com/booydar/babilong) | Reasoning over facts dispersed in background text | A follow-up could move supporting facts independently and score the joint answer. |
| 16 July 2024 | [Li et al. · NeedleBench](https://arxiv.org/abs/2407.11963) · [OpenCompass v2 guide](https://github.com/open-compass/opencompass/blob/main/opencompass/configs/datasets/needlebench_v2/readme.md) | Retrieval and reasoning across depths and information densities | We hold density fixed within each document. |
| 3 October 2024 | [Yen et al. · HELMET](https://arxiv.org/abs/2410.02694) · [Code](https://github.com/princeton-nlp/HELMET) | Generalization across downstream long-context tasks | Compare cache policies on document QA before drawing conclusions about broader applications. |
| 7 February 2025 | [Modarressi et al. · NoLiMa](https://arxiv.org/abs/2502.05167) · [Code](https://github.com/adobe-research/NoLiMa) | Retrieval when the question has little literal overlap with the evidence | Our questions repeat each key verbatim. Indirect references remain untested. |

## Reproduce

Follow [input preparation](DEPTH.md#reproduce-and-audit) and set `VL4_DIR` and `VL8_DIR` to the pinned checkpoints. The first command checks the published logs on CPU using the tokenizer alone. The measurement requires the same MLX environment as the layer experiment. Output paths must be new.

```bash
prompts=dist/depth-inputs/depth.json
python3 checks/reuse/audit_move.py "$VL8_DIR" "$prompts"
python3 checks/reuse/audit_move.py --key vl4 "$VL4_DIR" "$prompts"
bash checks/reuse/apple.sh --move --key vl4 "$VL4_DIR" "$prompts" dist/move4.jsonl
python3 checks/reuse/audit_move.py --key vl4 "$VL4_DIR" "$prompts" --runs dist/move4.jsonl
bash checks/reuse/apple.sh --move "$VL8_DIR" "$prompts" dist/move.jsonl
python3 checks/reuse/audit_move.py "$VL8_DIR" "$prompts" --runs dist/move.jsonl
python3 scripts/export_seed_pairs.py --move dist/move-comparisons
python3 tests/verify.py
```

The exporter uses both committed logs. It produces 48 matched comparisons covering three cache pairs, two scoring rules and four overlapping groups (all questions and each third). Shared cache setup is divided across its three questions. Per-answer elapsed time excludes the common prefill. Concurrent activity on the Mac makes these times unsuitable for speed rankings.
