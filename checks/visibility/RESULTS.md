# Which question did the selector see?

[Interactive maps](https://dmoliveira.github.io/kv-cache-atlas/#visibility) · [Protocol and limits](README.md) · [CSV](../../docs/data/visibility.csv) · [Raw observations](runs/)

Each checkpoint answers 15 prompts with full KV and six smaller caches. Each task contributes three examples. Mean credit includes partial answers. A gain or loss counts a change in full credit against the same full-cache example. Caps count answers that exhausted their allowance.

All variants share a dense prefill. The time columns are separate medians in milliseconds from one run per example on a shared M5 Pro. Probe includes a disposable suffix pass when present. Rank includes sorting. Gather includes the cache branch. Answer starts after these stages. Output lengths vary. Do not infer throughput from these timings.

## Qwen3-VL 4B

15 of 15 full-cache token sequences matched the [earlier task run](../transfer/RESULTS.md) at the same output limit.

| Selection | Mean | Full credit | Gained | Lost | Caps | Probe | Rank | Gather | Answer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

### Same prompts and output limits

The reference and candidate share a model and the same 15 inputs. The first three lines use the earlier task pilot as the reference, including the 128-token four-value follow-up. Storage is the sum of prefix bytes divided by the sum with full KV. The final columns count prompts that crossed the full-credit threshold. The runs have different setup costs.

| Reference → candidate | Stored KV | Mean credit | Full credit | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Affine 4-bit → actual question 25% | 28.12% → 25.00% | 98.3% → 98.3% | 14/15 → 14/15 | 1 | 1 |
| TurboQuant 4-bit → actual question 25% | 25.78% → 25.00% | 98.3% → 98.3% | 14/15 → 14/15 | 1 | 1 |
| TurboQuant 4-bit → actual question 6.25% | 25.78% → 6.24% | 98.3% → 94.0% | 14/15 → 13/15 | 1 | 2 |
| Other → actual question at 25% | 25.00% → 25.00% | 78.3% → 98.3% | 11/15 → 14/15 | 3 | 0 |
| Other → actual question at 6.25% | 6.24% → 6.24% | 74.0% → 94.0% | 9/15 → 13/15 | 4 | 0 |
| Full KV | 95.0% | 13/15 | 0 | 0 | 3 | 0.0 | 0.0 | 1.9 | 1,249.2 |
| Document only · 25% | 36.0% | 5/15 | 0 | 8 | 12 | 0.0 | 338.3 | 103.3 | 2,127.9 |
| Other question · 25% | 78.3% | 11/15 | 1 | 3 | 5 | 298.2 | 256.0 | 60.8 | 1,252.9 |
| Actual question · 25% | 98.3% | 14/15 | 1 | 0 | 3 | 338.7 | 251.5 | 85.3 | 874.9 |
| Document only · 6.25% | 13.3% | 1/15 | 0 | 12 | 15 | 0.0 | 338.3 | 58.3 | 3,386.5 |
| Other question · 6.25% | 74.0% | 9/15 | 0 | 4 | 9 | 298.2 | 256.0 | 64.9 | 1,459.5 |
| Actual question · 6.25% | 94.0% | 13/15 | 1 | 1 | 6 | 338.7 | 251.5 | 75.4 | 1,263.9 |

### Mean credit by task

| Selection | Single key | Competing keys | Four values | Variables | Paragraph |
|---|---:|---:|---:|---:|---:|
| Full KV | 100.0% | 100.0% | 75.0% | 100.0% | 100.0% |
| Document only · 25% | 66.7% | 0.0% | 0.0% | 80.0% | 33.3% |
| Other question · 25% | 100.0% | 0.0% | 91.7% | 100.0% | 100.0% |
| Actual question · 25% | 100.0% | 100.0% | 91.7% | 100.0% | 100.0% |
| Document only · 6.25% | 33.3% | 0.0% | 0.0% | 33.3% | 0.0% |
| Other question · 6.25% | 100.0% | 0.0% | 83.3% | 86.7% | 100.0% |
| Actual question · 6.25% | 100.0% | 100.0% | 83.3% | 86.7% | 100.0% |

### Was the number intact?

Each row counts 18 seven-digit targets in nine prompts. Intact means at least one of the 288 layer and KV-head pairs kept all seven token positions together. Found means the answer contained the digit string. A head may carry information about earlier positions even after their own KV entries are gone.

| Selection | Intact and found | Intact and missed | Split or missing and found | Split or missing and missed |
|---|---:|---:|---:|---:|
| Document only · 25% | 2 | 16 | 0 | 0 |
| Other question · 25% | 14 | 3 | 0 | 1 |
| Actual question · 25% | 17 | 1 | 0 | 0 |
| Document only · 6.25% | 1 | 6 | 0 | 11 |
| Other question · 6.25% | 13 | 2 | 0 | 3 |
| Actual question · 6.25% | 16 | 2 | 0 | 0 |

## Qwen3-VL 8B

15 of 15 full-cache token sequences matched the [earlier task run](../transfer/RESULTS.md) at the same output limit.

| Selection | Mean | Full credit | Gained | Lost | Caps | Probe | Rank | Gather | Answer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

### Same prompts and output limits

The reference and candidate share a model and the same 15 inputs. The first three lines use the earlier task pilot as the reference, including the 128-token four-value follow-up. Storage is the sum of prefix bytes divided by the sum with full KV. The final columns count prompts that crossed the full-credit threshold. The runs have different setup costs.

| Reference → candidate | Stored KV | Mean credit | Full credit | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Affine 4-bit → actual question 25% | 28.12% → 25.00% | 100.0% → 96.7% | 15/15 → 13/15 | 0 | 2 |
| TurboQuant 4-bit → actual question 25% | 25.78% → 25.00% | 98.3% → 96.7% | 14/15 → 13/15 | 1 | 2 |
| TurboQuant 4-bit → actual question 6.25% | 25.78% → 6.24% | 98.3% → 78.7% | 14/15 → 10/15 | 0 | 4 |
| Other → actual question at 25% | 25.00% → 25.00% | 76.7% → 96.7% | 10/15 → 13/15 | 4 | 1 |
| Other → actual question at 6.25% | 6.24% → 6.24% | 70.0% → 78.7% | 10/15 → 10/15 | 3 | 3 |
| Full KV | 100.0% | 15/15 | 0 | 0 | 2 | 0.0 | 0.0 | 0.5 | 1,015.7 |
| Document only · 25% | 38.3% | 5/15 | 0 | 10 | 9 | 0.0 | 139.0 | 54.7 | 1,321.0 |
| Other question · 25% | 76.7% | 10/15 | 0 | 5 | 6 | 152.3 | 117.1 | 66.2 | 718.9 |
| Actual question · 25% | 96.7% | 13/15 | 0 | 2 | 6 | 155.7 | 97.3 | 27.7 | 562.6 |
| Document only · 6.25% | 10.7% | 1/15 | 0 | 14 | 14 | 0.0 | 139.0 | 26.9 | 1,488.4 |
| Other question · 6.25% | 70.0% | 10/15 | 0 | 5 | 8 | 152.3 | 117.1 | 71.1 | 845.2 |
| Actual question · 6.25% | 78.7% | 10/15 | 0 | 5 | 8 | 155.7 | 97.3 | 24.4 | 1,530.1 |

### Mean credit by task

| Selection | Single key | Competing keys | Four values | Variables | Paragraph |
|---|---:|---:|---:|---:|---:|
| Full KV | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Document only · 25% | 66.7% | 0.0% | 25.0% | 66.7% | 33.3% |
| Other question · 25% | 100.0% | 0.0% | 83.3% | 100.0% | 100.0% |
| Actual question · 25% | 100.0% | 100.0% | 83.3% | 100.0% | 100.0% |
| Document only · 6.25% | 33.3% | 0.0% | 0.0% | 20.0% | 0.0% |
| Other question · 6.25% | 100.0% | 0.0% | 83.3% | 100.0% | 66.7% |
| Actual question · 6.25% | 100.0% | 66.7% | 66.7% | 93.3% | 66.7% |

### Was the number intact?

Each row counts 18 seven-digit targets in nine prompts. Intact means at least one of the 288 layer and KV-head pairs kept all seven token positions together. Found means the answer contained the digit string. A head may carry information about earlier positions even after their own KV entries are gone.

| Selection | Intact and found | Intact and missed | Split or missing and found | Split or missing and missed |
|---|---:|---:|---:|---:|
| Document only · 25% | 5 | 13 | 0 | 0 |
| Other question · 25% | 13 | 4 | 0 | 1 |
| Actual question · 25% | 16 | 2 | 0 | 0 |
| Document only · 6.25% | 1 | 11 | 0 | 6 |
| Other question · 6.25% | 13 | 2 | 0 | 3 |
| Actual question · 6.25% | 13 | 5 | 0 | 0 |
