# RULER and LongBench samples on a 64 GiB M5 Pro

[Interactive answers](https://dmoliveira.github.io/kv-cache-atlas/#tasks) · [Protocol and limits](README.md) · [252 observations](../../docs/data/task-runs.csv) · [Raw runs](runs/)

The main run has 216 answers. Each task column shows mean partial credit on three examples. **Full** counts prompts earning 100% credit. **Capped** counts answers that hit the 32-token limit, including any with full credit. A full score can include extraneous text. These samples cannot estimate performance across either benchmark.

Active KV is the payload before the question, relative to full BF16 at the same length. The experiment shares a dense prefill. It cannot measure end-to-end memory savings from eviction.

## Qwen3-VL 4B Instruct · 4-bit weights

| Policy | Active KV | One hidden number | Competing keys | Four values | Variable tracking | Paragraph retrieval | Distinct paragraphs | Full | Capped |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=full) | 100.0% | 100.0% | 100.0% | 25.0% | 100.0% | 100.0% | 0.0% | 12/18 | 3/18 |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=a4) | 28.1% | 100.0% | 100.0% | 33.3% | 100.0% | 100.0% | 0.0% | 12/18 | 7/18 |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=tq4) | 25.8% | 100.0% | 100.0% | 33.3% | 100.0% | 100.0% | 0.0% | 12/18 | 4/18 |
| [Recent only](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=recent) | 25.0% | 0.0% | 33.3% | 41.7% | 0.0% | 0.0% | 0.0% | 1/18 | 12/18 |
| [Sinks + recent](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=sink) | 25.0% | 0.0% | 33.3% | 25.0% | 33.3% | 0.0% | 0.0% | 1/18 | 13/18 |
| [Key norm](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=norm) | 25.0% | 0.0% | 0.0% | 8.3% | 0.0% | 0.0% | 0.0% | 0/18 | 15/18 |

## Qwen3-VL 8B Instruct · 4-bit weights

| Policy | Active KV | One hidden number | Competing keys | Four values | Variable tracking | Paragraph retrieval | Distinct paragraphs | Full | Capped |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=full) | 100.0% | 100.0% | 100.0% | 33.3% | 100.0% | 100.0% | 0.0% | 12/18 | 5/18 |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=a4) | 28.1% | 100.0% | 100.0% | 33.3% | 100.0% | 100.0% | 0.0% | 12/18 | 4/18 |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=tq4) | 25.8% | 100.0% | 100.0% | 33.3% | 100.0% | 100.0% | 0.0% | 12/18 | 6/18 |
| [Recent only](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=recent) | 25.0% | 0.0% | 33.3% | 41.7% | 13.3% | 0.0% | 0.0% | 1/18 | 8/18 |
| [Sinks + recent](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=sink) | 25.0% | 0.0% | 33.3% | 25.0% | 20.0% | 0.0% | 0.0% | 1/18 | 12/18 |
| [Key norm](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=norm) | 25.0% | 0.0% | 0.0% | 25.0% | 0.0% | 0.0% | 0.0% | 0/18 | 15/18 |

The first four tasks use RULER reference coverage. The last two use LongBench numeric precision. See individual targets and responses before interpreting a score.

## Four-value retest

The 32-token limit cut off every full, affine and TurboQuant answer for this task. We repeated all six policies with 128 tokens. Each original token sequence matches the start of its repeat. The 36 repeats are a follow-up on the same three prompts per checkpoint. They are excluded from the tables above.

| Checkpoint | Policy | Credit at 32 | Credit at 128 | Full at 128 | Capped at 128 |
|---|---|---:|---:|---:|---:|
| Qwen3-VL 4B | [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=full&task=niah_multivalue&cap=128) | 25.0% | 75.0% | 1/3 | 3/3 |
| Qwen3-VL 4B | [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=a4&task=niah_multivalue&cap=128) | 33.3% | 91.7% | 2/3 | 3/3 |
| Qwen3-VL 4B | [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=tq4&task=niah_multivalue&cap=128) | 33.3% | 91.7% | 2/3 | 3/3 |
| Qwen3-VL 4B | [Recent only](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=recent&task=niah_multivalue&cap=128) | 41.7% | 41.7% | 0/3 | 3/3 |
| Qwen3-VL 4B | [Sinks + recent](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=sink&task=niah_multivalue&cap=128) | 25.0% | 41.7% | 0/3 | 3/3 |
| Qwen3-VL 4B | [Key norm](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=norm&task=niah_multivalue&cap=128) | 8.3% | 8.3% | 0/3 | 2/3 |
| Qwen3-VL 8B | [Full KV](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=full&task=niah_multivalue&cap=128) | 33.3% | 100.0% | 3/3 | 2/3 |
| Qwen3-VL 8B | [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=a4&task=niah_multivalue&cap=128) | 33.3% | 100.0% | 3/3 | 1/3 |
| Qwen3-VL 8B | [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=tq4&task=niah_multivalue&cap=128) | 33.3% | 91.7% | 2/3 | 1/3 |
| Qwen3-VL 8B | [Recent only](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=recent&task=niah_multivalue&cap=128) | 41.7% | 50.0% | 0/3 | 3/3 |
| Qwen3-VL 8B | [Sinks + recent](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=sink&task=niah_multivalue&cap=128) | 25.0% | 50.0% | 0/3 | 3/3 |
| Qwen3-VL 8B | [Key norm](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=norm&task=niah_multivalue&cap=128) | 25.0% | 33.3% | 0/3 | 2/3 |

## Answer cost in the original run

Each checkpoint and policy received the same 18 prompts, one turn per example. Seconds sum warm question-to-stop time and exclude setup and shared prefill. Output lengths varied. Background activity was uncontrolled, so use the totals to identify costs to investigate.

| Checkpoint | Policy | Output tokens | Answer seconds |
|---|---|---:|---:|
| Qwen3-VL 4B | Full KV | 238 | 45.44 |
| Qwen3-VL 4B | Affine 4-bit | 338 | 82.45 |
| Qwen3-VL 4B | TurboQuant 4-bit | 259 | 127.94 |
| Qwen3-VL 4B | Recent only | 451 | 79.39 |
| Qwen3-VL 4B | Sinks + recent | 439 | 59.93 |
| Qwen3-VL 4B | Key norm | 490 | 75.11 |
| Qwen3-VL 8B | Full KV | 285 | 31.55 |
| Qwen3-VL 8B | Affine 4-bit | 244 | 31.05 |
| Qwen3-VL 8B | TurboQuant 4-bit | 319 | 57.41 |
| Qwen3-VL 8B | Recent only | 301 | 23.17 |
| Qwen3-VL 8B | Sinks + recent | 411 | 33.46 |
| Qwen3-VL 8B | Key norm | 491 | 34.70 |
