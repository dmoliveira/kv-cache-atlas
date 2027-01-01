<p align="center">
  <a href="https://dmoliveira.github.io/kv-cache-atlas/">
    <img src="docs/assets/banner.png" width="100%" alt="KV Cache Atlas — a field guide to how language models store, compress and reuse context">
  </a>
</p>

<p align="center">
  <a href="https://dmoliveira.github.io/kv-cache-atlas/"><img alt="Explore the atlas on GitHub Pages" src="docs/assets/badge-pages.svg"></a>
  <a href="https://github.com/dmoliveira/kv-cache-atlas/releases/tag/v1.1.0"><img alt="Release v1.1.0" src="docs/assets/badge-release.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#timeline?kind=Technique"><img alt="188 techniques" src="docs/assets/badge-techniques.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#papers"><img alt="1,184 indexed papers" src="docs/assets/badge-papers.svg"></a>
  <a href="https://dmoliveira.github.io/kv-cache-atlas/#checks"><img alt="20 synthetic checks passed" src="docs/assets/badge-checks.svg"></a>
</p>

<p align="center">
  <strong><a href="https://dmoliveira.github.io/kv-cache-atlas/">🌐 Open the atlas</a></strong>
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
| What do the numbers show? | [11 interactive comparisons](https://dmoliveira.github.io/kv-cache-atlas/#results) · [20 Mac checks](https://dmoliveira.github.io/kv-cache-atlas/#measurements) · [All 256 findings](https://dmoliveira.github.io/kv-cache-atlas/#findings) |
| What changed between 2017 and 2026? | [256 chronological entries](https://dmoliveira.github.io/kv-cache-atlas/#timeline) · [24 essential reads](https://dmoliveira.github.io/kv-cache-atlas/#timeline?essential=1) |
| Which engines actually include a method? | [44 engines and libraries](https://dmoliveira.github.io/kv-cache-atlas/#engines) · [Upstream vLLM examples](https://dmoliveira.github.io/kv-cache-atlas/#timeline?engine=vLLM&status=Upstream) |
| What did researchers evaluate? | [90 source model groups](https://dmoliveira.github.io/kv-cache-atlas/#sources) · [1,184 paper records](https://dmoliveira.github.io/kv-cache-atlas/#papers) |
| What could fit on a 64 GiB Mac? | [85 checkpoint records](https://dmoliveira.github.io/kv-cache-atlas/#models?ctx=16&budget=40) · [MLX adaptations](https://dmoliveira.github.io/kv-cache-atlas/#timeline?kind=Technique&route=MLX+adaptation) |
| What should I measure next? | [Experiment matrix](docs/data/experiments.csv) · [Synthetic checks](checks/README.md) |

## 📊 Benchmark results

[Explore the results](https://dmoliveira.github.io/kv-cache-atlas/#results) or [download the 103 rows](docs/data/benchmarks.csv). Choose a configuration to see how both metrics change against the same test’s baseline. Every chart includes the model, test conditions, limitations and primary source.

[![TurboQuant in vLLM with paired bars for KV slot bytes and GSM8K accuracy across five configurations](research/results.png)](https://dmoliveira.github.io/kv-cache-atlas/#results)

| Question | What the source reports |
| --- | --- |
| [Does perfect retrieval guarantee reasoning accuracy?](https://dmoliveira.github.io/kv-cache-atlas/#results) | In [vLLM’s Qwen3-4B tests](https://github.com/vllm-project/vllm/pull/38479), every preset passed 77 retrieval probes. GSM8K accuracy fell from 90% to 72% with the 104-byte preset. |
| [Does less stored KV always lower peak memory?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=peak) | At 4,096 tokens, adding 3-bit compression to eviction reduced stored KV from 34.1 to 18.2 MB. The peak increase rose from 804 to 851 MB in [this MLX implementation](https://arxiv.org/pdf/2612.46622#page=11). |
| [How much did layer sharing save?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=lastkv) | [LastKV-Qwen4-Preview](https://zefancai.com/en/blog/lastkv/) used 2 instead of 20 KiB per completed historical token for global KV. The 16-suite mean changed from 64.9% to 62.0%. |
| [How does the KVBits result vary by model?](https://dmoliveira.github.io/kv-cache-atlas/#results?study=kvbits) | On [eight LongBench tasks](https://github.com/hashgrid-labs/kvbits/blob/26adf82481986156c77b9662a2998fd4db393a5a/README.md), the difference from BF16 was −0.40 points for Qwen3-4B and +0.29 for Qwen3-32B. The larger model used different templates on two tasks. |

Compare numbers within each setting. Other models, tasks and hardware can give different results. The [Mac checks](https://dmoliveira.github.io/kv-cache-atlas/#measurements) cover synthetic buffer sizes and attention layouts only.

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

## 🍎 A first Apple Silicon experiment

Start with one model and keep its weight format fixed. Compare full KV, affine 8-bit, affine 4-bit and TurboQuant where the loader supports them. Record retrieval accuracy, generated answer quality, latency, throughput and peak memory independently.

| Example | Why use it? | 16K estimate |
| --- | --- | ---: |
| [Phi-4 Reasoning](https://dmoliveira.github.io/kv-cache-atlas/#model/phi) | Full-history attention with a large per-token cache | 10.8 GiB |
| [Qwen3-4B](https://dmoliveira.github.io/kv-cache-atlas/#model/q4) | Small dense baseline for fast iterations | 4.4 GiB |
| [Llama 3.1 8B Instruct](https://dmoliveira.github.io/kv-cache-atlas/#model/l31) | Frequent comparison model in the research | 6.2 GiB |
| [Mistral 7B Instruct v0.3](https://dmoliveira.github.io/kv-cache-atlas/#model/mi) | Starting point for [VeloxQuant-MLX](https://github.com/rajveer43/VeloxQuant-MLX) | 5.8 GiB |

Each estimate uses the selected MLX conversion plus one 16-bit KV cache. The [Mac AI Model Atlas](https://github.com/dmoliveira/local-ai-model-catalog) provides additional context for Apple Silicon checkpoints.

> [!IMPORTANT]
> A checkpoint can fit in memory while its required kernel remains unavailable. The matrix separates reported experiments, proposed controls, external ports and upstream support. All 20 local checks used synthetic inputs or randomly initialized attention modules. Full-model performance and quality were not benchmarked for this release.

## 🗂️ Data and methodology

The **31 December 2026 UTC** snapshot includes 188 techniques and 68 related records. The timeline is curated. The paper index is broader and includes title matches for further reading. A model mentioned in an experiment may be a control, a derivative or a simulated layout.

- [Research timeline](docs/data/timeline.csv) · [Paper index](docs/data/papers.csv) · [GitHub references](docs/data/github.csv)
- [Implementation evidence](docs/data/engines.csv) · [Per-technique test choices](docs/data/experiments.csv)
- [Model sizes and revisions](docs/data/models.csv) · [Models by study](docs/data/source-models.csv)
- [Cache buffers](docs/data/cache-checks.csv) · [Attention layouts](docs/data/layer-checks.csv) · [Methodology](https://dmoliveira.github.io/kv-cache-atlas/#about)

## 🛠️ Run or update the site

Open `docs/index.html` directly after extracting the [offline edition](https://github.com/dmoliveira/kv-cache-atlas/releases/latest). The interactive site includes its data, diagrams and fonts. Following external evidence links requires internet access.

To preview a checkout over HTTP, run `python3 -m http.server 8000 --directory docs --bind 127.0.0.1` and open [the local site](http://127.0.0.1:8000/).

For a data change, edit the public CSVs, then rebuild and verify with Python 3.10 or later.

~~~bash
python3 scripts/build.py
python3 scripts/chapters.py
python3 tests/verify.py
~~~

[Contributing](CONTRIBUTING.md) covers browser tests, visual assets and the evidence needed for a correction.

## 📦 Releases and credits

[Release notes](CHANGELOG.md) · [Download v1.1.0](https://github.com/dmoliveira/kv-cache-atlas/releases/tag/v1.1.0) · [Report an issue](https://github.com/dmoliveira/kv-cache-atlas/issues)

Thanks to the researchers and maintainers whose work is linked throughout the atlas. [Third-party notices](NOTICES.md) document the bundled fonts and external research materials.
