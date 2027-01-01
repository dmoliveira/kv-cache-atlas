# Contributing

Corrections and new entries are welcome. Start with a [GitHub issue](https://github.com/dmoliveira/kv-cache-atlas/issues) or a pull request.

## Research changes

1. Link a primary source and identify the event date. Separate an initial submission from a later benchmark, checkpoint or merge.
2. Describe the mechanism, model, baseline and measurement unit. Distinguish KV memory, total memory, prefill, decode and throughput at different batch sizes.
3. Link the implementing code. Identify forks, adapters and research runtimes separately from upstream merges. An open proposal alone does not demonstrate release support.
4. Identify the original study model and any proposed alternative. Pin new checkpoints to their exact public repository revision. Use a blank estimate when the layout cannot be justified.
5. Check redistribution rights and keep private inventories, personal directories, credentials, generated model weights and full paper texts out of submissions.

## Data structure

The ten CSV files in [docs/data](docs/data/) are the editable sources. Preserve the column order or update the corresponding parser. The permanent entry ID joins the timeline, experiments and source-model records. Timeline numbers are sequential and also connect the engine map and related entries. Model keys join the experiment rows to the model inventory. Store dates as YYYY-MM-DD.

### Benchmark comparisons

Edit [benchmarks.csv](docs/data/benchmarks.csv) to add a comparison. Use one study ID per pair of metrics and a timeline ID for the underlying work. Include the exact paper table or project report. State whether values are measured, nominal or estimated and describe what the reported unit includes.

Start each setting with exactly one reference row marked `yes`, followed by the alternatives marked `no`. Rows in a setting share a model, conditions and interpretation. Keep the published number of decimals. Name equivalent variants consistently across settings so that changing the model preserves the selection. Keep the study, setting and variant order stable for existing shared URLs.

Verify both the individual values and the change from the reference. The charts show absolute differences for percentage scores, points and perplexity and relative changes for other units. Keep synthetic local results in the separate cache and layer datasets.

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

To update the diagrams, edit and run the art generator. Recreate the PNG banner and previews for the memory lab and benchmark results after a design change.

~~~bash
python3 scripts/art.py
node scripts/visuals.cjs
~~~

GitHub Pages serves the docs folder on main. Check the published site with the same browser suite after deployment.

~~~bash
ATLAS_URL=https://dmoliveira.github.io/kv-cache-atlas/ node tests/browser.cjs
~~~

The [optional Apple Silicon checks](checks/) are separate from browser and data verification.
