# Credits and third-party notices

The atlas links to work by its original researchers, publishers and software maintainers. Research papers, external code, model weights and associated trademarks remain subject to their respective terms. The atlas contains metadata, links, original summaries and test observations. It does not distribute model weights.

## Data sources

- Paper records link to arXiv, OpenReview and PMLR. See the [paper index](docs/data/papers.csv) and [chronology](docs/data/timeline.csv) for individual references.
- The [GitHub reference table](docs/data/github.csv) includes code, pull requests and engineering documentation.
- Model records draw on [Mac AI Model Atlas](https://github.com/dmoliveira/local-ai-model-catalog) and publicly visible Hugging Face metadata. The [model table](docs/data/models.csv) identifies repository revisions, and [test configuration metadata](checks/configs.json) records the model dimensions used for the five synthetic layer checks.
- The [document QA pilot](checks/reuse/QA.md) uses short questions and reference answers from LongBench v1 samples of [Qasper](https://arxiv.org/abs/2105.03011), [MultiFieldQA](https://arxiv.org/abs/2308.14508) and [2WikiMultiHopQA](https://arxiv.org/abs/2011.01060). Retrieve the source documents separately. Dataset terms continue to apply.
- The [Mac sample protocol](checks/transfer/README.md) credits [NVIDIA RULER](https://github.com/NVIDIA/RULER), [lighteval’s Qwen generation](https://huggingface.co/datasets/lighteval/RULER-8192-Qwen-3) and [LongBench](https://github.com/THUDM/LongBench). Original datasets are fetched separately under their respective terms. The release includes identifiers, short reference answers, model continuations and measurements.
- The [question visibility experiment](checks/visibility/README.md) uses a subset of the same tasks. Its design draws on [SnapKV](https://arxiv.org/abs/2404.14469) and the [matched-budget audit](https://arxiv.org/abs/2607.11942).
- The [cache reuse experiment](checks/reuse/README.md), [layer placement study](checks/reuse/DEPTH.md) and [fact rotation study](checks/reuse/MOVE.md) derive additional questions from lighteval RULER documents. The run logs include short keys, reference numbers and model outputs. Full prompts and weights stay outside the repository.
- The GitHub mark links to the project on GitHub. Listing a project or organization does not imply endorsement.

## Fonts

The fonts are served locally under the SIL Open Font License 1.1.

- [Manrope](https://github.com/google/fonts/tree/main/ofl/manrope) · [License and attribution](docs/assets/fonts/OFL-Manrope.txt)
- [IBM Plex Mono](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) · [License and attribution](docs/assets/fonts/OFL-IBMPlexMono.txt)
