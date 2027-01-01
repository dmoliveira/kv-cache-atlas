# 🧭 Reproduce the 8K–64K comparison

[Interactive results](https://dmoliveira.github.io/kv-cache-atlas/#long) · [Read the tables](RESULTS.md) · [Summary CSV](../../docs/data/long-summary.csv) · [Paired answers](../../docs/data/long-cases.csv) · [Raw observations](runs/) · [Versions and hashes](manifest.json)

How much cache do you save by changing the KV format, and what happens to the answers? We ran **one Llama 3.2 1B Instruct checkpoint** on a 64 GiB Apple M5 Pro. Seven configurations each answered nine tasks after 8,192, 16,384, 32,768 and 65,536 tokens. Each long trial has a separate 1,024-token control. The 252 pairs contain 504 task attempts and 616 user turns.

Each task has just one greedy answer per configuration and length. Two conversations test recent instructions, three lookups test older records, and four tasks test elementary arithmetic and Python expressions. This is a small diagnostic. It cannot predict general model quality, performance under concurrent requests or a context limit for other models.

## 1. Pin the inputs

The [source model](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct) has 16 layers, eight KV heads per layer and 64 dimensions per head. Both engines used the same [773,025,920-byte GGUF](https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/blob/067b946cf014b7c697f3654f621d577a3e3afd1c/Llama-3.2-1B-Instruct-Q4_0.gguf) and the same llama.cpp tokenizer. The F16 and FP16 labels refer to the **cache**. The weights remain those of the quantized GGUF across all seven rows.

You need Python 3.11 or newer for the runner, the macOS C++ toolchain, compatible llama.cpp and ggml libraries under the Homebrew prefix, and Metal. We used [llama.cpp build 13368](https://github.com/ggml-org/llama.cpp/blob/7b923e60af99239b876f33c192b736623ab573cf/include/llama.h), ggml 1.3.0 and oMLX 0.8.9. The [bridge](llama_bridge.cpp) uses the extended batch API from that build. Other releases can change this interface.

[apple.sh](apple.sh) launches the Python 3.11 environment bundled with oMLX. It uses MLX 0.32.5, [MLX-LM at 0d4d3d04](https://github.com/ml-explore/mlx-lm/blob/0d4d3d04f8ab7ce4a51e7209e8615755a48ba94d/mlx_lm/models/cache.py) and MLX-VLM 0.8.1. If using your own equivalent environment, substitute `python3 checks/long/run.py mlx` for `bash checks/long/apple.sh`. Check the installed module hashes against [manifest.json](manifest.json). The scripts run inference directly in each process.

From the project root, obtain the GGUF under the terms on its model card. The archive includes no model weights. The commands below use the Hugging Face CLI. Set `model` directly if you already have the file. A different conversion will fail the runner’s SHA-256 check.

~~~bash
bash checks/long/build.sh
model="$(hf download bartowski/Llama-3.2-1B-Instruct-GGUF \
  Llama-3.2-1B-Instruct-Q4_0.gguf \
  --revision 067b946cf014b7c697f3654f621d577a3e3afd1c)"
output="$(mktemp -d dist/long.XXXXXX)"
mkdir "$output/runs"
shasum -a 256 "$model"
~~~

Expected SHA-256 is `fa0390e7c043f89ae1847bd6682d748041a99d4ef3de0e0b27d33b6af97a8be8`.

## 2. Check both loaders

[The MLX adapter](apple.py) reads the GGUF tensors, maps the Llama projections, uses adjacent-pair rotary embeddings and checks the file’s 32 rotary frequency factors. The mixed GGUF formats, including the tied embedding, can take different numerical paths in each engine. Both loaders produce 128,256 logits per prompt.

~~~bash
python3 checks/long/run.py cpp16 "$model" "$output/native.bin" --control --max 8192
bash checks/long/apple.sh "$model" "$output/apple.bin" --control --max 8192
python3 checks/long/alignment.py "$output/native.bin" "$output/apple.bin"
~~~

In the [reference check](alignment.json), the same two short prompts gave the same top token and all ten top candidates in common. Full-vector cosine similarities were 0.9999976 and 0.9999986. The maximum absolute logit differences were 0.024042 and 0.045093. This checks the short-prompt setup only. A small difference can change greedy generation later.

## 3. Run each experiment in sequence

~~~bash
for mode in cpp16 cpp8 cpp4; do
  python3 checks/long/run.py "$mode" "$model" "$output/runs/$mode.jsonl"
done
bash checks/long/apple.sh "$model" "$output/runs/mlx.jsonl"

for mode in cpp16 cpp8 cpp4; do
  python3 checks/long/run.py "$mode" "$model" "$output/runs/$mode-short.jsonl" --short
done
bash checks/long/apple.sh "$model" "$output/runs/mlx-short.jsonl" --short

python3 checks/long/verify_tokens.py "$model" --runs "$output/runs"
~~~

Each output path must be new. The runner flushes each completed row. To try one length first, add `--max 8192` to one command with a separate output path. That smaller run also reserves fewer llama.cpp slots. Use the default maximum to reproduce the published allocations.

To audit the published JSONL with the GGUF vocabulary, run `python3 checks/long/verify_tokens.py "$model"`. This rebuilds each archive and suffix, checks the prompt digest and decodes every stored output ID back to text. For verification without any model file, `python3 tests/verify.py` rebuilds the published data in memory, checks the matched inputs across configurations and grades the stored text again.

## 4. Read the results

### What changes with the cache

| Runtime | Mode | Construction | Bytes per populated token |
| --- | --- | --- | ---: |
| llama.cpp | `cpp16` | F16 keys and values | 32,768 |
| llama.cpp | `cpp8` | Q8_0 for both | 17,408 |
| llama.cpp | `cpp4` | Q4_0 for both | 9,216 |
| MLX | `mlx16` | Original FP16 prefix | 32,768 |
| MLX | `mlx8` | Affine 8-bit, groups of 64 | 17,408 |
| MLX | `mlx4` | Affine 4-bit, groups of 64 | 9,216 |
| MLX with MLX-VLM | `tq4` | TurboQuant 4-bit, seed 0 | 8,704 |

- **llama.cpp** uses Metal Flash Attention, four CPU threads and the chosen K and V formats throughout prefill. The active payload comes from 16 × 8 × 64 × 2 values per token, in blocks of 32 values. F16, Q8_0 and Q4_0 use 64, 34 and 18 bytes per block, respectively. The engine [reserved 66,048 positions](reservations.txt) including room for replies. It reserved 2,064, 1,096.5 and 580.5 MiB respectively even at the shorter stops.
- **MLX** builds one full FP16 prefix, trims unused capacity and makes three independent conversions from that state at each length. The chart sums the materialized cache objects’ `nbytes` before the question. The MLX affine and ggml formats have different layouts even where total bytes match. The [MLX-VLM TurboQuant implementation](https://github.com/Blaizzy/mlx-vlm/blob/d2fb697a2ff008f7db83daf6f8dacbba8babcf42/mlx_vlm/turboquant.py) is used through a local attention dispatcher. The run demonstrates this adapter and does not establish upstream MLX-LM support.
- **Memory** covers the active archive state alone. Excluded costs include weights, free slots, shared tables, the retained FP16 source, extra question tokens, work buffers and allocated process memory. In particular, conversion can need both the full and compressed buffers at once. A 544 MiB payload does not imply a 544 MiB peak.

### What the model sees

[The workload](tasks.py) builds one shipping archive with a fixed random seed. At each stop, three target records begin at the integer offsets for 10%, 50% and 95% of that prefix. Each length asks about a different triple. Records for the other lengths may also be present. The corresponding 1K archive keeps the target triple, relative positions and questions, with fewer background rows and no other named records. Comparing the two changes both length and distractors.

The prompt digest covers the tokenized prefix, all question suffixes and the fixed decode trace. It excludes model-generated tokens. Each independent task starts at the same prefix. A second conversational turn keeps the actual first answer, adds an end-of-turn marker and then asks about a correction or the original number. The runner trims each branch back to its starting offset.

- Numeric tasks accept the expected digits with surrounding whitespace and an optional final period. An equation can have the correct result and still miss the requested output format.
- Each Python task accepts a single expression in `x` with integer constants, parentheses, unary signs, addition, subtraction, multiplication and small integer powers. The restricted interpreter compares seven inputs (−5, −1, 0, 1, 3, 8, 13). It never executes generated Python. Assignments, function calls, markdown and explanations fail. Seven examples cannot prove algebraic equivalence.
- A conversation earns one point only when both turns pass. The maximum score is nine. The explorer labels some recognizable formatting errors separately while preserving the original score. A 24-token cap can truncate an answer. All outputs and stop reasons are retained.

### What the clocks measure

A short prompt and a 512-token chunk with a decode trace warm each runner. Prefill sums timed 512-token chunks up to each stop. Setup is the cost of converting a full MLX prefix. The zeroes for other rows mean no separate conversion. Loading and tokenization are outside the timed sections.

**Decode** uses three replays of the same 24 tokens, one synchronized forward step and an argmax per token. The reported rate is the median of the three individual rates. **Warm first token** is the median question-to-first-token latency across eleven generated turns with a populated archive. Per-turn wall time includes the first step and subsequent generation to an end token or the cap. It excludes detokenization and any extra step used to put a capped last token into the cache for a follow-up.

The [paired answers CSV](../../docs/data/long-cases.csv) stores questions, answers, timings, lengths and stop reasons as ordered JSON arrays within each CSV row. The [summary CSV](../../docs/data/long-summary.csv) preserves the three trace timings. This was a single sequential sweep on a working Mac. Runtime contention, warm-up, conversion overhead and order effects can dominate small differences. Compare each format with the 16-bit row in its own engine and repeat on your deployment before choosing a default.
