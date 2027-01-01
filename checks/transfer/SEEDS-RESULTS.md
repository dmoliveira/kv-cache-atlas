# What changes with the TurboQuant seed?

[Interactive results](https://dmoliveira.github.io/kv-cache-atlas/#seeds) · [Protocol and commands](SEEDS.md) · [Task rows](../../docs/data/seeds.csv) · [Lookup rows](../../docs/data/seed-lookups.csv) · [Matched comparisons](../../docs/data/seed-pairs.csv)

The six-task panel includes 18 prompts. Only the four-value task gets up to 128 tokens in the extended view. The 32-token view reads the same generations up to token 32. On 24 lookups, numeric scoring accepts correctly grouped commas in the first number. Strict scoring reads the first uninterrupted digit run. Three prompts appear in both panels. Compare scores within a panel.

Each seed column counts full-credit responses. All, mixed and none count distinct prompts receiving full credit at three, one or two, or zero seeds. The count of different scores includes partial-credit changes. Full BF16 runs once per prompt and has no quantizer seed.

## Qwen3-VL 4B

### Six tasks · 32 tokens

BF16 scored 12/18. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq4&cap=32) | 25.78% | 12/18 | 12/18 | 12/18 | 12 | 0 | 6 | 1 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq42&cap=32) | 19.53% | 12/18 | 12/18 | 12/18 | 12 | 0 | 6 | 1 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq3&cap=32) | 19.53% | 7/18 | 7/18 | 6/18 | 5 | 3 | 10 | 6 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq24&cap=32) | 19.53% | 1/18 | 1/18 | 1/18 | 0 | 2 | 16 | 5 |

### Six tasks · longer four-value answers

BF16 scored 13/18. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq4&cap=128) | 25.78% | 14/18 | 13/18 | 13/18 | 13 | 1 | 4 | 1 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq42&cap=128) | 19.53% | 13/18 | 15/18 | 14/18 | 12 | 3 | 3 | 3 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq3&cap=128) | 19.53% | 7/18 | 8/18 | 6/18 | 5 | 4 | 9 | 7 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=tasks&mode=tq24&cap=128) | 19.53% | 1/18 | 1/18 | 1/18 | 0 | 2 | 16 | 5 |

### 24 lookups · numeric scoring

BF16 scored 24/24. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq4) | 25.78% | 24/24 | 24/24 | 24/24 | 24 | 0 | 0 | 0 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq42) | 19.53% | 24/24 | 24/24 | 24/24 | 24 | 0 | 0 | 0 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq3) | 19.53% | 0/24 | 2/24 | 4/24 | 0 | 6 | 18 | 6 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq24) | 19.53% | 0/24 | 0/24 | 0/24 | 0 | 0 | 24 | 0 |

### 24 lookups · strict scoring

BF16 scored 24/24. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq4&grade=strict) | 25.78% | 24/24 | 24/24 | 24/24 | 24 | 0 | 0 | 0 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq42&grade=strict) | 19.53% | 24/24 | 24/24 | 24/24 | 24 | 0 | 0 | 0 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq3&grade=strict) | 19.53% | 0/24 | 2/24 | 4/24 | 0 | 6 | 18 | 6 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&panel=lookups&mode=tq24&grade=strict) | 19.53% | 0/24 | 0/24 | 0/24 | 0 | 0 | 24 | 0 |

### Mean credit by task

Each BF16 cell averages three prompts. Each K/V cell gives three percentages, ordered by seed 0, 17 and 42. Each percentage averages the same three prompts. RULER uses target coverage. LongBench uses numeric precision.

| Task | BF16 | 4/4 | 4/2 | 3/3 | 2/4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [One hidden number · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=niah_single_1&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 33.3% / 33.3% / 33.3% |
| [Competing keys · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=niah_multikey_2&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% |
| [Four values · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=niah_multivalue&cap=32) | 25.0% | 33.3% / 25.0% / 33.3% | 25.0% / 25.0% / 33.3% | 25.0% / 33.3% / 33.3% | 0.0% / 33.3% / 0.0% |
| [Four values · 128](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=niah_multivalue&cap=128) | 75.0% | 91.7% / 75.0% / 83.3% | 83.3% / 100.0% / 83.3% | 75.0% / 75.0% / 58.3% | 0.0% / 33.3% / 0.0% |
| [Variable tracking · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=vt&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 60.0% / 80.0% / 33.3% | 0.0% / 0.0% / 0.0% |
| [Paragraph retrieval · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=passage_retrieval_en&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 66.7% / 100.0% | 0.0% / 0.0% / 0.0% |
| [Distinct paragraphs · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&task=passage_count&cap=32) | 0.0% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% |

### Cost and changes from 4/4 to 4/2

The two sides use the same number of turns and prompts. Each gain or loss crosses the full-credit threshold. Elapsed seconds include conversion and answering. Machine load and different sessions make these unsuitable for estimating a speedup.

| Panel | Seed | Gains | Losses | Output tokens | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| tasks | 0 | 0 | 1 | 547 → 568 | 53.44 → 54.50 |
| tasks | 17 | 2 | 0 | 527 → 589 | 43.42 → 43.23 |
| tasks | 42 | 1 | 0 | 530 → 524 | 104.30 → 52.98 |
| lookups | 0 | 0 | 0 | 326 → 427 | 14.66 → 16.15 |
| lookups | 17 | 0 | 0 | 285 → 347 | 103.86 → 108.95 |
| lookups | 42 | 0 | 0 | 285 → 347 | 78.65 → 85.04 |

### When did equal or higher scores cost more?

Each row counts matched comparisons. The final three columns cover only comparisons in which the candidate earned full credit on at least as many prompts as the baseline. A loss can be offset by a gain on another prompt. Limit pairs compare the first 32 tokens with the longer answer on the same three four-value prompts.

| Panel | Comparisons | Equal or higher | More turns | More output tokens | Lost at least one prompt |
| --- | ---: | ---: | ---: | ---: | ---: |
| tasks | 29 | 19 | 0 | 13 | 4 |
| lookups | 29 | 23 | 0 | 16 | 0 |
| limit | 13 | 13 | 0 | 12 | 0 |

## Qwen3-VL 8B

### Six tasks · 32 tokens

BF16 scored 12/18. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq4&cap=32) | 25.78% | 12/18 | 12/18 | 12/18 | 12 | 0 | 6 | 0 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq42&cap=32) | 19.53% | 11/18 | 13/18 | 12/18 | 11 | 2 | 5 | 5 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq3&cap=32) | 19.53% | 11/18 | 11/18 | 11/18 | 11 | 0 | 7 | 1 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq24&cap=32) | 19.53% | 4/18 | 5/18 | 2/18 | 1 | 5 | 12 | 11 |

### Six tasks · longer four-value answers

BF16 scored 15/18. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq4&cap=128) | 25.78% | 14/18 | 15/18 | 14/18 | 14 | 1 | 3 | 1 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq42&cap=128) | 19.53% | 12/18 | 15/18 | 15/18 | 12 | 4 | 2 | 4 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq3&cap=128) | 19.53% | 12/18 | 11/18 | 11/18 | 11 | 1 | 6 | 2 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=tasks&mode=tq24&cap=128) | 19.53% | 5/18 | 5/18 | 2/18 | 1 | 6 | 11 | 11 |

### 24 lookups · numeric scoring

BF16 scored 24/24. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq4) | 25.78% | 24/24 | 24/24 | 24/24 | 24 | 0 | 0 | 0 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq42) | 19.53% | 24/24 | 24/24 | 24/24 | 24 | 0 | 0 | 0 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq3) | 19.53% | 18/24 | 19/24 | 23/24 | 16 | 7 | 1 | 7 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq24) | 19.53% | 0/24 | 0/24 | 0/24 | 0 | 0 | 24 | 0 |

### 24 lookups · strict scoring

BF16 scored 24/24. All cache sizes are relative to the stored BF16 prefix.

| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [4/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq4&grade=strict) | 25.78% | 22/24 | 23/24 | 22/24 | 21 | 3 | 0 | 3 |
| [4/2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq42&grade=strict) | 19.53% | 22/24 | 23/24 | 23/24 | 20 | 4 | 0 | 4 |
| [3/3](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq3&grade=strict) | 19.53% | 18/24 | 19/24 | 22/24 | 15 | 8 | 1 | 8 |
| [2/4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&panel=lookups&mode=tq24&grade=strict) | 19.53% | 0/24 | 0/24 | 0/24 | 0 | 0 | 24 | 0 |

### Mean credit by task

Each BF16 cell averages three prompts. Each K/V cell gives three percentages, ordered by seed 0, 17 and 42. Each percentage averages the same three prompts. RULER uses target coverage. LongBench uses numeric precision.

| Task | BF16 | 4/4 | 4/2 | 3/3 | 2/4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [One hidden number · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_single_1&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 33.3% |
| [Competing keys · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multikey_2&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 66.7% / 100.0% / 100.0% | 66.7% / 66.7% / 66.7% | 0.0% / 0.0% / 0.0% |
| [Four values · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multivalue&cap=32) | 33.3% | 33.3% / 33.3% / 33.3% | 50.0% / 50.0% / 41.7% | 41.7% / 33.3% / 33.3% | 41.7% / 33.3% / 16.7% |
| [Four values · 128](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multivalue&cap=128) | 100.0% | 91.7% / 100.0% / 91.7% | 83.3% / 91.7% / 100.0% | 83.3% / 66.7% / 58.3% | 50.0% / 33.3% / 25.0% |
| [Variable tracking · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=vt&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 53.3% / 66.7% / 13.3% |
| [Paragraph retrieval · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=passage_retrieval_en&cap=32) | 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 100.0% / 100.0% / 100.0% | 33.3% / 33.3% / 33.3% |
| [Distinct paragraphs · 32](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=passage_count&cap=32) | 0.0% | 0.0% / 0.0% / 0.0% | 0.0% / 33.3% / 0.0% | 0.0% / 0.0% / 0.0% | 3.3% / 0.0% / 0.0% |

### Cost and changes from 4/4 to 4/2

The two sides use the same number of turns and prompts. Each gain or loss crosses the full-credit threshold. Elapsed seconds include conversion and answering. Machine load and different sessions make these unsuitable for estimating a speedup.

| Panel | Seed | Gains | Losses | Output tokens | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| tasks | 0 | 0 | 2 | 527 → 416 | 91.53 → 91.46 |
| tasks | 17 | 1 | 1 | 543 → 506 | 100.36 → 102.57 |
| tasks | 42 | 1 | 0 | 481 → 530 | 90.98 → 106.57 |
| lookups | 0 | 0 | 0 | 266 → 416 | 73.39 → 82.78 |
| lookups | 17 | 0 | 0 | 243 → 306 | 34.33 → 36.86 |
| lookups | 42 | 0 | 0 | 396 → 593 | 41.31 → 53.51 |

### When did equal or higher scores cost more?

Each row counts matched comparisons. The final three columns cover only comparisons in which the candidate earned full credit on at least as many prompts as the baseline. A loss can be offset by a gain on another prompt. Limit pairs compare the first 32 tokens with the longer answer on the same three four-value prompts.

| Panel | Comparisons | Equal or higher | More turns | More output tokens | Lost at least one prompt |
| --- | ---: | ---: | ---: | ---: | ---: |
| tasks | 29 | 16 | 0 | 7 | 5 |
| lookups | 29 | 23 | 0 | 16 | 1 |
| limit | 13 | 13 | 0 | 13 | 0 |
