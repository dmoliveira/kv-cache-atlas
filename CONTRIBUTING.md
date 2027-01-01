# Contributing

Corrections and new entries are welcome. Start with a [GitHub issue](https://github.com/dmoliveira/kv-cache-atlas/issues) or a pull request.

## Research changes

1. Link a primary source and identify the event date. Separate an initial submission from a later benchmark, checkpoint or merge.
2. Describe the mechanism, model, baseline and measurement unit. Distinguish KV memory, total memory, prefill, decode and throughput at different batch sizes.
3. Link the implementing code. Identify forks, adapters and research runtimes separately from upstream merges. An open proposal alone does not demonstrate release support.
4. Identify the original study model and any proposed alternative. Pin new checkpoints to their exact public repository revision. Use a blank estimate when the layout cannot be justified.
5. Check redistribution rights and keep private inventories, personal directories, credentials, generated model weights and full paper texts out of submissions.

## Data structure

Eleven CSV files in [docs/data](docs/data/) are editable sources. The [build script](scripts/build.py) generates the matrix, benchmark CSVs from local observations, accompanying reports and [catalog.js](docs/catalog.js). Preserve the column order or update the corresponding parser. The permanent entry ID joins the timeline, experiments and source-model records. Timeline numbers are sequential and also connect the engine map and related entries. Model keys join the experiment rows to the model inventory. Store dates as YYYY-MM-DD.

### Engine and model evidence

- Add one row per project and timeline ID to [engines.csv](docs/data/engines.csv). Keep the timeline number, name and evidence summary in sync. For techniques, include a direct implementation or interface URL, review date and concrete test instructions or missing steps. Prefer a commit permalink. Add cited GitHub URLs to [github.csv](docs/data/github.csv).
- Use **Upstream** for the project's own implementation, **Model support** for a model class or operator and **Library** for an exposed library method. Mark forks and plugins as **External integration**, modified methods as **Adaptation** and reference experiments as **Research code**. Explain any difference from the original paper.
- Use **Reported experiment** when a paper names a project but the relevant public implementation has not been verified. Cite the primary report and explain the precise scope. This status does not count as an implementation.
- Use **Related feature** for a component, **Unmerged proposal** for an unmerged request and **Port candidate** for a possible port with a documented interface and a specific missing step. Leave unreviewed pairs absent. The export fills these cells with **Unknown**. Evidence for one project cannot establish support in another.
- Keep study models separate from proposed Mac choices. Link each choice in [experiments.csv](docs/data/experiments.csv) to a pinned [model](docs/data/models.csv). Identify controls explicitly. Add matching base models, codecs, trained weights and study checkpoints to [targets.csv](docs/data/targets.csv) with the exact revision, access conditions and evidence for the pairing.
- Recheck the source gaps, filters, summary counts and screenshot previews after changing coverage. A single integration can appear under both the host runtime and the external library. Count unique techniques when reporting coverage.

For each new reference file, identify its role. A related family, independent experiment or architecture reference can be valuable even if the exact original weights remain unknown. List access limits and include a revision link. Document control-only second choices in the last column of the experiments CSV.

### M5 Pro measurements

The [replay guide](checks/README.md) documents the procedure and limitations. Keep fresh runs in `dist/` until reviewed. Preserve the published [JSONL](checks/runs/) and [checkpoint manifest](checks/manifest.json) when adding a new cohort. Extend [the validator](scripts/bench_data.py) for new shapes or modes. Record hardware, runtime versions and adapters. Require matched token digests, the complete order of policies and all misses. Separate prefill, conversion and decode costs. Never add local paths or model weights to the repository.

For [long-context runs](checks/long/README.md), retain the original JSONL, model manifest, reservation evidence and alignment report. Check both lengths for every pair and record changes in the task generator separately from new measurements. Keep raw responses, including formatting failures. The build verifies token digests across policies, grades each answer again and derives `docs/data/long-summary.csv`, `docs/data/long-cases.csv`, the web data and `checks/long/RESULTS.md`. The generated files should always match the raw observations.

For the [sampled RULER and LongBench tasks](checks/transfer/README.md), preserve source revisions, file digests, indices and the original token sequences. Keep any changes to the answer limit in a separate cohort. The [validator](scripts/transfer_data.py) checks the shared prefix, retained bytes, policy order and generated tokens before combining results in [task-runs.csv](docs/data/task-runs.csv). The `output_limit` field distinguishes the repeat from the original observation.

For the [seed comparison](checks/transfer/SEEDS.md), preserve each output, the effective sign vector digests and the original response limits. Keep the six-task and lookup panels separate. Run the offline tokenizer audit and [export matched comparisons](scripts/export_seed_pairs.py) before interpreting changes in full credit, tokens or turns.

For [question visibility](checks/visibility/README.md), keep the next-question pairing within each task and store both budgets from one ranking. The [validator](scripts/visibility_data.py) checks mask totals, position bounds, target counts and the paired input identity. Regenerate the CSV and report with the standard build. A new probe or model needs its own source rows. Keep different revisions of a checkpoint separate in the reference browser.

For [shared documents](checks/reuse/README.md), keep question identities and guide membership separate. In the [eight-question experiment](checks/reuse/BUDGET.md), only A–D enter selection. Preserve the session and raw output for every answer. The [validator](scripts/allocation_data.py) rebuilds [scores](docs/data/allocation.csv), [attention diagnostics](docs/data/attention.csv) and [matched costs](docs/data/allocation-pairs.csv) from those logs. Keep calculated storage expectations separate from generated answers. After changing rank logic or the shuffled control, run `python3 checks/reuse/test_budget.py` with NumPy.

### Benchmark comparisons

Edit [benchmarks.csv](docs/data/benchmarks.csv) to add a comparison. Use one study ID per pair of metrics and a timeline ID for the underlying work. Include the exact paper table or project report. State whether values are measured, nominal or estimated and describe what the reported unit includes.

Start each setting with exactly one reference row marked `yes`, followed by the alternatives marked `no`. Rows in a setting share a model, conditions and interpretation. Keep the published number of decimals. Name equivalent variants consistently across settings so that changing the model preserves the selection. Keep the study, setting and variant order stable for existing shared URLs.

Verify both the individual values and the change from the reference. The charts show absolute differences for percentage scores, points, cells won and perplexity and relative changes for other units. Keep synthetic local results in the separate cache and layer datasets.

## Build and test

Use Python 3.10+ to rebuild the offline catalog and year chapters. The data pipeline uses the standard library.

~~~bash
python3 scripts/build.py
python3 scripts/chapters.py
python3 tests/verify.py
~~~

For browser checks and graphical previews, install Playwright and Chromium locally. The website itself requires neither package.

~~~bash
npm install --no-save --package-lock=false playwright@1.61.1
npx playwright install chromium
node tests/browser.cjs
~~~

To update the diagrams, edit and run the art generator. Recreate the PNG banner and previews for the inference matrix, memory lab and benchmark results after a design change.

~~~bash
python3 scripts/art.py
node scripts/visuals.cjs
~~~

GitHub Pages serves the docs folder on main. Check the published site with the same browser suite after deployment.

~~~bash
ATLAS_URL=https://dmoliveira.github.io/kv-cache-atlas/ node tests/browser.cjs
~~~

The [optional Apple Silicon checks](checks/) are separate from browser and data verification.
