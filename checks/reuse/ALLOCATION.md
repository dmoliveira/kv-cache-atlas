# Same cache budget, different answers

[Interactive grid](https://dmoliveira.github.io/kv-cache-atlas/#allocation) · [Protocol and reproduction](BUDGET.md) · [Answers](../../docs/data/allocation.csv) · [Paired comparisons](../../docs/data/allocation-pairs.csv) · [Attention checks](../../docs/data/attention.csv)

Apple M5 Pro, 64 GiB, text only. Each row uses the same 24 requests on three documents. A–D guided the three position selectors. E–H never did. The formats need no questions up front. The two panels contain different facts, so compare policies on the same column. Each panel has 12 requests. Numeric scoring accepts grouped commas. Strict takes the first uninterrupted run of digits.

Prefix share divides the sum of stored bytes by the matched BF16 sum, counting each document once. K/V denotes bits per key and value coordinate. The final column counts generated tokens across the 24 requests. Setup and answer time include other workloads on the Mac. Timing comparisons here cannot establish speedups.

## Qwen3-VL 4B

60/60 control reruns matched the earlier token IDs. 0 of 408 answers changed grade under the comma rule.

| Policy | Prefix | A–D | E–H | Numeric | Strict | No number | At cap | Tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [BF16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=full) | 100.000% | 12/12 | 12/12 | 24/24 | 24/24 | 0 | 0 | 264 |
| [Affine 4/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=a4) | 28.125% | 12/12 | 12/12 | 24/24 | 24/24 | 0 | 1 | 285 |
| [TQ 4/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq4) | 25.781% | 12/12 | 12/12 | 24/24 | 24/24 | 0 | 3 | 326 |
| [TQ 4/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq43) | 22.656% | 12/12 | 12/12 | 24/24 | 24/24 | 0 | 2 | 303 |
| [TQ 4/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq42) | 19.531% | 12/12 | 12/12 | 24/24 | 24/24 | 0 | 8 | 427 |
| [TQ 3/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq34) | 22.656% | 0/12 | 0/12 | 0/24 | 0/24 | 6 | 6 | 320 |
| [TQ 3/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq3) | 19.531% | 0/12 | 0/12 | 0/24 | 0/24 | 6 | 5 | 300 |
| [TQ 3/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq32) | 16.406% | 0/12 | 0/12 | 0/24 | 0/24 | 11 | 2 | 184 |
| [TQ 2/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq24) | 19.531% | 0/12 | 0/12 | 0/24 | 0/24 | 15 | 4 | 187 |
| [TQ 2/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq23) | 16.406% | 0/12 | 0/12 | 0/24 | 0/24 | 18 | 2 | 116 |
| [TQ 2/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tq2) | 13.281% | 0/12 | 0/12 | 0/24 | 0/24 | 14 | 2 | 158 |
| [pool-4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=pool-4) | 24.992% | 7/12 | 0/12 | 7/24 | 7/24 | 3 | 14 | 558 |
| [reserve-4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=reserve-4) | 24.992% | 11/12 | 0/12 | 11/24 | 11/24 | 2 | 10 | 474 |
| [tile-4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tile-4) | 24.992% | 12/12 | 3/12 | 15/24 | 15/24 | 6 | 12 | 516 |
| [pool-16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=pool-16) | 6.243% | 1/12 | 0/12 | 1/24 | 1/24 | 9 | 16 | 599 |
| [reserve-16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=reserve-16) | 6.243% | 7/12 | 0/12 | 7/24 | 7/24 | 8 | 12 | 516 |
| [tile-16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl4&mode=tile-16) | 6.243% | 12/12 | 0/12 | 12/24 | 12/24 | 0 | 14 | 558 |

### Equal storage, paired changes

A gain is a miss that became correct on the same prompt. A loss is the reverse. Each document contributes eight prompts. The three signed changes show the net gain on each document. Dropping one reports the smallest and largest net gains after removing each document in turn, out of 16 remaining prompts. Seconds include selection or conversion once per document plus all 24 answers, excluding prefill. Each side uses 24 turns. See the pairs CSV for the full comparison set.

| From | To | Gains | Losses | By document | Dropping one | Output tokens | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TQ 3/3 | TQ 4/2 | 24 | 0 | +8 / +8 / +8 | +16 | 300 → 427 | 15.28 → 16.15 |
| TQ 3/3 | TQ 2/4 | 0 | 0 | +0 / +0 / +0 | +0 | 300 → 187 | 15.28 → 11.39 |
| TQ 2/4 | TQ 4/2 | 24 | 0 | +8 / +8 / +8 | +16 | 187 → 427 | 11.39 → 16.15 |
| pool-4 | reserve-4 | 4 | 0 | +1 / +1 / +2 | +2 to +3 | 558 → 474 | 22.58 → 27.50 |
| pool-4 | tile-4 | 8 | 0 | +3 / +1 / +4 | +4 to +7 | 558 → 516 | 22.58 → 28.60 |
| pool-16 | reserve-16 | 6 | 0 | +2 / +3 / +1 | +3 to +5 | 599 → 516 | 8.60 → 8.38 |
| pool-16 | tile-16 | 11 | 0 | +3 / +4 / +4 | +7 to +8 | 599 → 558 | 8.60 → 8.74 |
| reserve-4 | tile-4 | 4 | 0 | +2 / +0 / +2 | +2 to +4 | 474 → 516 | 27.50 → 28.60 |
| reserve-16 | tile-16 | 5 | 0 | +1 / +1 / +3 | +2 to +4 | 516 → 558 | 8.38 → 8.74 |
| TQ 3/4 | TQ 4/3 | 24 | 0 | +8 / +8 / +8 | +16 | 320 → 303 | 81.11 → 83.11 |
| TQ 2/3 | TQ 3/2 | 0 | 0 | +0 / +0 / +0 | +0 | 116 → 184 | 47.11 → 44.50 |

### Did the seven digits stay together?

Mean layer–head pairs out of 288 keeping all seven digit positions. Shuffled is the exact expected count if the same budget were filled in uniformly random order, with the same protected ends. Each selector uses its own unit, individual positions or blocks. The shuffled control predicts storage only. No answers were generated from it.

| Rule | Seen | Shuffled | Held out | Shuffled |
| --- | ---: | ---: | ---: | ---: |
| pool-4 | 23.58 | 0.02 | 5.92 | 0.02 |
| reserve-4 | 38.92 | 0.02 | 5.67 | 0.02 |
| tile-4 | 110.42 | 48.62 | 60.92 | 44.15 |
| pool-16 | 5.00 | <0.01 | 0.17 | <0.01 |
| reserve-16 | 14.83 | <0.01 | 0.25 | <0.01 |
| tile-16 | 51.50 | 10.20 | 4.75 | 8.82 |

### Attention output on fixed inputs

Each cell gives the median relative L2 error across 24 samples per bit pair. The first four errors use BF16 attention as their reference. The last two compare native packed decode with explicit unpacking of both arrays. The final column reports the largest such difference. These values measure a single attention output before projection.

| K/V | Keys only | Values only | Both unpacked | Native | Native vs unpacked | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TQ 4/4 | 18.659% | 7.589% | 20.256% | 20.491% | 0.650% | 1.443% |
| TQ 4/3 | 18.659% | 14.455% | 23.577% | 23.590% | 0.647% | 1.409% |
| TQ 4/2 | 18.659% | 27.424% | 32.692% | 32.728% | 0.640% | 1.571% |
| TQ 3/4 | 36.622% | 7.589% | 37.376% | 37.340% | 0.624% | 0.935% |
| TQ 3/3 | 36.622% | 14.455% | 38.740% | 38.612% | 0.641% | 0.903% |
| TQ 3/2 | 36.622% | 27.424% | 43.584% | 43.574% | 0.651% | 0.914% |
| TQ 2/4 | 63.983% | 7.589% | 63.738% | 63.614% | 0.665% | 1.971% |
| TQ 2/3 | 63.983% | 14.455% | 64.315% | 64.206% | 0.661% | 1.963% |
| TQ 2/2 | 63.983% | 27.424% | 64.951% | 64.852% | 0.673% | 2.012% |

Over all 216 replays, the native versus unpacked median was 0.643% and the largest difference was 2.012%. The same 24 fixed inputs occur under all nine bit pairs.

## Qwen3-VL 8B

60/60 control reruns matched the earlier token IDs. 9 of 408 answers changed grade under the comma rule.

| Policy | Prefix | A–D | E–H | Numeric | Strict | No number | At cap | Tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [BF16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=full) | 100.000% | 12/12 | 12/12 | 24/24 | 24/24 | 0 | 0 | 240 |
| [Affine 4/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=a4) | 28.125% | 12/12 | 12/12 | 24/24 | 22/24 | 0 | 2 | 284 |
| [TQ 4/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq4) | 25.781% | 12/12 | 12/12 | 24/24 | 22/24 | 0 | 1 | 266 |
| [TQ 4/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq43) | 22.656% | 12/12 | 12/12 | 24/24 | 21/24 | 0 | 4 | 330 |
| [TQ 4/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq42) | 19.531% | 12/12 | 12/12 | 24/24 | 22/24 | 0 | 8 | 416 |
| [TQ 3/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq34) | 22.656% | 7/12 | 10/12 | 17/24 | 17/24 | 4 | 21 | 702 |
| [TQ 3/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq3) | 19.531% | 8/12 | 10/12 | 18/24 | 18/24 | 4 | 21 | 702 |
| [TQ 3/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq32) | 16.406% | 5/12 | 9/12 | 14/24 | 14/24 | 6 | 19 | 658 |
| [TQ 2/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq24) | 19.531% | 0/12 | 0/12 | 0/24 | 0/24 | 2 | 4 | 354 |
| [TQ 2/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq23) | 16.406% | 0/12 | 0/12 | 0/24 | 0/24 | 1 | 9 | 422 |
| [TQ 2/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq2) | 13.281% | 0/12 | 0/12 | 0/24 | 0/24 | 0 | 3 | 343 |
| [pool-4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=pool-4) | 24.992% | 8/12 | 0/12 | 8/24 | 8/24 | 6 | 24 | 768 |
| [reserve-4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=reserve-4) | 24.992% | 10/12 | 0/12 | 10/24 | 10/24 | 5 | 23 | 746 |
| [tile-4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tile-4) | 24.992% | 12/12 | 1/12 | 13/24 | 13/24 | 9 | 14 | 550 |
| [pool-16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=pool-16) | 6.243% | 4/12 | 0/12 | 4/24 | 4/24 | 3 | 24 | 768 |
| [reserve-16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=reserve-16) | 6.243% | 7/12 | 0/12 | 7/24 | 7/24 | 3 | 24 | 768 |
| [tile-16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tile-16) | 6.243% | 10/12 | 0/12 | 10/24 | 10/24 | 0 | 20 | 680 |

### Equal storage, paired changes

A gain is a miss that became correct on the same prompt. A loss is the reverse. Each document contributes eight prompts. The three signed changes show the net gain on each document. Dropping one reports the smallest and largest net gains after removing each document in turn, out of 16 remaining prompts. Seconds include selection or conversion once per document plus all 24 answers, excluding prefill. Each side uses 24 turns. See the pairs CSV for the full comparison set.

| From | To | Gains | Losses | By document | Dropping one | Output tokens | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TQ 3/3 | TQ 4/2 | 6 | 0 | +2 / +3 / +1 | +3 to +5 | 702 → 416 | 135.55 → 82.78 |
| TQ 3/3 | TQ 2/4 | 0 | 18 | -6 / -5 / -7 | -13 to -11 | 702 → 354 | 135.55 → 85.12 |
| TQ 2/4 | TQ 4/2 | 24 | 0 | +8 / +8 / +8 | +16 | 354 → 416 | 85.12 → 82.78 |
| pool-4 | reserve-4 | 2 | 0 | +0 / +1 / +1 | +1 to +2 | 768 → 746 | 95.18 → 91.64 |
| pool-4 | tile-4 | 5 | 0 | +1 / +2 / +2 | +3 to +4 | 768 → 550 | 95.18 → 76.01 |
| pool-16 | reserve-16 | 3 | 0 | +2 / +1 / +0 | +1 to +3 | 768 → 768 | 107.56 → 72.91 |
| pool-16 | tile-16 | 7 | 1 | +3 / +2 / +1 | +3 to +5 | 768 → 680 | 107.56 → 86.96 |
| reserve-4 | tile-4 | 3 | 0 | +1 / +1 / +1 | +2 | 746 → 550 | 91.64 → 76.01 |
| reserve-16 | tile-16 | 5 | 2 | +1 / +1 / +1 | +2 | 768 → 680 | 72.91 → 86.96 |
| TQ 3/4 | TQ 4/3 | 7 | 0 | +1 / +4 / +2 | +3 to +6 | 702 → 330 | 66.77 → 35.30 |
| TQ 2/3 | TQ 3/2 | 14 | 0 | +4 / +5 / +5 | +9 to +10 | 422 → 658 | 52.14 → 63.81 |

### Did the seven digits stay together?

Mean layer–head pairs out of 288 keeping all seven digit positions. Shuffled is the exact expected count if the same budget were filled in uniformly random order, with the same protected ends. Each selector uses its own unit, individual positions or blocks. The shuffled control predicts storage only. No answers were generated from it.

| Rule | Seen | Shuffled | Held out | Shuffled |
| --- | ---: | ---: | ---: | ---: |
| pool-4 | 21.17 | 0.02 | 5.25 | 0.02 |
| reserve-4 | 36.58 | 0.02 | 4.75 | 0.02 |
| tile-4 | 113.58 | 48.62 | 49.08 | 44.15 |
| pool-16 | 3.83 | <0.01 | 0.33 | <0.01 |
| reserve-16 | 14.25 | <0.01 | 0.33 | <0.01 |
| tile-16 | 53.00 | 10.20 | 5.42 | 8.82 |

### Attention output on fixed inputs

Each cell gives the median relative L2 error across 24 samples per bit pair. The first four errors use BF16 attention as their reference. The last two compare native packed decode with explicit unpacking of both arrays. The final column reports the largest such difference. These values measure a single attention output before projection.

| K/V | Keys only | Values only | Both unpacked | Native | Native vs unpacked | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TQ 4/4 | 16.579% | 6.620% | 18.044% | 18.004% | 0.566% | 0.648% |
| TQ 4/3 | 16.579% | 12.780% | 20.476% | 20.438% | 0.562% | 0.664% |
| TQ 4/2 | 16.579% | 25.214% | 29.288% | 29.297% | 0.569% | 0.667% |
| TQ 3/4 | 32.458% | 6.620% | 32.921% | 32.854% | 0.523% | 1.135% |
| TQ 3/3 | 32.458% | 12.780% | 34.451% | 34.382% | 0.526% | 1.137% |
| TQ 3/2 | 32.458% | 25.214% | 39.994% | 39.900% | 0.551% | 1.194% |
| TQ 2/4 | 57.347% | 6.620% | 57.452% | 57.458% | 0.575% | 1.319% |
| TQ 2/3 | 57.347% | 12.780% | 57.657% | 57.662% | 0.569% | 1.353% |
| TQ 2/2 | 57.347% | 25.214% | 59.333% | 59.349% | 0.587% | 1.378% |

Over all 216 replays, the native versus unpacked median was 0.562% and the largest difference was 1.378%. The same 24 fixed inputs occur under all nine bit pairs.
