# What if only some questions are known?

[Explore the answers](https://dmoliveira.github.io/kv-cache-atlas/#guides) · [Protocol](README.md) · [840 rows](../../docs/data/guides.csv) · [Original study](RESULTS.md)

Each model sees three documents and four independent questions per document. We keep the prefix budget fixed while varying which questions guide selection. Six pairs and four triples add 480 generations to the original 360. Every subset gets its own ranking. The zero-question row uses the last 32 document queries. A dash means no eligible answers. These are repeated observations of twelve prompts per model. Numeric grading accepts grouped commas.

## Qwen3-VL 4B

| Retained | Known at selection | In selection | Held out | Combined |
| --- | ---: | ---: | ---: | ---: |
| 25% | 0 | — | 3/12 | 3/12 |
| 25% | 1 | 11/12 | 0/36 | 11/48 |
| 25% | 2 | 33/36 | 0/36 | 33/72 |
| 25% | 3 | 27/36 | 0/12 | 27/48 |
| 25% | 4 | 7/12 | — | 7/12 |
| 6.25% | 0 | — | 0/12 | 0/12 |
| 6.25% | 1 | 10/12 | 0/36 | 10/48 |
| 6.25% | 2 | 12/36 | 0/36 | 12/72 |
| 6.25% | 3 | 4/36 | 0/12 | 4/48 |
| 6.25% | 4 | 1/12 | — | 1/12 |

### What changes when one more question guides selection?

Every row compares two measured rankings for the same document. Each possible addition counts once per starting set and document. A gain flips a miss to a hit. A loss flips a hit to a miss. Unchanged answers stay in the denominator.

| Retained | Known before → after | Added question, gains / losses / total | Earlier questions, gains / losses / total |
| --- | --- | ---: | ---: |
| 25% | 1 → 2 | 33 / 0 / 36 | 0 / 0 / 36 |
| 25% | 2 → 3 | 27 / 0 / 36 | 0 / 12 / 72 |
| 25% | 3 → 4 | 7 / 0 / 12 | 0 / 6 / 36 |
| 6.25% | 1 → 2 | 12 / 0 / 36 | 0 / 18 / 36 |
| 6.25% | 2 → 3 | 4 / 0 / 36 | 2 / 18 / 72 |
| 6.25% | 3 → 4 | 1 / 0 / 12 | 3 / 4 / 36 |

### One shared cache or four dedicated caches?

The reference keeps one quarter of the positions per head. Routing gives each question its own sixteenth and uses only that cache. Both require advance knowledge of all four questions. Count each stored prefix once per document, including duplicated positions across separate caches. Rounding down causes a small byte difference. This is a storage calculation from independent branches. It excludes probes, construction, suffixes and peak memory. Each answer took one generation turn.

| Layout | Caches per document | Prefix bytes vs full | Correct | Gains vs shared | Losses vs shared | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All four known | 1 | 24.992% | 7/12 | 0 | 0 | 216 |
| Four dedicated caches | 4 | 24.971% | 10/12 | 3 | 0 | 174 |
| TurboQuant 4-bit | 1 | 25.781% | 12/12 | 5 | 0 | 153 |
| Affine 4-bit | 1 | 28.125% | 12/12 | 5 | 0 | 152 |
| Full | 1 | 100.000% | 12/12 | 5 | 0 | 132 |

## Qwen3-VL 8B

| Retained | Known at selection | In selection | Held out | Combined |
| --- | ---: | ---: | ---: | ---: |
| 25% | 0 | — | 1/12 | 1/12 |
| 25% | 1 | 11/12 | 0/36 | 11/48 |
| 25% | 2 | 30/36 | 0/36 | 30/72 |
| 25% | 3 | 27/36 | 0/12 | 27/48 |
| 25% | 4 | 8/12 | — | 8/12 |
| 6.25% | 0 | — | 0/12 | 0/12 |
| 6.25% | 1 | 9/12 | 0/36 | 9/48 |
| 6.25% | 2 | 15/36 | 0/36 | 15/72 |
| 6.25% | 3 | 14/36 | 0/12 | 14/48 |
| 6.25% | 4 | 4/12 | — | 4/12 |

### What changes when one more question guides selection?

Every row compares two measured rankings for the same document. Each possible addition counts once per starting set and document. A gain flips a miss to a hit. A loss flips a hit to a miss. Unchanged answers stay in the denominator.

| Retained | Known before → after | Added question, gains / losses / total | Earlier questions, gains / losses / total |
| --- | --- | ---: | ---: |
| 25% | 1 → 2 | 30 / 0 / 36 | 0 / 3 / 36 |
| 25% | 2 → 3 | 27 / 0 / 36 | 0 / 6 / 72 |
| 25% | 3 → 4 | 8 / 0 / 12 | 3 / 6 / 36 |
| 6.25% | 1 → 2 | 15 / 0 / 36 | 0 / 12 / 36 |
| 6.25% | 2 → 3 | 14 / 0 / 36 | 6 / 8 / 72 |
| 6.25% | 3 → 4 | 4 / 0 / 12 | 1 / 3 / 36 |

### One shared cache or four dedicated caches?

The reference keeps one quarter of the positions per head. Routing gives each question its own sixteenth and uses only that cache. Both require advance knowledge of all four questions. Count each stored prefix once per document, including duplicated positions across separate caches. Rounding down causes a small byte difference. This is a storage calculation from independent branches. It excludes probes, construction, suffixes and peak memory. Each answer took one generation turn.

| Layout | Caches per document | Prefix bytes vs full | Correct | Gains vs shared | Losses vs shared | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All four known | 1 | 24.992% | 8/12 | 0 | 0 | 384 |
| Four dedicated caches | 4 | 24.971% | 9/12 | 2 | 1 | 384 |
| TurboQuant 4-bit | 1 | 25.781% | 12/12 | 4 | 0 | 142 |
| Affine 4-bit | 1 | 28.125% | 12/12 | 4 | 0 | 164 |
| Full | 1 | 100.000% | 12/12 | 4 | 0 | 120 |
