"""Match the output-budget reruns against the original, independent 32-token runs."""

import json

from depth_data import PROMPT, ROOT, rows_from, validate_decode

# isort: split
from document_qa import EXTENDED, RETEST, grade
from move import MODES

# LongBench v1 config/dataset2maxlen.json
BUDGET = {"qasper": 128, "multifieldqa_en": 64, "2wikimqa": 32}


def extended_data(original):
    assert tuple(sorted({r["index"] for r in original if r["stop"] == "cap"})) == RETEST
    pairs = []
    for model in ("vl4", "vl8"):
        rows = rows_from(ROOT, model + "-extended")
        decodes = json.loads((ROOT / "runs" / (model + "-replay.json")).read_text())
        base = [r for r in original if r["model"] == model and r["index"] in RETEST]
        prefill = {}
        for a, b, (index, mode, text) in zip(base, rows, decodes, strict=True):
            for k in (
                *PROMPT,
                "model",
                "index",
                "mode",
                "order",
                "asked",
                "dataset",
                "sample",
                "query",
                "cache_bytes",
                "sign_hashes",
            ):
                assert a[k] == b[k]
            assert (index, mode) == (b["index"], b["mode"])
            stats = b["prefill_ms"], b["prefill_peak"]
            assert prefill.setdefault(index, stats) == stats
            validate_decode(b, a["sign_hashes"], limit=EXTENDED)
            assert grade(b["response"], b["target"]) == (b["score"], b["exact"])
            assert b["tokens"][:32] == a["tokens"]
            if a["stop"] == "eog":
                assert a["response"] == b["response"]
            if len(b["tokens"]) <= 64:
                assert text == b["response"]
            limit = BUDGET[a["dataset"]]
            source = {32: a["response"], 64: text, 128: b["response"]}[limit]
            score, exact = grade(source, a["target"])
            pair = {
                k: a[k]
                for k in (
                    "model",
                    "dataset",
                    "index",
                    "sample",
                    "query",
                    "target",
                    "mode",
                    "seed",
                    "prefix",
                    "question",
                    "input_sha256",
                    "cache_bytes",
                )
            }
            for name, r in (("short", a), ("long", b)):
                for k in ("response", "score", "exact", "wall_ms", "setup_ms", "stop"):
                    pair[name + "_" + k] = r[k]
                pair[name + "_tokens"] = len(r["tokens"])
            pair.update(
                source_limit=limit,
                source_response=source,
                source_score=score,
                source_exact=exact,
                source_tokens=min(limit, len(b["tokens"])),
            )
            pairs.append(pair)
    assert len(pairs) == 36
    return pairs


def extended_pairs(rows):
    for model in ("vl4", "vl8"):
        for mode in MODES:
            subset = [r for r in rows if r["model"] == model and r["mode"] == mode]
            seed = subset[0]["seed"]
            meta = {
                "model": model,
                "panel": mode,
                "baseline": 32,
                "candidate": 128,
                "baseline_seed": seed,
                "candidate_seed": seed,
            }
            runs = {}
            for side, arm in (("baseline", "short"), ("candidate", "long")):
                runs[side] = [
                    {
                        "task_id": r["input_sha256"],
                        "passed": bool(r[arm + "_exact"]),
                        "turns": 1,
                        "prompt_tokens": r["prefix"] + r["question"],
                        "cached_prompt_tokens": r["prefix"],
                        "completion_tokens": r[arm + "_tokens"],
                        "elapsed_seconds": (r[arm + "_wall_ms"] + r[arm + "_setup_ms"])
                        / 1000,
                    }
                    for r in subset
                ]
            yield meta, runs
