<p align="center">
  <a href="https://dmoliveira.github.io/kv-cache-atlas/">
    <img src="docs/assets/banner.png" width="100%" alt="KV Cache Atlas — a field guide to how language models store, compress and reuse context">
  </a>
</p>

<p align="center">
  <a href="https://dmoliveira.github.io/kv-cache-atlas/"><img alt="Explore the atlas on GitHub Pages" src="docs/assets/badge-pages.svg"></a>
  <a href="https://github.com/dmoliveira/kv-cache-atlas/releases/tag/v1.18.0"><img alt="Release v1.18.0" src="docs/assets/badge-release.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#timeline?kind=Technique"><img alt="235 techniques" src="docs/assets/badge-techniques.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#engines"><img alt="429 reviewed technique and project pairs" src="docs/assets/badge-matrix.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#papers"><img alt="1,192 indexed papers" src="docs/assets/badge-papers.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#depth"><img alt="1,536 answers across 36 layers" src="docs/assets/badge-depth.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#seeds"><img alt="804 generations with three TurboQuant seeds and BF16 controls" src="docs/assets/badge-seeds.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#allocation"><img alt="816 answers across 17 KV policies" src="docs/assets/badge-allocation.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#guides"><img alt="840 answers on shared documents" src="docs/assets/badge-reuse.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#visibility"><img alt="210 question visibility runs" src="docs/assets/badge-visibility.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#tasks"><img alt="252 answers on RULER and LongBench samples" src="docs/assets/badge-tasks.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#long"><img alt="252 pairs at 8K to 64K" src="docs/assets/badge-long.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#mac"><img alt="360 M5 Pro cache measurements" src="docs/assets/badge-checks.svg"></a>
</p>

<p align="center">
  <strong><a href="https://dmoliveira.github.io/kv-cache-atlas/">🌐 Open the atlas</a></strong>
  &nbsp; · &nbsp; <a href="https://dmoliveira.github.io/kv-cache-atlas/#engines">🧩 Inference matrix</a>
  &nbsp; · &nbsp; <a href="https://dmoliveira.github.io/kv-cache-atlas/#compare">⚖️ Compare</a>
  &nbsp; · &nbsp; <a href="https://dmoliveira.github.io/kv-cache-atlas/#results">📊 Results</a>
  &nbsp; · &nbsp; <a href="https://dmoliveira.github.io/kv-cache-atlas/#lab">🧪 Memory lab</a>
  &nbsp; · &nbsp; <a href="research/README.md">📚 Read on GitHub</a>
  &nbsp; · &nbsp; <a href="https://github.com/dmoliveira/kv-cache-atlas/releases/latest">📦 Offline edition</a>
</p>

# KV Cache Atlas

A language model saves keys and values from earlier tokens so it can continue a conversation without recomputing the whole prompt. At long contexts, those saved states can consume more memory than the model weights.

**Which technique saves memory for your workload, which model did its authors test, and where can you run it?** Follow the evidence from a paper to an implementation, inspect the checkpoint, then estimate the memory cost at your own context length.

## 🧭 Choose a starting point

| Question | Explore |
| --- | --- |
| How often does a longer answer help? | [32 vs 128 tokens](https://dmoliveira.github.io/kv-cache-atlas/#extended) · [Matched data](docs/data/extended.csv) |
| Does compression change document answers? | [Compare 108 answers](https://dmoliveira.github.io/kv-cache-atlas/#qa) · [Protocol and engine compatibility](checks/reuse/QA.md) |
| Does stopping after the first number save time? | [324 fresh generations and 162 paired timings](https://dmoliveira.github.io/kv-cache-atlas/#live) |
| Can I move bits across layers at the same size? | [Six layouts and four controls](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [Require the model to finish](https://dmoliveira.github.io/kv-cache-atlas/#depth?grade=finished) · [Audit the results](checks/reuse/DEPTH-RESULTS.md) |
| Does mixed precision help at a fixed budget? | [Compare MultiAlloc with PM-KVQ](https://dmoliveira.github.io/kv-cache-atlas/#results?study=multialloc&base=2) · [Compare KVmix with random placement](https://dmoliveira.github.io/kv-cache-atlas/#results?study=kvmix&base=2) |
| Which AsymKV paper do I need? | [2024 layer precision and 2025 local merging side by side](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=asymbits&b=asymmerge&c=none) |
| Does changing only the quantizer seed matter? | [Six tasks](https://dmoliveira.github.io/kv-cache-atlas/#seeds) · [24 lookups](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups) · [Per-task scores](checks/transfer/SEEDS-RESULTS.md) |
| Where should I spend the bits on a 64 GiB Mac? | [Nine TurboQuant layouts](https://dmoliveira.github.io/kv-cache-atlas/#allocation) · [Compare 8B with 4B](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8) · [All 17 policies](checks/reuse/ALLOCATION.md) |
| What changes if I keep blocks of 16 tokens? | [Inspect every gain and loss](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=tile-16&base=pool-16&asked=0) · [Shuffled control](checks/reuse/BUDGET.md#shuffled-control) |
| How many questions should guide a cache? | [Try all 16 sets](https://dmoliveira.github.io/kv-cache-atlas/#guides) · [840 observations](docs/data/guides.csv) · [Shared vs dedicated caches](checks/reuse/GUIDES.md) |
| What if the next question asks for a different fact? | [Explore the answer grid](https://dmoliveira.github.io/kv-cache-atlas/#reuse) · [Compare scoring rules](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&source=a4&index=2&asked=2&grade=strict) |
| What if the cache is built before the question arrives? | [Inspect retained positions](https://dmoliveira.github.io/kv-cache-atlas/#visibility) · [Find answers that changed](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&ref=other) · [Compare against TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#visibility?budget=4&ref=tq4) |
| Which answers survive compression? | [Compare six policies on 4B and 8B](https://dmoliveira.github.io/kv-cache-atlas/#tasks) · [See what changes at 128 output tokens](https://dmoliveira.github.io/kv-cache-atlas/#tasks?mode=tq4&cap=128) · [Raw observations](checks/transfer/runs/) |
| What changes as a prompt grows? | [8K–64K results on llama.cpp and MLX](https://dmoliveira.github.io/kv-cache-atlas/#long) · [Read the matched answers](docs/data/long-cases.csv) |
| How well did three models retrieve details? | [M5 Pro results](https://dmoliveira.github.io/kv-cache-atlas/#mac) · [All 30 settings on GitHub](checks/RESULTS.md) · [Download 360 measurements](docs/data/mac.csv) |
| Which files can I try? | [115 revisions from 113 repositories](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints) · [Trained checkpoints](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints?role=Trained+checkpoint) · [Independent experiments](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints?role=Independent+experiment) |
| What do the numbers show? | [67 published comparisons](https://dmoliveira.github.io/kv-cache-atlas/#results) · [20 layer checks](https://dmoliveira.github.io/kv-cache-atlas/#measurements) · [All 308 findings](https://dmoliveira.github.io/kv-cache-atlas/#findings) |
| What changed between 2017 and 2026? | [308 chronological entries](https://dmoliveira.github.io/kv-cache-atlas/#timeline) · [24 essential reads](https://dmoliveira.github.io/kv-cache-atlas/#timeline?essential=1) |
| Which engines actually include a method? | [49 matrix columns](https://dmoliveira.github.io/kv-cache-atlas/#engines) · [Native vLLM paths](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=vLLM&evidence=Upstream) · [60 projects including milestones](https://dmoliveira.github.io/kv-cache-atlas/#directory) |
| How do two or three techniques differ? | [Low-bit caches](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=tq&b=kivi&c=kvquant) · [Token eviction](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=h2o&b=snap&c=stream) · [Serving](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=paged&b=radix&c=blend) |
| Which papers have public code or related GitHub evidence? | [231 papers with GitHub links](https://dmoliveira.github.io/kv-cache-atlas/#papers?withCode=1) · [Five position and context studies](https://dmoliveira.github.io/kv-cache-atlas/#papers?selection=Position+study&old=1) |
| What did researchers evaluate? | [94 source model groups](https://dmoliveira.github.io/kv-cache-atlas/#sources) · [1,192 paper records](https://dmoliveira.github.io/kv-cache-atlas/#papers) |
| What could fit on a 64 GiB Mac? | [86 checkpoint records](https://dmoliveira.github.io/kv-cache-atlas/#models?ctx=16&budget=40) · [MLX adaptations](https://dmoliveira.github.io/kv-cache-atlas/#timeline?kind=Technique&route=MLX+adaptation) |
| What should I measure next? | [Per-technique test plans](https://dmoliveira.github.io/kv-cache-atlas/#test) · [Missing evidence](https://dmoliveira.github.io/kv-cache-atlas/#gaps) · [Synthetic checks](checks/README.md) |

## 📏 Does more room improve the answer?

**The 8B near tie depended on the output limit.** At 32 tokens, BF16 and split TurboQuant both rounded to 41.98 F1. With a 128-token limit, the reconstructed 18-question means were 42.87 and 40.64. We reran the six questions that hit the ceiling in any configuration and kept the other 12 unchanged.

[![Output limits with added words highlighted and score changes for six questions](research/extended.png)](https://dmoliveira.github.io/kv-cache-atlas/#extended)

Across the 36 paired answers, raising the limit cost 72% more output tokens. All four new exact matches came from one list question. Try [that list](https://dmoliveira.github.io/kv-cache-atlas/#extended?case=4) and [a late correction](https://dmoliveira.github.io/kv-cache-atlas/#extended?model=vl8&case=12).

[Results and reproduction](checks/reuse/EXTENDED.md) · [Dataset-specific replay](https://dmoliveira.github.io/kv-cache-atlas/#extended?limit=source) · [Download CSV](docs/data/extended.csv)

## 📖 Does a smaller cache change document answers?

On a 64 GiB M5 Pro we asked **18 LongBench questions** with two Qwen3-VL Instruct checkpoints. Each layout read the same full documents. The split TurboQuant layout used 18% of BF16 prefix storage. Its 8B mean rounded to the same score as BF16 even though 11 answers changed. On 4B it lost 11.39 F1 points.

| Mean word F1 out of 100 | BF16 | Uniform K4/V2 | Split K4→K3/V2 |
| --- | ---: | ---: | ---: |
| 4B | 46.23 | 42.95 | 34.84 |
| 8B | 41.98 | 40.10 | 41.98 |

[![Question-level score changes and the three answers to a birthplace question](research/qa.png)](https://dmoliveira.github.io/kv-cache-atlas/#qa)

Try [removing one question](https://dmoliveira.github.io/kv-cache-atlas/#qa?model=vl4&mode=tq42&case=12) or [inspect a hyphen that cost an exact match](https://dmoliveira.github.io/kv-cache-atlas/#qa?model=vl8&case=8). This is a small text-only pilot with a 32-token output limit. Storage percentages apply only to the prefix cache.

[Results and reproduction](checks/reuse/QA.md) · [108 answers as CSV](docs/data/qa.csv) · [Which engines can run it?](checks/reuse/QA.md#engine-compatibility)

## ⏱️ What happens if we stop after the number?

[Compare live stops](https://dmoliveira.github.io/kv-cache-atlas/#live) · [Protocol and engine notes](checks/reuse/LIVE.md) · [Download paired observations](docs/data/live.csv)

**All 162 live stops matched the predicted tokens exactly.** On a 64 GiB M5 Pro, we ran each prompt twice from the same prepared cache. Stopping at the first complete bold number reduced output from 2,504 to 1,534 tokens. Both decoders got 160 of 162 first numbers right. They made [the same two mistakes](https://dmoliveira.github.io/kv-cache-atlas/#live?model=vl4&mode=tq42&case=6).

| Qwen3-VL | Cache | Normal → live tokens | Faster pairs | Median time change |
| --- | --- | ---: | ---: | ---: |
| 4B | BF16 | 297 → 270 | 18/27 | −27 ms |
| 4B | Uniform | 378 → 264 | 20/27 | −52 ms |
| 4B | Split | 399 → 265 | 24/27 | −68 ms |
| 8B | BF16 | 274 → 247 | 24/27 | −95 ms |
| 8B | Uniform | 512 → 245 | 19/27 | −421 ms |
| 8B | Split | 644 → 243 | 23/27 | −1,019 ms |

**Most savings came from the 37 normal responses that hit the 32-token limit.** They accounted for 846 of the 970 saved tokens. All 37 were faster with the live stop. Across the other 125 pairs, 34 took longer. [Inspect a slower answer](https://dmoliveira.github.io/kv-cache-atlas/#live?model=vl8&mode=tq42&case=21).

The table reports median within-pair changes for cached questions. Timing excludes loading, prefill and cache setup. Both compressed caches use two-bit values and TurboQuant seed 0. Uniform uses four-bit keys. Split uses four-bit keys in the first half and three-bit keys in the rest. Each cache saw nine questions at three positions on one synthetic task. Each pair ran once on a shared machine.

[![Live stopping times by model and cache with one pair of answers](research/live.png)](https://dmoliveira.github.io/kv-cache-atlas/#live)

## 🔬 Does moving a fact change the answer?

[Inspect one fact at three positions](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=tq42&fact=2&model=vl4) · [Protocol and findings](checks/reuse/MOVE.md) · [162 answers](docs/data/move.csv)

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

Cache sizes are bytes per position per KV head, averaged over the layers. **Replayed stop** counts the tokens a number-only caller would read through the closing bold marker. This simulation also accepted both wrong 4B numbers. [Check where the rule fails](checks/reuse/MOVE.md#replay-a-stop-after-the-number).

[![Qwen3-VL completion by position and the same key with three model responses](research/move.png)](https://dmoliveira.github.io/kv-cache-atlas/#move?mode=tq42&fact=2&model=vl4)

## 🧭 Which layers need four-bit keys?

[Explore layer placement](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [Check the 8B model](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84) · [Inspect a response that hit the cap](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=84&grade=finished&doc=0&asked=6)

**Where was the answer?** [Step through the last third](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&grade=finished&doc=1&asked=0). On 8B, both layouts retrieved all seven late targets. Six answers finished before the cap with uniform four-bit keys, compared with one at 92 bytes. [Position breakdown and limitations](checks/reuse/DEPTH.md#target-position)

**We selected a layout on 24 questions, then tested it on 24 new ones.** Each model answered eight questions about each of six documents using 16 cache policies. All compressed policies kept every position and used two-bit values. Only the key widths varied. We ran the text decoders of two 4-bit Qwen3-VL Instruct checkpoints on a 64 GiB Apple M5 Pro.

[![A strip for each of six four-bit layer placements, with original and new scores and individual answers](research/depth.png)](https://dmoliveira.github.io/kv-cache-atlas/#depth)

### Results on the new documents

Each cell shows **correct first numbers / correct numbers with a stop before the 32-token limit**. Both counts are out of 24. We added the second measure after seeing some 4B responses continue beyond a correct number. It does not affect layout selection.

| Keys by layer | Mean bytes per head | 4B | 8B |
| --- | ---: | ---: | ---: |
| All 36 at three bits | 84 | [0 / 0](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=84&base=tq32) | [17 / 3](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84&base=tq32) |
| First 18 at four bits, rest at two | 84 | [20 / 14](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=84&mode=first-84) | [23 / 14](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84&mode=first-84) |
| Last 18 at four bits, rest at two | 84 | [0 / 0](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=84&mode=last-84) | [1 / 1](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84&mode=last-84) |
| First 18 at four bits, rest at three | 92 | [24 / 20](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=92&mode=first-92) | [24 / 9](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&mode=first-92) |
| All 36 at four bits | 100 | [24 / 19](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=92&base=tq42) | [24 / 19](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&base=tq42) |
| BF16 keys and values | 512 | [24 / 24](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl4&budget=92&base=full) | [24 / 24](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&base=full) |

**At equal storage, four-bit keys in the first half helped on both models.** At 84 bytes per head and position, the first 18 layers used four-bit keys and the last 18 used two-bit keys. On the 24 new lookups, accuracy rose from 0 to 20 correct on 4B and from 17 to 23 on 8B compared with uniform three-bit keys. The 8B layout [gained seven answers and lost one](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=84&doc=2&asked=4).

**Saving 8% had a cost on 8B.** At 92 bytes, keeping three-bit keys in the second half matched uniform four-bit keys at 100 bytes on both models, with 24/24 correct first numbers. On 8B, [correct answers that also finished](https://dmoliveira.github.io/kv-cache-atlas/#depth?model=vl8&budget=92&grade=finished) fell from 19 to 9 and output tokens rose from 350 to 570. On 4B, finished hits rose from 19 to 20 and output tokens fell from 368 to 343.

At both budgets, both models selected the first 18 layers on the original questions. On 8B, two placements tied at 22/24 for 84 B and three tied at 24/24 for 92 B. Fewer output tokens decided those ties. The [full table](checks/reuse/DEPTH-RESULTS.md) shows every placement and the original scores.

The size is the average stored payload per position in one KV head across 36 layers. A 92-byte layout uses 8% less than uniform K4/V2. These results cover **one sign seed and one synthetic RULER task**. The [timings](docs/data/depth.csv) reflect concurrent work on the Mac. We did not use them to rank throughput. The [strict efficiency audit](checks/reuse/DEPTH.md#efficiency-audit) found an accuracy or cost regression in every matched comparison. No layout needed extra turns.

[Protocol and commands](checks/reuse/DEPTH.md) · [1,536 generations](docs/data/depth.csv) · [96 paired comparisons](docs/data/depth-pairs.csv) · [Raw 4B](checks/reuse/runs/vl4-depth.jsonl) · [Raw 8B](checks/reuse/runs/vl8-depth.jsonl)

## ⚖️ Where should the extra bits go?

The comparisons below use each paper’s own measurements. A matching bit target, a matching cache budget and a matching batch size answer different questions.

| What stays fixed? | What changed? |
| --- | --- |
| [KVmix · mean K2.19 / V2.38](https://dmoliveira.github.io/kv-cache-atlas/#results?study=kvmix&base=2) | On Llama 2 7B, gradient-guided placement scored 13.25% on GSM8K, up from 11.97% for random placement. Perplexity moved from 8.73 to 8.71. [Table 3](https://arxiv.org/html/2506.08018v3#Sx4.T3) |
| [MultiAlloc · 423 MB](https://dmoliveira.github.io/kv-cache-atlas/#results?study=multialloc&base=2) | On Llama 3 8B Instruct, the overall score rose from 44.95% for PM-KVQ to 46.35% for MultiAlloc. On QwQ-32B, the gap at 820 MB was 0.38 points. [Table 1](https://arxiv.org/html/2610.18642v1#S5.T1) |
| [PM-KVQ · batch 110](https://dmoliveira.github.io/kv-cache-atlas/#results?study=pmkvqspeed&base=1) | At 16K output on the 7B distill, KIVI reached 506.72 tokens/s and PM-KVQ reached 424.72. The paper’s 16-bit run used a batch of 18. [Table 3](https://arxiv.org/html/2505.18610v2#S4.T3) |
| [RateQuant · three-bit target](https://dmoliveira.github.io/kv-cache-atlas/#results?study=ratequant&set=1) | On Qwen3-8B, WikiText-2 perplexity fell from 10.92 for uniform TurboQuant to 9.88 for RateQuant. The [paper](https://arxiv.org/html/2605.06675v2#S4.T1) calibrates by head. The [Mac adaptation](https://dmoliveira.github.io/kv-cache-atlas/#test/ratequant?engine=VeloxQuant-MLX) uses layer norms. |
| [Allotrope · 80 concurrent requests](https://dmoliveira.github.io/kv-cache-atlas/#results?study=allotrope&base=1&variant=2) | With Qwen3-32B-FP8, Allotrope plus KVTuner reached 1,261 tokens/s versus 743 for vLLM with FP8 KV. The authors report 0 versus 29 preemptions. [Table 4](https://arxiv.org/html/2612.14202v1#S7.T4) · [Integration evidence](https://dmoliveira.github.io/kv-cache-atlas/#test/allotrope?engine=vLLM) |

**Two papers use the name AsymKV.** [Tao et al. (17 October 2024)](https://arxiv.org/abs/2410.13212) choose different precision cutoffs for keys and values. [Cui and Xu (4 June 2025)](https://arxiv.org/abs/2506.05410) merge adjacent tokens. The [public merging code](https://github.com/the-scale-lab/Asymkv) implements the second method. [Compare the two entries](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=asymbits&b=asymmerge&c=none).

## 🎲 Does the TurboQuant result depend on the seed?

[![Three seeds on 18 prompts with 4B, showing per-seed scores and which prompts passed every time](research/seeds.png)](https://dmoliveira.github.io/kv-cache-atlas/#seeds)

**For these numeric lookups, start with 4-bit keys and 2-bit values.** On both Qwen3-VL models, 4/2 and 4/4 each scored 24/24 at seeds 0, 17 and 42. A 4/2 cache used **24.24% fewer prefix bytes** than 4/4. Across the 24 answers it generated 62–101 extra tokens on 4B and 63–197 extra tokens on 8B. If consistent full credit across different tasks matters more, try 4/4 first.

At the same 100 bytes per position per KV head, [3/3 on 4B](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups&mode=tq3&index=0&asked=3) scored 0, 2 and 4 out of 24. [3/3 on 8B](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups&model=vl8&mode=tq3) scored 18, 19 and 23. The 2/4 split scored zero on both models at every seed.

The **six-task panel** counts full credit out of 18 prompts. Each column uses the same prompts. The final column counts the prompts that passed at all three seeds. Only the four-value task allows 128 tokens. All other answers stop by 32.

| Qwen3-VL | Key / value bits | Seed 0 | Seed 17 | Seed 42 | Passed all three |
| --- | --- | ---: | ---: | ---: | ---: |
| 4B | [4 / 4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&mode=tq4) | 14 | 13 | 13 | 13 |
| 4B | [4 / 2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&mode=tq42) | 13 | 15 | 14 | 12 |
| 8B | [4 / 4](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&mode=tq4) | 14 | 15 | 14 | 14 |
| 8B | [4 / 2](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&mode=tq42) | 12 | 15 | 15 | 12 |

**For longer answers the order changed.** On 4B, both 4/4 and 4/2 earned full credit on the same 12 of 18 prompts at a 32-token cap. Allowing 128 tokens on just the three four-value prompts put 4/4 ahead by one at seed zero. At seed 17, 4/2 led by two. [Compare the missing fourth value](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl4&mode=tq42&task=niah_multivalue&index=0&cap=128) and switch the matched seed.

**The 8B tie at seed 17 hides a trade-off.** With 4/2, the model [counted eight distinct paragraphs correctly](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=passage_count&index=0&seed=17) but [returned three of four values](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multivalue&index=1&seed=17) on a question 4/4 answered in full.

**A formatting detail changed the grade.** On 8B the [same 4/2 answer](https://dmoliveira.github.io/kv-cache-atlas/#seeds?model=vl8&task=niah_multikey_2&index=2) contained `8,725,762` for the target `8725762`. RULER looked for the uninterrupted string. The [numeric lookup rule](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups&model=vl8&index=2&asked=0) accepted the commas. [Strict grading](https://dmoliveira.github.io/kv-cache-atlas/#seeds?panel=lookups&model=vl8&mode=tq42&grade=strict) gave 4/2 scores of 22, 23 and 23 out of 24.

The 804 generations include 90 checks of earlier settings. The panels overlap on three questions per model. We used the same two text decoders, three quantizer seeds and greedy decoding on a 64 GiB M5 Pro. The percentages describe stored prefix bytes. Other workloads on the Mac limit timing comparisons.

[Per-task results](checks/transfer/SEEDS-RESULTS.md) · [Protocol and commands](checks/transfer/SEEDS.md) · [468 task rows](docs/data/seeds.csv) · [624 lookup rows with provenance](docs/data/seed-lookups.csv) · [142 matched comparisons](docs/data/seed-pairs.csv)

## 🧮 Should keys and values get the same number of bits?

[![M5 Pro results for the nine TurboQuant bit pairs and the three ways to use 100 bytes per position in a KV head](research/allocation.png)](https://dmoliveira.github.io/kv-cache-atlas/#allocation)

**The original grid used seed zero.** With 4-bit keys and 2-bit values, both checkpoints retrieved the right first number on all 24 prompts using **19.53% of BF16 prefix storage**. Moving two bits from keys to values lost all 24 answers on each model. The weights stayed at 4 bits throughout.

| Stored K/V | Bytes per position per KV head | Qwen3-VL 4B | Qwen3-VL 8B |
| --- | ---: | ---: | ---: |
| [Full BF16](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=full) | 512 | 24/24 | 24/24 |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=a4) | 144 | 24/24 | 24/24 |
| [TurboQuant 4/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=tq4) | 132 | 24/24 | 24/24 |
| [TurboQuant 4/2](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=tq42&base=tq4) | 100 | 24/24 | 24/24 |
| [TurboQuant 3/3](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=tq3&model=vl8) | 100 | 0/24 | 18/24 |
| [TurboQuant 2/4](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=tq24) | 100 | 0/24 | 0/24 |

**There was a cost to 4/2.** It saved 24.24% of the prefix bytes used by 4/4. Generated tokens rose from 326 to 427 on 4B and from 266 to 416 on 8B. Eight answers per checkpoint reached the 32-token cap with 4/2. The table accepts correctly placed commas. [Strict scoring on 8B](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tq42&base=full&index=2&asked=0&grade=strict) gives 22/24 for 4/2.

**What if we discard positions instead?** When the selector knew four questions and kept one sixteenth of the prefix, [16-token blocks](https://dmoliveira.github.io/kv-cache-atlas/#allocation?mode=tile-16&base=pool-16&asked=0) recovered 12/12 known answers on 4B and 10/12 on 8B. Averaging the four questions recovered 1/12 and 4/12. Both rules missed all 12 held-out requests on each model at that budget. The [shuffled control](checks/reuse/BUDGET.md#shuffled-control) estimates how often grouping alone preserves all seven positions.

**The improvement hid a loss.** At 6.25% on 8B, blocks fixed seven misses and lost [document 3, question B](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model=vl8&mode=tile-16&base=pool-16&index=2&asked=1). The block selector preserved the seven digits in 43 of 288 layer–head pairs, up from two. The answer still changed from `6272748` to `6725374`. More copies of the digits did not guarantee correct retrieval.

These are paired text lookups on three synthetic documents with one quantizer seed in MLX-VLM on a 64 GiB M5 Pro. Shared machine load limits timing comparisons. The 816 generations cover 17 policies per model and include 120 control repeats. On the same fixed inputs, median relative L2 error between native packed decode and explicitly unpacked attention was 0.64% for 4B and 0.56% for 8B. These checks cover one attention output before projection. They cannot explain a full generation on their own.

[All scores and changes](checks/reuse/ALLOCATION.md) · [Reproduce the runs](checks/reuse/BUDGET.md) · [816 answers](docs/data/allocation.csv) · [432 attention checks](docs/data/attention.csv) · [72 paired comparisons](docs/data/allocation-pairs.csv)

## 🎯 What if the next question is a surprise?

[![Choose which questions guide selection and inspect the individual answers alongside the totals for all combinations.](research/guides.png)](https://dmoliveira.github.io/kv-cache-atlas/#guides)

**Both checkpoints missed every held-out request in the original four-question test.** We used the text decoders of 4-bit Qwen3-VL 4B and 8B on a 64 GiB Apple M5 Pro. Three synthetic documents each contain hundreds of key–number pairs. We used every combination of one, two or three questions to rank positions, then asked all four questions separately from that compressed prefix.

| Questions known before selection | 4B known | 8B known | Held out on each model |
| --- | ---: | ---: | ---: |
| [One · 25% retained](https://dmoliveira.github.io/kv-cache-atlas/#guides?keys=A) | 11/12 | 11/12 | 0/36 |
| [Two · 25%](https://dmoliveira.github.io/kv-cache-atlas/#guides?keys=AB) | 33/36 | 30/36 | 0/36 |
| [Three · 25%](https://dmoliveira.github.io/kv-cache-atlas/#guides?keys=ABC&asked=3) | 27/36 | 27/36 | 0/12 |
| [One · 6.25%](https://dmoliveira.github.io/kv-cache-atlas/#guides?keys=A&budget=16) | 10/12 | 9/12 | 0/36 |
| [Two · 6.25%](https://dmoliveira.github.io/kv-cache-atlas/#guides?keys=AB&budget=16) | 12/36 | 15/36 | 0/36 |
| [Three · 6.25%](https://dmoliveira.github.io/kv-cache-atlas/#guides?keys=ABC&budget=16&model=vl8&asked=3) | 4/36 | 14/36 | 0/12 |

**Adding a question can displace an earlier answer.** At 25% retention, going from two to three known questions recovered 27/36 newly included requests on each model. Of the 72 earlier requests compared on each checkpoint, 4B lost 12 hits and 8B lost six. The counts reuse the same twelve prompts per model. This custom selector is one small diagnostic of exact retrieval.

**What if we can route questions?** Four dedicated caches together occupied 24.971% of a full prefix. They scored 10/12 on 4B and 9/12 on 8B. A shared cache with all four questions occupied 24.992% and scored 7/12 and 8/12. The 8B change includes two gains and one loss. Inspect the [correct shared answer](https://dmoliveira.github.io/kv-cache-atlas/#guides?model=vl8&budget=4&keys=ABCD&index=0&asked=2) and the [one-digit miss after routing](https://dmoliveira.github.io/kv-cache-atlas/#guides?model=vl8&budget=16&keys=C&index=0&asked=2). Both layouts need the questions beforehand. The byte totals exclude the original prefill and temporary copies.

For this workload, **4-bit TurboQuant is a useful first control**. It kept every position, occupied 25.781% and answered 12/12 on each model without seeing the questions during compression. A service would also need to measure peak memory, speed and task quality under its own load.

[All counts and matched changes](checks/reuse/GUIDES.md) · [Method and commands](checks/reuse/README.md) · [840 observations, including the original 360](docs/data/guides.csv)


## 🔁 Can one cache answer four questions?

**A cache that answered the first question often lost the next fact.** We gave Qwen3-VL 4B and 8B the same three documents on a 64 GiB M5 Pro. Each contained about 350 key–number pairs. For each document, we used each of four questions to guide compression, then asked all four independently from that saved state.

[![One document with four guiding questions and four requested answers. The highlighted cache kept the answer for A and lost the answer for B.](research/reuse.png)](https://dmoliveira.github.io/kv-cache-atlas/#reuse)

| Cached before answering | Stored prefix vs BF16 | 4B correct | 8B correct |
| --- | ---: | ---: | ---: |
| Full KV | 100% | 12/12 | 12/12 |
| [TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#reuse?source=tq4) | 25.78% | 12/12 | 12/12 |
| [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&source=a4&index=2&asked=2) | 28.125% | 12/12 | 12/12 |
| [Document tail only](https://dmoliveira.github.io/kv-cache-atlas/#reuse?source=tail) | ≈25% | 3/12 | 1/12 |
| [All four questions known](https://dmoliveira.github.io/kv-cache-atlas/#reuse?source=pool) | ≈25% | 7/12 | 8/12 |
| [Same question as the guide](https://dmoliveira.github.io/kv-cache-atlas/#reuse?source=q0&asked=0) | ≈25% | 11/12 | 11/12 |
| [Different question from the guide](https://dmoliveira.github.io/kv-cache-atlas/#reuse?source=q0&asked=1) | ≈25% | 0/36 | 0/36 |

Each question appears three times in the last row, once against each other guide. **For unknown follow-ups, test a cache that keeps every position first.** The two 4-bit encodings did that here. They also generated more tokens and took longer in these runs. System load varied, so repeat latency tests under controlled conditions.

Scores use the first number, accepting grouped commas. Two 8B affine answers used thousands separators. Their [original strict score](https://dmoliveira.github.io/kv-cache-atlas/#reuse?model=vl8&index=2&source=a4&asked=2&grade=strict) was 10/12. The underlying logs are unchanged. This small text experiment uses a custom selector after full prefill. The percentages describe prefix storage alone.

[Explore 6.25% retention](https://dmoliveira.github.io/kv-cache-atlas/#reuse?budget=16&model=vl8) · [All scores and output lengths](checks/reuse/RESULTS.md) · [Reproduce the test](checks/reuse/README.md) · [Download 360 answers](docs/data/reuse.csv)

## 🗺️ Does the selector need the question?

On a **64 GiB M5 Pro**, we ranked a document’s cached tokens three ways. The first rule sees only the document. The next sees a question from another example in the same task. The last sees the actual question. Each branch then answers the same prompt. The two question probes throw away their temporary cache and first prediction.

[![Matched task scores, prompts that changed and a layer-by-position map for Qwen3-VL 8B](research/selection.png)](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&ref=other)

**Full credit out of 15 prompts** on the Qwen3-VL text decoders, with three examples per task. Each smaller cache retains a fraction of the original prefix positions in each KV head.

| Model | Positions kept | Document only | Other question | Actual question | Full KV |
| --- | ---: | ---: | ---: | ---: | ---: |
| [4B](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=4) | 25% | 5 | 11 | 14 | 13 |
| [4B](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=16) | 6.25% | 1 | 9 | 13 | 13 |
| [8B](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&budget=4) | 25% | 5 | 10 | 13 | 15 |
| [8B](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&budget=16&ref=other) | 6.25% | 1 | 10 | 10 | 15 |

- **A tied score hides six changes.** At 6.25% on 8B, both question probes reach 10/15. The actual question gains three full-credit answers and loses three others. Select the [plus and minus marks](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl8&ref=other) to inspect each response.
- **Keeping a number does not guarantee recall.** In the [4B document-only run at 25%](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=4&mode=tail), each of the 18 target numbers survived intact in at least one layer and KV head. The answers included only two.
- **Compare with [TurboQuant on the same prompts](https://dmoliveira.github.io/kv-cache-atlas/#visibility?model=vl4&budget=4&task=niah_multivalue&index=1&ref=tq4).** At 25.8% of BF16 bytes, TurboQuant scored 14/15 on both models. Selection using the actual question at 25% scored 14/15 and 13/15. The 4B methods missed different prompts. The selector requires an extra question pass against the full document.

The [published audit](https://arxiv.org/html/2607.11942v1#S4.T2) motivated this test. Our [SnapKV-inspired selector](checks/visibility/observe.py) runs after full prefill. The byte counts describe stored prefixes. Peak savings and steady-state speed remain untested. We excluded paragraph counting because the questions are identical and allowed 128 output tokens on four-value questions. The table below uses the original 18 prompts and 32-token limit.

[Run the experiment](checks/visibility/README.md) · [Read the paired scores](checks/visibility/RESULTS.md) · [Download the observations](docs/data/visibility.csv) · [Raw token IDs and maps](checks/visibility/runs/)

## 🔎 What can you keep in a quarter of the cache?

[Compare the answers on a 64 GiB M5 Pro](https://dmoliveira.github.io/kv-cache-atlas/#tasks) · [Scores and timings](checks/transfer/RESULTS.md) · [Reproduce the experiment](checks/transfer/README.md)

[![Interactive heatmap comparing six cache policies across four RULER and two LongBench tasks](research/task-comparison.png)](https://dmoliveira.github.io/kv-cache-atlas/#tasks)

On both Qwen3-VL text decoders, **TurboQuant kept 25.8% of the BF16 cache bytes and earned full credit on the same 12 of 18 prompts**. At a similar space budget, the three eviction rules earned full credit on at most one prompt each. These are one-time selections after a shared prefill. The results measure active KV before asking the question.

| Policy | Active KV vs. full | [4B full credit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&metric=hits) | [8B full credit](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&metric=hits) |
| --- | ---: | ---: | ---: |
| Full BF16 | 100% | 12/18 | 12/18 |
| Affine 4-bit | 28.1% | 12/18 | 12/18 |
| TurboQuant 4-bit | 25.8% | 12/18 | 12/18 |
| Recent quarter | ≈25% | 1/18 | 1/18 |
| Four sinks + recent | ≈25% | 1/18 | 1/18 |
| Key norm with protected ends | ≈25% | 0/18 | 0/18 |

**The answer limit changed what we could measure.** The first run allowed 32 tokens. Every answer from full KV and the two quantizers on the four-value task hit that limit. In the [128-token follow-up](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl4&mode=tq4&task=niah_multivalue&cap=128), the 4B TurboQuant run recovered 11 of 12 requested numbers, up from 4. Full KV recovered 9, up from 3. With [the same prompts on 8B](https://dmoliveira.github.io/kv-cache-atlas/#tasks?model=vl8&mode=tq4&cap=128), full KV and affine 4-bit reached 12 of 12, while TurboQuant reached 11. Across models and policies, 29 of 36 answers still hit the longer limit. The small sample and partial-credit rule limit conclusions about relative quality.

The pilot uses the first three examples from each of four [RULER tasks](https://arxiv.org/abs/2404.06654) and two [LongBench tasks](https://arxiv.org/abs/2308.14508). Prefixes span 7,503–16,289 tokens. Both models missed every paragraph count even with full KV. TurboQuant took more total answer time on both checkpoints. Response lengths and background load varied, so compare the raw timings cautiously.

## 🧭 What survives a 64K prompt?

[Compare llama.cpp and MLX](https://dmoliveira.github.io/kv-cache-atlas/#long) · [All 28 configurations](checks/long/RESULTS.md) · [252 paired answers](docs/data/long-cases.csv) · [Reproduce this run](checks/long/README.md)

We ran one **Llama 3.2 1B Instruct Q4_0 GGUF** on a 64 GiB M5 Pro. Choose 8K, 16K, 32K or 64K. Select a cache, then open a task to read the exact question, the model’s response and its answer on a shorter 1K archive.

[![Seven cache configurations at 65,536 tokens. Each row shows active KV, decode speed and the nine individual task outcomes.](research/long-context.png)](https://dmoliveira.github.io/kv-cache-atlas/#long)

| At 65,536 tokens | Active KV | Replay steps/s | Lookup | Chat | All tasks |
| --- | ---: | ---: | ---: | ---: | ---: |
| [llama.cpp F16](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp16) | 2,048 MiB | 24.84 | 3/3 | 2/2 | 5/9 |
| [llama.cpp Q8_0](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp8) | 1,088 MiB | 28.18 | 2/3 | 2/2 | 4/9 |
| [llama.cpp Q4_0](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp4) | 576 MiB | 32.77 | 2/3 | 2/2 | 4/9 |
| [MLX FP16](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=mlx16) | 2,048 MiB | 25.64 | 3/3 | 2/2 | 5/9 |
| [MLX affine 8-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=mlx8) | 1,088 MiB | 10.27 | 3/3 | 2/2 | 5/9 |
| [MLX affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=mlx4) | 576 MiB | 7.31 | 2/3 | 2/2 | 4/9 |
| [MLX with TurboQuant 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=tq4) | 544 MiB | 4.37 | 1/3 | 2/2 | 3/9 |

**The same score can hide different errors.** At 64K, llama.cpp Q8_0 returned `370` for [the middle record](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp8&case=middle) instead of `647`. Q4_0 returned `370` for [the late record](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp4&case=late) instead of `358`. Each cache passed its corresponding 1K lookups. Both 16-bit baselines passed the three 64K lookups, yet both missed the two arithmetic and two Python tasks under strict output rules. [Inspect a correct expression returned as an assignment](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp16&case=linear).

Across the four lengths, **84/84 short lookups** passed and **72/84 long lookups** passed. Seven of the 12 misses came from [one middle record at 16K](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=mlx16&size=16384&case=middle). Every cache missed that record. The [paired summary](checks/long/RESULTS.md#where-did-the-answers-change) also shows a conversation that failed at 1K and passed at 64K.

**How to interpret the numbers.** Active KV excludes spare capacity, model weights and temporary buffers. llama.cpp writes the chosen format during prefill. MLX converts a shared FP16 prefix and uses a local MLX-VLM adapter for TurboQuant. Compare within a runtime. The median of three fixed 24-token replays can vary considerably on a working Mac. Generated answers are scored separately. This single checkpoint and small test set leave broader performance open.

[View all timings](docs/data/long-summary.csv) · [Inspect raw JSONL](checks/long/runs/) · [Compare the loaders](checks/long/alignment.json)


## 🧩 Where can I test a technique?

The [inference matrix](https://dmoliveira.github.io/kv-cache-atlas/#engines) covers **235 techniques and 49 projects**. Select any cell to see the evidence for that exact pairing, the test requirements and links to checkpoint files. Choose a column heading to focus on one project. [Download the matrix as CSV](https://dmoliveira.github.io/kv-cache-atlas/data/matrix.csv) for all 48 columns together.

[![Inference matrix showing how support for TurboQuant, LastKV, KVBits and five other techniques varies by runtime](research/inference-matrix.png)](https://dmoliveira.github.io/kv-cache-atlas/#engines)

| Try this | What to look for |
| --- | --- |
| [Compare TurboQuant, LastKV and KVBits](https://dmoliveira.github.io/kv-cache-atlas/#compare) | Switch techniques and adjust the context and memory budget. Compare mechanisms, study models, results and limitations. Each result keeps its original baseline. |
| [Try a visual cache on Apple silicon](https://dmoliveira.github.io/kv-cache-atlas/#test/tailkeep?engine=Metal) | [TailKeep](https://github.com/gpavlid/TailKeep) uses PyTorch MPS and custom Metal kernels on Qwen2.5-VL. The paper used FP32 on a 128 GB Mac. Leave room for the image encoder, attention and temporary arrays on 64 GB. |
| [Check a vLLM plugin](https://dmoliveira.github.io/kv-cache-atlas/#test/gatesight?engine=vLLM) | [GateSight](https://github.com/hideinsewer/GateSight) requires matching hybrid layers and an estimator. The checkpoint browser separates its pinned Qwen3.8 revision from other releases. |
| [Inspect the Tangram fork](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=Tangram+%28vLLM+fork%29) | Trace six selectors to pinned code in the [fork](https://github.com/aiha-lab/TANGRAM). FastKVzip also needs the gate checkpoint. |
| [Compare RedKnot integrations](https://dmoliveira.github.io/kv-cache-atlas/#test/redknot?engine=SGLang) | The paper measures SGLang. The [vLLM plugin](https://dmoliveira.github.io/kv-cache-atlas/#test/redknot?engine=vLLM) lives on another branch. |
| [Check DropKV in three projects](https://dmoliveira.github.io/kv-cache-atlas/#test/drop) | Compare the authors’ Triton kernels, the Transformers patch and KVpress. The [MLX-LM port notes](https://dmoliveira.github.io/kv-cache-atlas/#test/drop?engine=MLX-LM) identify the missing selection logic. |
| [Find Apple Silicon experiments](https://dmoliveira.github.io/kv-cache-atlas/#engines?view=Mac&mac=1) | Inspect eight documented Mac paths, 31 adaptations and one experimental CPU option. [SnapKV with MLX-LM](https://dmoliveira.github.io/kv-cache-atlas/#test/snap?engine=MLX-LM) uses an external library. |
| [Match a KVBits codec to a model](https://dmoliveira.github.io/kv-cache-atlas/#test/bits?engine=Transformers) | Check three base models and their corresponding codecs, then read the CUDA and Triton requirements. |
| [Explore potential MLX-LM ports](https://dmoliveira.github.io/kv-cache-atlas/#engines?engine=MLX-LM&evidence=Port+candidate) | See the relevant code and the work still needed. A port idea is a hypothesis. A dash means the pairing is unverified. |

Of **429 reviewed pairings**, some describe proposals or partial features. **205 techniques** have at least one named implementation including research code. The [remaining 30](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=project) need more evidence for a specific project. The [source review](https://dmoliveira.github.io/kv-cache-atlas/#gaps) also flags missing files, missing code links and the [17 reported experiments](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=reported) where we could verify a project mention but could not confirm public code.

### 🔗 From a technique to a checkpoint

All 235 techniques have a first choice and a second model to try or use as a control. The [reference browser](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints) adds **449 links across 234 techniques**, with separate labels for paper models, family examples, codecs and independent experiments. The [original DepthWeave-KV model](https://dmoliveira.github.io/kv-cache-atlas/#test/depthweave) remains unresolved. For [141 techniques](https://dmoliveira.github.io/kv-cache-atlas/#gaps?gap=familyonly), only family examples are linked. Check the training revision and architecture before using one.

**Lookahead Q-Cache and LookaheadKV use different predictors.** [LAQ](https://dmoliveira.github.io/kv-cache-atlas/#test/laq) generates example future queries. [Samsung’s LookaheadKV](https://dmoliveira.github.io/kv-cache-atlas/#entry/lookkv) offers learned modules for Qwen3 1.7B and Llama 3.2 1B. The [8B chart](https://dmoliveira.github.io/kv-cache-atlas/#results?study=lookaheadkv) requires a matching 8B predictor. [Compare the approaches](https://dmoliveira.github.io/kv-cache-atlas/#compare?a=laq&b=lookkv&c=foresight).

Try [models connected to KVBits](https://dmoliveira.github.io/kv-cache-atlas/#checkpoints?tech=bits), then select a study that shares one of its base models. For a negative result, see [the Infini-attention experiment](https://dmoliveira.github.io/kv-cache-atlas/#test/infini) and [Hugging Face’s account of the reproduction](https://huggingface.co/blog/infini-attention).

## 🍏 Shorter lookup tests on a 64 GiB M5 Pro

[Compare cache settings](https://dmoliveira.github.io/kv-cache-atlas/#mac) · [Reproduce a run](checks/README.md) · [Raw JSONL](checks/runs/) · [All results on GitHub](checks/RESULTS.md)

[![Qwen3-VL 4B at 4,096 tokens. Five cache policies show stored memory, decode speed and four lookup results at each of three positions.](research/mac-benchmarks.png)](https://dmoliveira.github.io/kv-cache-atlas/#mac)

On **Qwen3-VL 4B at 4,096 tokens**, TurboQuant reduced stored KV from **576 to 148.5 MiB**. Full KV and TurboQuant both got 12/12 right. Median decode rate fell from **22.72 to 13.17 steps/s**. [Affine 4-bit](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=a4) used 162 MiB at 20.38 steps/s. The [512-slot rotating cache](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4&prefix=4096&mode=ring) used 72 MiB but missed seven answers.

| Checkpoint at 4,096 tokens | Full KV | Affine 8-bit | Affine 4-bit | TurboQuant 4-bit | Rotating 512 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Qwen3-VL 4B](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl4) | 12/12 | 12/12 | 12/12 | 12/12 | 5/12 |
| [Qwen3-VL 8B](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=vl8) | 12/12 | 12/12 | 12/12 | 12/12 | 6/12 |
| [Phi-4 Reasoning](https://dmoliveira.github.io/kv-cache-atlas/#mac?model=phi) | 11/12 | 11/12 | 12/12 | 11/12 | 6/12 |

We replayed 20 fixed question tokens after a shared prefill and scored one of four letters. The checkpoints have 4-bit weights. The Qwen runs use text only. Phi uses an experimental MLX-VLM adapter for TurboQuant. Each comparison includes 12 probes. The two lengths and three models reuse the same prompt design. Small differences need more testing. Cache bytes exclude the model and workspace.

## 📊 Published benchmark results

[Explore the results](https://dmoliveira.github.io/kv-cache-atlas/#results) or [download the 714 rows](docs/data/benchmarks.csv). Search 163 settings by model, method or task. Pick a baseline, select another row and use **Swap** to reverse the comparison. When both methods appear under multiple settings, a second chart shows how the difference changes. **Copy link** saves the exact pair. Every chart includes the model, test conditions, limitations and primary source.

[![TurboQuant in vLLM with paired bars for KV slot bytes and GSM8K accuracy across five configurations](research/results.png)](https://dmoliveira.github.io/kv-cache-atlas/#results)

| Question | What the source reports |
| --- | --- |
| [Does multi-query retrieval transfer across tasks?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=contrast) | At 20% KV, [ContrastKV Table 1](https://aclanthology.org/2026.acl-long.417.pdf#page=7) gives Qwen2.5-7B-Instruct-1M 62.0% on key retrieval and 27.2% on prefix–suffix retrieval. Compare against the full-cache scores of 67.8% and 51.4%. |
| [What if two documents must be combined?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=repurpose) | [KV-Repurpose Table 1](https://arxiv.org/html/2610.13060v1#S2.T1) matches full-prefill QASPER F1 at 0.42. On 2WikiMQA the score falls from 0.80 to 0.50. |
| [Can recomputation recover coding performance?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=daric) | In [DARIC Table 2](https://arxiv.org/html/2611.09109v1#S5.T2), full reuse passes 44.0% of 500 SWE-bench examples. Selective repair reaches 68.4%, near full recomputation at 68.6%. |
| [What happens when the keys lose a bit?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=tqmrcr) | On Qwen3 30B A3B Instruct 2507, [vLLM reports](https://vllm.ai/blog/2026-05-11-turboquant) 42.3% MRCR AUC for TurboQuant 4-bit NC and 33.5% for K3 V4 NC over the lengths tested through 256K. |
| [How much of the serving gain comes from batching?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=lastscale&set=3) | The [LastKV H100 table](https://github.com/Zefan-Cai/LastKV/blob/16481546c8b85acbe2e6f663ad0b69990330e0e4/README.md) reports 833.2 tokens/s at batch 11 versus 185.5 at batch 1 for Qwen4 at 1M context. Single-user latency requires a separate comparison. |
| [What does the KVBits average hide?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=bitsdetail&set=1) | Adding SnapKV to KVBits raises Qasper F1 and lowers GovReport ROUGE-L on all three [reported models](https://github.com/hashgrid-labs/kvbits/blob/fe2d9d756278b74b7946ec1fb474de5967cbaf86/README.md). The chart links each row to its source JSON. |
| [Does a guide help when there are many keys?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=taskpress&set=1) | [TaskPress Table 4](https://arxiv.org/html/2608.03276v2#S4.T4) reports a 68.4 RULER average at 75% eviction, ahead of KVzip at 62.2. On the second multi-key task the scores reverse to 10.6 and 82.4. |
| [Can a longer context change which method leads?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=fastkv&set=2) | At 10% KV, [FastKV Table 3](https://arxiv.org/html/2502.01068v7#S5.T3) reports 77.2 for FastKV versus 70.4 for GemFilter at 32K. At 128K the scores are 68.2 and 69.8 respectively. Prefill work differs. |
| [Can two caches tie on accuracy but differ on fidelity?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=faithfulness&variant=1) | Both full KV and KIVI 2-bit scored 67.4% on AIME. [The authors’ intervention test](https://arxiv.org/html/2608.01631v2#S4.T3) measured 92.8% and 90.7% fidelity respectively. |
| [Does perfect retrieval guarantee reasoning accuracy?](https://dmoliveira.github.io/kv-cache-atlas/#results) | In [vLLM’s Qwen3-4B tests](https://github.com/vllm-project/vllm/pull/38479), every preset passed 77 retrieval probes. GSM8K accuracy fell from 90% to 72% with the 104-byte preset. |
| [Does less stored KV always lower peak memory?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=peak) | At 4,096 tokens, adding 3-bit compression to eviction reduced stored KV from 34.1 to 18.2 MB. The peak increase rose from 804 to 851 MB in [this MLX implementation](https://arxiv.org/pdf/2612.46622#page=11). |
| [How much did layer sharing save?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=lastkv) | [LastKV-Qwen4-Preview](https://zefancai.com/en/blog/lastkv/) used 2 instead of 20 KiB per completed historical token for global KV. The 16-suite mean changed from 64.9% to 62.0%. |
| [How does the KVBits result vary by model?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=kvbits) | On [eight LongBench tasks](https://github.com/hashgrid-labs/kvbits/blob/26adf82481986156c77b9662a2998fd4db393a5a/README.md), the difference from BF16 was −0.40 points for Qwen3-4B and +0.29 for Qwen3-32B. The larger model used different templates on two tasks. |

Compare numbers within each setting. Other models, tasks and hardware can give different results. The [single-layer checks](https://dmoliveira.github.io/kv-cache-atlas/#measurements) cover synthetic buffer sizes and attention layouts only.

### 🔭 Which methods fit the way my questions arrive?

| When evidence is available | Published approach | Where to start |
| --- | --- | --- |
| The next request is unknown | [KV²](https://arxiv.org/abs/2610.03198) replays a subset of the document. [FAS-KV](https://arxiv.org/abs/2611.40486) learns a scoring direction in advance. | [KV² fork and test plan](https://dmoliveira.github.io/kv-cache-atlas/#test/kvsquared?engine=KVpress) · [FAS-KV calibration](https://dmoliveira.github.io/kv-cache-atlas/#test/fas?engine=KVpress) |
| Choosing whether to train a scorer | [Apple’s KV Policy](https://arxiv.org/abs/2602.10238) learns a ranking per head. [QUILL](https://arxiv.org/abs/2612.08713) instead estimates importance from keys, values and query statistics without training. | [PyTorch training code](https://github.com/apple/ml-learning-to-evict) · [QUILL and AdaKV](https://dmoliveira.github.io/kv-cache-atlas/#results?study=quillada) |
| The question is known, the answer is still forming | [LORE-KV](https://arxiv.org/abs/2610.07643) samples possible answers. [QueEn](https://arxiv.org/abs/2612.23010) reuses refined queries. [Counter-causal surprise](https://arxiv.org/abs/2607.27600) tests how predictable earlier tokens are. | [Mistral 7B](https://dmoliveira.github.io/kv-cache-atlas/#results?study=lore) · [Query refinement](https://dmoliveira.github.io/kv-cache-atlas/#results?study=queen) · [AIME completion](https://dmoliveira.github.io/kv-cache-atlas/#results?study=countercausal) |
| A searchable transcript remains available | [SpillKV](https://arxiv.org/abs/2612.24831) retains hard-to-recover constraints and searches for other evidence. Count the external archive separately. | [9B and 35B results](https://dmoliveira.github.io/kv-cache-atlas/#results?study=spill) · [Router weights](https://huggingface.co/SII-YmMao/SpillKV) |
| Keeping positions matters more than removing tokens | [NOVA-KV](https://arxiv.org/abs/2608.04074) and [DEFECT](https://arxiv.org/abs/2612.22714) use calibration to spend bits where errors affect attention. | [SGLang research fork](https://dmoliveira.github.io/kv-cache-atlas/#test/nova?engine=SGLang) · [DEFECT vs TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#results?study=defect) |

These ten studies have source and checkpoint links. None of these particular research implementations was benchmarked in the Mac experiment. The [NOVA-KV serving script](https://github.com/Amir-zsh/nova-kv/blob/d81c77b007d7a8e50ed608134fcb0feba0269ef8/scripts/serve_method.sh) labels its three-bit TurboQuant path as a simulation with no memory saving. The local cache measurements use MLX-VLM’s four-bit implementation.

## 🔬 Three ways to shrink a cache

| [TurboQuant](https://dmoliveira.github.io/kv-cache-atlas/#entry/tq) | [LastKV](https://dmoliveira.github.io/kv-cache-atlas/#entry/last) | [KVBits](https://dmoliveira.github.io/kv-cache-atlas/#entry/bits) |
| :--- | :--- | :--- |
| ![Values mapped to compact codes](docs/assets/turboquant.svg) | ![Layer histories sharing storage](docs/assets/lastkv.svg) | ![A single fixed-size token code](docs/assets/kvbits.svg) |
| **Fewer bits per value.** Rotate vectors before quantizing them. | **Fewer copies of history.** Share old chunks across layers. | **One learned code per token.** Preserve recent tokens at full precision. |
| [Paper](https://arxiv.org/abs/2504.19874) · [Google Research](https://research.google/blog/turboquant-redefining-ai-efficiency-with-extreme-compression/) · [vLLM](https://github.com/vllm-project/vllm/pull/38479) | [Author report](https://zefancai.com/en/blog/lastkv/) · [Code](https://github.com/Zefan-Cai/LastKV) · [Qwen4 checkpoint](https://huggingface.co/ZefanCai/LastKV-Qwen4-Preview) | [Paper](https://arxiv.org/abs/2612.40502) · [Code](https://github.com/hashgrid-labs/kvbits) · [Qwen3 codec](https://huggingface.co/lucianbicsi/kvbits-qwen3-4b) |

[Compare implementation requirements and measurement boundaries →](https://dmoliveira.github.io/kv-cache-atlas/#compare)

## 🧮 Try the memory lab

At 32,768 positions, one sequence of Qwen3-4B uses **4,608 MiB** for ordinary 16-bit KV. The KVBits example uses about **515.1 MiB** including its exact token window and one shared codec. [Change the context to 1,024](https://dmoliveira.github.io/kv-cache-atlas/#lab?case=bits&tokens=1024&batch=1) and the codec costs more than the cache it saves. Increase the batch to see how that changes.

[![Memory lab showing the Qwen3-4B example with a 32K sequence](research/memory-lab.png)](https://dmoliveira.github.io/kv-cache-atlas/#lab?case=bits&tokens=32768&batch=1)

The lab compares specific cache layouts. The [model planner](https://dmoliveira.github.io/kv-cache-atlas/#models) adds weight-file sizes. Neither figure predicts the full peak during prefill.

## 🧪 Plan another Apple Silicon experiment

Start with one model and keep its weight format fixed. Compare full KV, affine 8-bit, affine 4-bit and TurboQuant where the loader supports them. Record retrieval accuracy, generated answer quality, latency, throughput and peak memory independently.

| Example | Why use it? | 16K estimate |
| --- | --- | ---: |
| [Phi-4 Reasoning](https://dmoliveira.github.io/kv-cache-atlas/#model/phi) | Full-history attention with a large per-token cache | 10.8 GiB |
| [Qwen3-4B](https://dmoliveira.github.io/kv-cache-atlas/#model/q4) | Small dense baseline for fast iterations | 4.4 GiB |
| [Llama 3.1 8B Instruct](https://dmoliveira.github.io/kv-cache-atlas/#model/l31) | Frequent comparison model in the research | 6.2 GiB |
| [Mistral 7B Instruct v0.3](https://dmoliveira.github.io/kv-cache-atlas/#model/mi) | Starting point for [VeloxQuant-MLX](https://github.com/rajveer43/VeloxQuant-MLX) | 5.8 GiB |

Each estimate uses the selected MLX conversion plus one 16-bit KV cache. The [Mac AI Model Atlas](https://github.com/dmoliveira/local-ai-model-catalog) provides additional context for Apple Silicon checkpoints.

> [!IMPORTANT]
> A checkpoint can fit in memory while its required kernel remains unavailable. The matrix separates reported experiments, proposed controls, external ports and upstream support. The [20 synthetic checks](https://dmoliveira.github.io/kv-cache-atlas/#measurements) cover buffer layouts. The [M5 Pro results](https://dmoliveira.github.io/kv-cache-atlas/#mac) cover constrained text retrieval on three pretrained checkpoints. The [long-context run](https://dmoliveira.github.io/kv-cache-atlas/#long) adds greedy generation on one Llama checkpoint. Most other candidates remain untested.

## 🗂️ Data and methodology

The **1 January 2027 UTC** snapshot includes 235 techniques and 73 related records. The timeline is curated. The project evidence review covers links checked on 1 January 2027 UTC. The paper index is broader and includes title matches for further reading. A model mentioned in an experiment may be a control, a derivative or a simulated layout.

- [Layer precision on six documents](docs/data/depth.csv) · [96 paired comparisons](docs/data/depth-pairs.csv) · [Original and new answers](checks/reuse/DEPTH-RESULTS.md) · [Reproduce](checks/reuse/DEPTH.md)
- [Three seeds on six tasks](docs/data/seeds.csv) · [Lookup panel](docs/data/seed-lookups.csv) · [142 matched comparisons](docs/data/seed-pairs.csv) · [Protocol and commands](checks/transfer/SEEDS.md)
- [KV precision and positions](docs/data/allocation.csv) · [Attention replay](docs/data/attention.csv) · [Paired costs](docs/data/allocation-pairs.csv) · [Method and audit](checks/reuse/BUDGET.md)
- [All 16 question sets](docs/data/guides.csv) · [Paired changes and storage](checks/reuse/GUIDES.md) · [Report generator](scripts/guide_data.py)
- [Shared documents and independent questions](docs/data/reuse.csv) · [Raw answers](checks/reuse/runs/) · [Grading rules](checks/reuse/panels.py) · [Paired comparisons](checks/reuse/paired.py)
- [Question visibility and masks](docs/data/visibility.csv) · [Experiment design](checks/visibility/design.py) · [Map validation](scripts/visibility_data.py)
- [RULER and LongBench answers](docs/data/task-runs.csv) · [Pinned input sources](checks/transfer/inputs.json) · [Scoring rules](checks/transfer/protocol.py)
- [Long-context measurements](docs/data/long-summary.csv) · [Matched controls](docs/data/long-cases.csv) · [Runtime versions and GGUF hash](checks/long/manifest.json)
- [M5 Pro measurements](docs/data/mac.csv) · [Published comparisons](docs/data/benchmarks.csv) · [File manifest](checks/manifest.json)
- [Research timeline](docs/data/timeline.csv) · [Paper index](docs/data/papers.csv) · [773 GitHub references](docs/data/github.csv)
- [Inference matrix](docs/data/matrix.csv) · [Project evidence](docs/data/engines.csv) · [Per-technique test choices](docs/data/experiments.csv)
- [Additional models, trained weights and codecs](docs/data/targets.csv) · [Source gaps](https://dmoliveira.github.io/kv-cache-atlas/#gaps)
- [Model sizes and revisions](docs/data/models.csv) · [Models by study](docs/data/source-models.csv)
- [Cache buffers](docs/data/cache-checks.csv) · [Attention layouts](docs/data/layer-checks.csv) · [Methodology](https://dmoliveira.github.io/kv-cache-atlas/#about)

## 🛠️ Run or update the site

Open `docs/index.html` directly after extracting the [offline edition](https://github.com/dmoliveira/kv-cache-atlas/releases/latest). The interactive site includes its data, diagrams and fonts. Following external evidence links requires internet access.

To preview a checkout over HTTP, run `python3 -m http.server 8000 --directory docs --bind 127.0.0.1` and open [the local site](http://127.0.0.1:8000/).

For a data change, edit the source CSVs or add validated raw runs, then rebuild and verify with Python 3.10 or later.

~~~bash
python3 scripts/build.py
python3 scripts/chapters.py
python3 tests/verify.py
~~~

[Contributing](CONTRIBUTING.md) covers browser tests, visual assets and the evidence needed for a correction.

## 📦 Releases and credits

[Release notes](CHANGELOG.md) · [Download v1.18.0](https://github.com/dmoliveira/kv-cache-atlas/releases/tag/v1.18.0) · [Report an issue](https://github.com/dmoliveira/kv-cache-atlas/issues)

Thanks to the researchers and maintainers whose work is linked throughout the atlas. [Third-party notices](NOTICES.md) document the bundled fonts and external research materials.
