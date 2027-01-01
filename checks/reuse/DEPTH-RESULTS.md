# Where four-bit keys help

[Interactive results](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [Protocol](DEPTH.md) · [Every answer](../../docs/data/depth.csv) · [Matched comparisons](../../docs/data/depth-pairs.csv)

Sixteen policies on six documents with eight questions each, using two Qwen3-VL checkpoints. Each row in the tables below uses the same questions as its reference. Scores count correct first numbers out of 24.

We chose a placement for each model and budget using only the original 24 lookups. Ties favor fewer generated tokens and then the fixed schedule order. We applied that choice to 24 questions from three other documents.

The 84 B layouts have the same stored prefix size as uniform K3/V2. The 92 B layouts use 8% less than uniform K4/V2. All compressed layouts use two-bit values and sign seed 0. Storage is the mean for a single KV head at one position across 36 layers.

## Choices carried to new documents

| Checkpoint | Bytes | Placement | Original | New | Reference on new | Gained | Lost | Output tokens, reference → chosen |
| --- | ---: | --- | ---: | ---: | --- | ---: | ---: | ---: |
| Qwen3-VL 4B | 84 | [First half](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=84) | 20 | 20 | K3 / V2 · 0 | 20 | 0 | 130 → 446 |
| Qwen3-VL 4B | 92 | [First half](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=92) | 23 | 24 | K4 / V2 · 24 | 0 | 0 | 368 → 343 |
| Qwen3-VL 8B | 84 | [First half](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84) | 22 | 23 | K3 / V2 · 17 | 7 | 1 | 680 → 453 |
| Qwen3-VL 8B | 92 | [First half](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92) | 24 | 24 | K4 / V2 · 24 | 0 | 0 | 350 → 570 |

Gains and losses count individual questions that changed grade relative to the uniform reference. A tie in the total can conceal a different set of correct answers. The additional placements below are exploratory on the new documents.

## Qwen3-VL 4B

A star marks the choice made on the original documents. Strict scoring stops at the first interruption in the digit string. Finished counts numeric hits with a stop token before the 32-token limit. Each cell gives the original and new totals in that order.

| Layout | B/head | Correct | Strict | Finished | At limit | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BF16 | 512 | 24 / 24 | 24 / 24 | 24 / 24 | 0 / 0 | 264 / 264 |
| K2 / V2 | 68 | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 2 | 158 / 92 |
| K3 / V2 | 84 | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 1 | 184 / 130 |
| K4 / V2 | 100 | 24 / 24 | 24 / 24 | 16 / 19 | 8 / 5 | 427 / 368 |
| First half · K2 + K4 ★ | 84 | 20 / 20 | 20 / 20 | 8 / 14 | 14 / 8 | 530 / 446 |
| Last half · K2 + K4 | 84 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 4 | 126 / 166 |
| Middle · K2 + K4 | 84 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 8 | 73 / 289 |
| Both ends · K2 + K4 | 84 | 9 / 16 | 9 / 16 | 8 / 15 | 5 / 3 | 342 / 312 |
| Even layers · K2 + K4 | 84 | 1 / 3 | 1 / 3 | 0 / 2 | 12 / 11 | 485 / 484 |
| Odd layers · K2 + K4 | 84 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 | 215 / 267 |
| First half · K3 + K4 ★ | 92 | 23 / 24 | 23 / 24 | 18 / 20 | 5 / 4 | 359 / 343 |
| Last half · K3 + K4 | 92 | 1 / 0 | 1 / 0 | 1 / 0 | 6 / 1 | 290 / 120 |
| Middle · K3 + K4 | 92 | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 0 | 209 / 101 |
| Both ends · K3 + K4 | 92 | 21 / 22 | 21 / 22 | 13 / 17 | 9 / 7 | 448 / 409 |
| Even layers · K3 + K4 | 92 | 20 / 22 | 20 / 22 | 10 / 10 | 14 / 13 | 551 / 532 |
| Odd layers · K3 + K4 | 92 | 1 / 0 | 1 / 0 | 1 / 0 | 9 / 1 | 374 / 119 |

## Qwen3-VL 8B

A star marks the choice made on the original documents. Strict scoring stops at the first interruption in the digit string. Finished counts numeric hits with a stop token before the 32-token limit. Each cell gives the original and new totals in that order.

| Layout | B/head | Correct | Strict | Finished | At limit | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BF16 | 512 | 24 / 24 | 24 / 24 | 24 / 24 | 0 / 0 | 240 / 240 |
| K2 / V2 | 68 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 | 343 / 305 |
| K3 / V2 | 84 | 14 / 17 | 14 / 17 | 3 / 3 | 19 / 20 | 658 / 680 |
| K4 / V2 | 100 | 24 / 24 | 22 / 23 | 16 / 19 | 8 / 5 | 416 / 350 |
| First half · K2 + K4 ★ | 84 | 22 / 23 | 22 / 23 | 13 / 14 | 10 / 9 | 461 / 453 |
| Last half · K2 + K4 | 84 | 3 / 1 | 3 / 1 | 2 / 1 | 6 / 6 | 397 / 379 |
| Middle · K2 + K4 | 84 | 18 / 10 | 18 / 10 | 6 / 4 | 17 / 16 | 632 / 593 |
| Both ends · K2 + K4 | 84 | 15 / 14 | 15 / 14 | 8 / 7 | 11 / 11 | 482 / 484 |
| Even layers · K2 + K4 | 84 | 7 / 6 | 7 / 6 | 3 / 3 | 10 / 6 | 467 / 388 |
| Odd layers · K2 + K4 | 84 | 22 / 20 | 22 / 20 | 12 / 9 | 12 / 15 | 502 / 566 |
| First half · K3 + K4 ★ | 92 | 24 / 24 | 22 / 23 | 13 / 9 | 11 / 15 | 484 / 570 |
| Last half · K3 + K4 | 92 | 14 / 21 | 14 / 21 | 7 / 5 | 15 / 18 | 570 / 636 |
| Middle · K3 + K4 | 92 | 22 / 23 | 22 / 23 | 8 / 6 | 16 / 18 | 592 / 636 |
| Both ends · K3 + K4 | 92 | 24 / 24 | 24 / 22 | 11 / 8 | 13 / 16 | 526 / 594 |
| Even layers · K3 + K4 | 92 | 24 / 24 | 24 / 24 | 3 / 1 | 21 / 23 | 702 / 746 |
| Odd layers · K3 + K4 | 92 | 22 / 23 | 22 / 23 | 9 / 10 | 15 / 14 | 570 / 548 |

At 84 B, 2 layouts tied at 22/24 on the original set. The output token counts were First half 461, Odd layers 502. The tie rule selected First half.

At 92 B, 3 layouts tied at 24/24 on the original set. The output token counts were First half 484, Both ends 526, Even layers 702. The tie rule selected First half.

## Repeats and cost

Of 1,536 fresh generations, 192 repeat an earlier [uniform control](ALLOCATION.md). Token sequences agreed on 192 repeats.

Each of the 96 matched comparisons covers 24 prompts per side, one turn each. Of the 58 candidates with equal or higher numeric accuracy, 0 required more turns and 39 emitted more tokens. These comparisons overlap.

Of the 96 candidates, 48 lost at least one correct answer. This includes 10 candidates with equal or better total accuracy. See the [efficiency audit](DEPTH.md#efficiency-audit) for the per-prompt checks.

The cost data include conversion amortized over eight questions and exclude shared prefill. Other work was active on the Mac. These times document the run and should not be used to rank speed.

This small experiment uses text-only lookups, fixed layouts and a single sign seed. It does not reproduce the published allocation algorithms. Check [seed sensitivity](../transfer/SEEDS-RESULTS.md) before generalizing.
