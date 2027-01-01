# Four independent questions per cache

[Inspect every pairing](https://dmoliveira.github.io/kv-cache-atlas/#reuse) · [Protocol](README.md) · [Download CSV](../../docs/data/reuse.csv)

Three documents per checkpoint, four questions each. Both rules use the first number. Numeric accepts correctly grouped commas. Strict takes the first uninterrupted run of digits, as recorded during generation. Two 8B affine answers change grade because of commas. Each question guides one selection, then all four questions use separate branches of that same cache. A diagonal success means the guiding question was answered. The other three cells test reuse. Each requested answer occurs three times in the off-diagonal rate.

The all-four rule knows the full set of questions before compression. The document tail and both quantizers need no questions. Storage is the sum of prefix bytes relative to matched full KV. The head count averages complete seven-digit spans over the 288 layer and KV-head combinations per selected cache. Capped counts responses reaching the 32-token limit. The last column sums generated tokens for each row. The different-question row covers three times as many answers.

## Qwen3-VL 4B

| Selection | Retained | Prefix bytes | Numeric | Strict | Full spans / 288 | Capped | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full KV | 100% | 100.000% | 12/12 | 12/12 | — | 0 | 132 |
| Affine 4-bit | 100% | 28.125% | 12/12 | 12/12 | — | 1 | 152 |
| TurboQuant 4-bit | 100% | 25.781% | 12/12 | 12/12 | — | 1 | 153 |
| Document tail | 25% | 24.992% | 3/12 | 3/12 | 49.7 | 10 | 342 |
| All four known | 25% | 24.992% | 7/12 | 7/12 | 23.6 | 4 | 216 |
| Own question | 25% | 24.992% | 11/12 | 11/12 | 51.0 | 0 | 132 |
| Different question | 25% | 24.992% | 0/36 | 0/36 | 4.0 | 30 | 1026 |
| Document tail | 6.25% | 6.243% | 0/12 | 0/12 | 8.7 | 12 | 384 |
| All four known | 6.25% | 6.243% | 1/12 | 1/12 | 5.0 | 5 | 236 |
| Own question | 6.25% | 6.243% | 10/12 | 10/12 | 20.7 | 2 | 174 |
| Different question | 6.25% | 6.243% | 0/36 | 0/36 | 0.1 | 34 | 1110 |

### Correct answers per cell

Both grading rules agree on these single-question caches. Every cell contains three attempts, one for each document. A is the published key. B, C and D are queries near 15%, 50% and 85% of the text.

| Retained | Selected with | Asked A | Asked B | Asked C | Asked D |
| --- | --- | ---: | ---: | ---: | ---: |
| 25% | A | 3/3 | 0/3 | 0/3 | 0/3 |
| 25% | B | 0/3 | 3/3 | 0/3 | 0/3 |
| 25% | C | 0/3 | 0/3 | 2/3 | 0/3 |
| 25% | D | 0/3 | 0/3 | 0/3 | 3/3 |
| 6.25% | A | 3/3 | 0/3 | 0/3 | 0/3 |
| 6.25% | B | 0/3 | 2/3 | 0/3 | 0/3 |
| 6.25% | C | 0/3 | 0/3 | 2/3 | 0/3 |
| 6.25% | D | 0/3 | 0/3 | 0/3 | 3/3 |

## Qwen3-VL 8B

| Selection | Retained | Prefix bytes | Numeric | Strict | Full spans / 288 | Capped | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full KV | 100% | 100.000% | 12/12 | 12/12 | — | 0 | 120 |
| Affine 4-bit | 100% | 28.125% | 12/12 | 10/12 | — | 2 | 164 |
| TurboQuant 4-bit | 100% | 25.781% | 12/12 | 12/12 | — | 1 | 142 |
| Document tail | 25% | 24.992% | 1/12 | 1/12 | 40.6 | 12 | 384 |
| All four known | 25% | 24.992% | 8/12 | 8/12 | 21.2 | 12 | 384 |
| Own question | 25% | 24.992% | 11/12 | 11/12 | 46.8 | 11 | 362 |
| Different question | 25% | 24.992% | 0/36 | 0/36 | 2.9 | 35 | 1130 |
| Document tail | 6.25% | 6.243% | 0/12 | 0/12 | 6.1 | 12 | 384 |
| All four known | 6.25% | 6.243% | 4/12 | 4/12 | 3.8 | 12 | 384 |
| Own question | 6.25% | 6.243% | 9/12 | 9/12 | 19.8 | 12 | 384 |
| Different question | 6.25% | 6.243% | 0/36 | 0/36 | 0.1 | 35 | 1130 |

### Correct answers per cell

Both grading rules agree on these single-question caches. Every cell contains three attempts, one for each document. A is the published key. B, C and D are queries near 15%, 50% and 85% of the text.

| Retained | Selected with | Asked A | Asked B | Asked C | Asked D |
| --- | --- | ---: | ---: | ---: | ---: |
| 25% | A | 3/3 | 0/3 | 0/3 | 0/3 |
| 25% | B | 0/3 | 3/3 | 0/3 | 0/3 |
| 25% | C | 0/3 | 0/3 | 2/3 | 0/3 |
| 25% | D | 0/3 | 0/3 | 0/3 | 3/3 |
| 6.25% | A | 2/3 | 0/3 | 0/3 | 0/3 |
| 6.25% | B | 0/3 | 3/3 | 0/3 | 0/3 |
| 6.25% | C | 0/3 | 0/3 | 1/3 | 0/3 |
| 6.25% | D | 0/3 | 0/3 | 0/3 | 3/3 |
