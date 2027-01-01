# 📖 Does a smaller KV cache change document answers?

[Compare answers](https://dmoliveira.github.io/kv-cache-atlas/#qa) · [CSV](../../docs/data/qa.csv) · [4B raw rows](runs/vl4-qa.jsonl) · [8B raw rows](runs/vl8-qa.jsonl)

[Follow-up at 128 tokens](EXTENDED.md) · [Inspect extra text and replay dataset limits](https://dmoliveira.github.io/kv-cache-atlas/#extended)

## Findings

Across 18 questions, the 8B split cache used **18.0% of BF16 prefix bytes**. Its mean F1 moved from 41.9796 to 41.9775. The near tie hides three gains, three losses and 12 ties. On 4B the same change cost 11.39 points. Both models saw 1,681–12,015 prefix tokens.

| Qwen3-VL | Cache | F1 / 100 | Exact / 18 | F1 higher / tied / lower vs BF16 | Output tokens | Hit 32-token cap |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 4B | BF16 | 46.23 | 3 | — | 209 | 2 |
| 4B | Uniform | 42.95 | 2 | 3 / 11 / 4 | 253 | 3 |
| 4B | Split | 34.84 | 1 | 3 / 10 / 5 | 229 | 3 |
| 8B | BF16 | 41.98 | 3 | — | 175 | 2 |
| 8B | Uniform | 40.10 | 2 | 2 / 11 / 5 | 211 | 3 |
| 8B | Split | 41.98 | 2 | 3 / 12 / 3 | 253 | 5 |

**One question can change the conclusion.** On [4B uniform](https://dmoliveira.github.io/kv-cache-atlas/#qa?model=vl4&mode=tq42&case=12), removing the Ozalj question changes the difference from −3.3 to +2.4 points. Across all 18 possible omissions, the range is −5.13 to +2.41. The split difference stays negative on 4B (−12.76 to −6.18) and spans zero on 8B (−2.05 to +1.17). These are sensitivity checks. They do not estimate population confidence intervals.

**An exact match can turn on punctuation.** For [8B MultiFieldQA question 3](https://dmoliveira.github.io/kv-cache-atlas/#qa?model=vl8&case=8), BF16 uses “Low temperature” and both compressed caches use “Low-temperature”. The scorer deletes the hyphen, joining two words. This accounts for the entire 8B exact-match difference. The scientific techniques named are the same.

| Six questions each | 4B BF16 | 4B uniform | 4B split | 8B BF16 | 8B uniform | 8B split |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qasper | 46.53 | 48.07 | 29.41 | 51.01 | 50.66 | 47.32 |
| MultiFieldQA | 54.67 | 59.96 | 54.29 | 54.10 | 48.80 | 57.78 |
| 2Wiki | 37.50 | 20.83 | 20.83 | 20.83 | 20.83 | 20.83 |

**Cost check.** The [matched export](../../scripts/qa_data.py) compares all three pairs of layouts by model, overall and by dataset. It joins on input token hashes, counts one turn per question and uses normalized exact match as the pass criterion. All 24 comparisons raised a flag in the matched efficiency evaluator. Eleven lost exact matches. The other 13 raised cost flags for output tokens or time, including individual-question regressions. No comparison added a turn. On 8B, split used 78 more output tokens overall than BF16 and hit the cap on five questions versus two. A longer-cap rerun would help separate truncation from answer quality.

The time field sums setup and answer time per question, with the prefix counted as cached. Prefill measurements repeat across the three layouts. Count them once per document and checkpoint. Other activity on the Mac makes the timings unsuitable for speed rankings.

## What changed

The [earlier position experiment](MOVE.md) asked for seven-digit values. Here the model must answer a question about a whole document. We kept the three cache layouts and replaced the synthetic prompts with the first six records in file order from each of three [LongBench v1](https://arxiv.org/abs/2308.14508) datasets. This yields 18 distinct questions and 108 generations. Each question appears in all six model and cache combinations.

| Dataset | What the reader must do | Original work |
| --- | --- | --- |
| `qasper` | Answer questions about a research paper, including when evidence is missing | [Dasigi et al., 2021](https://arxiv.org/abs/2105.03011) |
| `multifieldqa_en` | Read English documents from different domains | [Bai et al., 2023](https://arxiv.org/abs/2308.14508) |
| `2wikimqa` | Connect evidence from multiple Wikipedia passages | [Ho et al., 2020](https://arxiv.org/abs/2011.01060) |

We use the pinned [archive](https://huggingface.co/datasets/zai-org/LongBench/tree/5e628be450b7e67fb7ae6e201bd6d8f7056f7672) and [prompt templates](https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/config/dataset2prompt.json). The prefix starts with the Qwen user marker and ends after the full context. The suffix contains the rest of the template including the question, the user end marker and the assistant opening. Prefix and suffix are tokenized separately. No document is shortened. This small, ordered sample with a custom chat boundary and a common output cap cannot establish an official LongBench score.

## Scoring

[LongBench’s English QA metric](https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/metrics.py) lowercases, deletes ASCII punctuation, removes English articles and splits on whitespace. For each reference, count matching words with multiplicity. Divide twice that count by the combined prediction and reference word count. No overlap scores zero. Take the [best reference score](https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/eval.py). The CSV stores fractions and the page displays 100 times their mean. Exact match is an extra check requiring the same nonempty normalized words in order.

On [MultiFieldQA question 3](https://dmoliveira.github.io/kv-cache-atlas/#qa?model=vl4&case=8), both 4B answers mention scanning tunneling microscopy and spectroscopy. BF16 combines the abbreviations and scores 80.0. Split places them separately and scores 62.5. By contrast, on [2Wiki question 1](https://dmoliveira.github.io/kv-cache-atlas/#qa?model=vl4&case=12), BF16 gives the reference birthplace, Ozalj. Uniform gives Gyulafehérvár, Transylvania and Split gives Hungary. Inspect the text alongside the metric.

## Engine compatibility

| Runtime | Evidence | How far the comparison transfers |
| --- | --- | --- |
| [MLX-VLM 0.8.1](https://github.com/Blaizzy/mlx-vlm/blob/v0.8.1/mlx_vlm/turboquant.py#L6322-L6358) | **Measured** on Apple silicon | [Construct one cache per layer](measure_budget.py#L46-L55), then [apply the schedule](measure_depth.py). The Atlas runner selects the widths. The package implements the codec. |
| [MLX Swift LM](https://github.com/ml-explore/mlx-swift-lm/blob/e1862000dc1abe22317b907bf56ca84e1d23ee01/Libraries/MLXLMCommon/TurboQuantKVCache.swift#L716-L730) | **Port candidate** with separate key and value widths | The initializer defaults to seed 42. Set zero explicitly, implement the layer schedule and check the resulting bytes and decoded tokens. Equal seeds across languages do not guarantee equal rotations. |
| [vLLM named presets](https://docs.vllm.ai/en/latest/api/vllm/model_executor/layers/quantization/turboquant/) | **Related backend** | K8/V4, K4/V4, K3/V4 and K3/V3 presets differ from the V2 layouts here. Check layer exclusions before comparing memory. |
| [TensorRT-LLM cold pages](https://github.com/NVIDIA/TensorRT-LLM/pull/22095) | **Different storage stage** | Track compressed page size and restore latency separately from active decode. |

The installed `mlx_vlm/turboquant.py` matched the release tag and the [0.8.1 Python wheel](https://pypi.org/project/mlx-vlm/0.8.1/#files) byte for byte. Its SHA-256 was `7ea10cdb828b44f52dc53dff61a93ae86e6e88e4df145b39a2e3b10b39ccf85c`. We used the bundled Python runtime from oMLX and called MLX-VLM directly. We did not benchmark the oMLX server.

## Reproduce

Use the [pinned 4B](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) and [8B](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457) Qwen3-VL Instruct checkpoints, both with 4-bit weights. The [manifest](../manifest.json) pins the tokenizer, configuration and weight files. The run used the [same Metal runtime](../transfer/README.md#reproduce) on a 64 GiB Apple M5 Pro, 1 January 2027 UTC.

Run from the repository root with Python 3.11 or newer for preparation. Set `VL4_DIR` and `VL8_DIR` to the checkpoint directories. Use an unused output folder. The preparation command checks the [source hashes](../transfer/inputs.json) and the final prompt digest. It requires only two files from the earlier study.

~~~bash
set -eu
dir=dist/qa-inputs
mkdir -p "$dir"
python3 - "$dir" <<'PY'
import json, subprocess, sys
from pathlib import Path
spec = json.loads(Path("checks/transfer/inputs.json").read_text())
for name in ("data.zip", "dataset2prompt.json"):
    dest = Path(sys.argv[1]) / name
    if not dest.exists():
        subprocess.run(["curl", "-fLsS", "--retry", "2", spec[name]["source"], "-o", dest], check=True)
PY
python3 checks/reuse/document_qa.py "$dir" "$dir/qa.json"
p=/Applications/oMLX.app/Contents/Resources/Python
for key in vl4 vl8; do
  model="$VL4_DIR"
  if [ "$key" = vl8 ]; then model="$VL8_DIR"; fi
  output="$dir/$key-qa.jsonl"
  bash checks/reuse/apple.sh --qa "$key" "$model" "$dir/qa.json" "$output"
  PYTHONPATH="$p/framework-mlx-base/lib/python3.11/site-packages" \
    "$p/cpython-3.11/bin/python3" -B checks/reuse/audit_qa.py "$key" "$model" "$dir/qa.json" "$output"
done
python3 scripts/export_seed_pairs.py --qa dist/qa-pairs
~~~

The last command exports the published runs. To audit those runs without generating new answers, pass the corresponding `checks/reuse/runs/$key-qa.jsonl` to `audit_qa.py`. It needs only the tokenizer file from each checkpoint.

Each checkpoint starts with an excluded two-token warmup per layout. The text decoder prefills each document once in BF16 in 512-token chunks. Rotate BF16, uniform and split by the document index modulo three. Each layout sees an independent branch. Decode greedily until token 151645 or 151643 or 32 output tokens, excluding stop tokens from the answer. A capped response may be incomplete.

Uniform uses K4/V2 throughout. Split uses K4/V2 for layers 0–17 and K3/V2 for 18–35. Both use seed zero. Including metadata, each head per token averages 512 bytes for BF16, 100 for uniform and 92 for split. These are stored prefix tensors only. During conversion the reference prefix remains allocated. Model weights, temporary buffers and peak application memory are separate.
