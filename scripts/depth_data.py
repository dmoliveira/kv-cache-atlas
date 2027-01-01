"""Validate every layer schedule and pair answers only within each document split."""

import csv
import io
import json
import math
import re

from reuse_data import (
    CHECKPOINTS,
    HEADS,
    LIMIT,
    ROOT,
    STOP,
    first_number,
    numeric_answer,
)
from seed_data import rows_from

# reuse_data adds the experiment modules to the import path.
# isort: split
from depth import (
    BANDS,
    DOCS,
    GROUPS,
    LAYERS,
    SCHEDULES,
    UNIFORM,
    order,
    questions,
    select_layout,
    size_per_head,
)
from field_stop import replay

REFERENCES = {84: "tq32", 92: "tq42"}
QUESTIONS = 8
IDENTITY = ("model", "index", "asked", "mode")
PROMPT = ("key", "target", "prefix", "question", "prefix_sha256", "input_sha256")
NAMES = {"full": "BF16", "tq2": "K2 / V2", "tq32": "K3 / V2", "tq42": "K4 / V2"}


def validate_decode(r, signs, *, field_stop=False, limit=LIMIT):
    m = r["mode"]
    is_full = m == "full"
    layout = "BF16" if is_full else "".join(map(str, SCHEDULES[m]))
    assert r["key_bits"] == layout and r["value_bits"] == (16 if is_full else 2)
    assert r["seed"] == (None if is_full else 0)
    assert r["sign_hashes"] == ([] if is_full else signs)
    assert r["cache_bytes"] == r["prefix"] * HEADS * LAYERS * size_per_head(m)
    assert 0 < r["cache_bytes"] < r["prefill_peak"]
    assert all(
        0 < r[k] < math.inf for k in ("prefill_ms", "setup_ms", "first_ms", "wall_ms")
    )
    assert r["first_ms"] <= r["wall_ms"]
    assert r["cap"] == limit and len(r["tokens"]) <= limit
    assert not STOP.intersection(r["tokens"])
    assert r["stop"] == (
        "field" if field_stop else "cap" if len(r["tokens"]) == limit else "eog"
    )
    for f in ("input_sha256", "prefix_sha256"):
        assert re.fullmatch(r"[0-9a-f]{64}", r[f])


def validate(r, signs, *, field_stop=False):
    validate_decode(r, signs, field_stop=field_stop)
    assert r["score"] == int(first_number(r["response"]) == r["target"])
    assert r["numeric_score"] == int(numeric_answer(r["response"]) == r["target"])


def depth_data(allocation, seeds):
    locations = json.loads((ROOT / "positions.json").read_text())
    assert len(locations) == 48
    source = {
        tuple(r[f] for f in IDENTITY): r
        for r in allocation["rows"]
        if r["mode"] in UNIFORM
    }
    signs = next(r["sign_hashes"] for r in seeds["rows"] if r["seed"] == 0)
    assert len(signs) == 2
    rows, chosen, prompts = [], {}, {}
    for key in CHECKPOINTS:
        samples = rows_from(ROOT, key + "-depth")
        seq = iter(samples)
        for split, indices in DOCS.items():
            for i in indices:
                doc = None
                for position, m in enumerate(order(i)):
                    setup = None
                    for j in questions(i, position):
                        r = next(seq)
                        identity = (key, i, j, m)
                        assert tuple(r[f] for f in IDENTITY) == identity
                        assert r["order"] == position
                        validate(r, signs)
                        current = (
                            r["prefill_ms"],
                            r["prefill_peak"],
                            r["prefix_sha256"],
                            r["prefix"],
                        )
                        if doc is None:
                            doc = current
                        if setup is None:
                            setup = r["setup_ms"]
                        assert doc == current and setup == r["setup_ms"]
                        prompt = tuple(r[f] for f in PROMPT)
                        assert prompts.setdefault((i, j), prompt) == prompt
                        old = source.pop(identity, None)
                        assert bool(old) == (split == "original" and m in UNIFORM)
                        if old:
                            assert all(old[f] == r[f] for f in (*PROMPT, "cache_bytes"))
                        digest, target, start = locations[r["input_sha256"]]
                        assert (digest, target) == (r["prefix_sha256"], r["target"])
                        assert type(start) is int and 0 <= start < r["prefix"]
                        rows.append(
                            dict(
                                r,
                                split=split,
                                target_token=start,
                                **replay(r),
                                finished_hit=int(
                                    r["numeric_score"] and r["stop"] == "eog"
                                ),
                                bytes_per_head=size_per_head(m),
                                repeat_match=old["tokens"] == r["tokens"]
                                if old
                                else None,
                            )
                        )
        assert next(seq, None) is None and len(samples) == 768
        chosen[key] = {str(size): select_layout(samples, size) for size in GROUPS}
    assert not source and len(prompts) == 48
    for index in (0, 1, 5):
        assert len({v[index] for v in prompts.values()}) == 48
    assert len({v[4] for v in prompts.values()}) == 6
    modes = {
        m: {
            "name": NAMES[m] if m in UNIFORM else BANDS[m.split("-")[0]][0],
            "keys": keys,
            "size": size_per_head(m),
        }
        for m, keys in SCHEDULES.items()
    }
    return {
        "rows": rows,
        "chosen": chosen,
        "modes": modes,
        "groups": GROUPS,
        "refs": REFERENCES,
    }


def comparisons():
    """Reference first. Include complementary placements and upgrades in place."""
    for size, modes in GROUPS.items():
        for m in modes:
            yield "uniform", REFERENCES[size], m
        for a, b in zip(modes[::2], modes[1::2], strict=True):
            yield "complement", a, b
    for a, b in zip(GROUPS[84], GROUPS[92], strict=True):
        yield "upgrade", a, b


def measure(r):
    return {
        "task_id": r["input_sha256"],
        "passed": bool(r["numeric_score"]),
        "turns": 1,
        "prompt_tokens": r["prefix"] + r["question"],
        "cached_prompt_tokens": r["prefix"],
        "completion_tokens": len(r["tokens"]),
        "elapsed_seconds": (r["setup_ms"] / QUESTIONS + r["wall_ms"]) / 1000,
    }


def depth_pairs(data):
    table = {tuple(r[k] for k in IDENTITY): r for r in data["rows"]}
    for key in CHECKPOINTS:
        for panel, indices in DOCS.items():
            for test, a, b in comparisons():
                runs = {}
                summary = {
                    "model": key,
                    "panel": panel,
                    "test": test,
                    "baseline": a,
                    "baseline_seed": 0,
                    "candidate": b,
                    "candidate_seed": 0,
                    "prompts": QUESTIONS * len(indices),
                    "baseline_bytes_per_head": size_per_head(a),
                    "candidate_bytes_per_head": size_per_head(b),
                }
                for side, m in (("baseline", a), ("candidate", b)):
                    answers = [
                        table[key, i, j, m] for i in indices for j in range(QUESTIONS)
                    ]
                    cases = runs[side] = list(map(measure, answers))
                    for f in (
                        "passed",
                        "turns",
                        "completion_tokens",
                        "elapsed_seconds",
                    ):
                        summary[side + "_" + f] = round(sum(r[f] for r in cases), 6)
                    summary[side + "_finished"] = sum(
                        r["finished_hit"] for r in answers
                    )
                    summary[side + "_strict"] = sum(r["score"] for r in answers)
                diff = []
                longer = slower = 0
                for x, y in zip(runs["baseline"], runs["candidate"], strict=True):
                    assert x["task_id"] == y["task_id"]
                    longer += y["completion_tokens"] > x["completion_tokens"]
                    slower += round(y["elapsed_seconds"] - x["elapsed_seconds"], 9) > 0
                    diff.append(int(y["passed"]) - int(x["passed"]))
                summary.update(
                    gains=diff.count(1),
                    losses=diff.count(-1),
                    prompts_with_more_output_tokens=longer,
                    prompts_with_more_elapsed_time=slower,
                )
                yield summary, runs


def depth_csv(data, pairs=False):
    stream = io.StringIO()
    if pairs:
        rows = [s for s, _ in depth_pairs(data)]
    else:
        rows = [
            dict(
                r,
                tokens=json.dumps(r["tokens"]),
                sign_hashes=json.dumps(r["sign_hashes"]),
                selected=r["mode"] in data["chosen"][r["model"]].values(),
                completion_tokens=len(r["tokens"]),
                response=json.dumps(r["response"], ensure_ascii=False),
            )
            for r in data["rows"]
        ]
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def web_data(data):
    """Keep long digests and token lists in the downloads."""
    keep = (
        *IDENTITY,
        "key",
        "target",
        "response",
        "prefix",
        "stop",
        "score",
        "numeric_score",
        "finished_hit",
        "target_token",
        "field_value",
        "replay_tokens",
        "field_correct",
        "cache_bytes",
    )
    return {
        **data,
        "rows": [
            {**{k: r[k] for k in keep}, "length": len(r["tokens"])}
            for r in data["rows"]
        ],
    }


def depth_report(data):
    matches = [r["repeat_match"] for r in data["rows"] if r["repeat_match"] is not None]
    pairs = [s for s, _ in depth_pairs(data)]
    assert len(matches) == 192 and len(pairs) == 96
    txt = [
        "# Where four-bit keys help",
        "",
        "[Interactive results](https://dmoliveira.github.io/kv-cache-atlas/#depth) · [Protocol](DEPTH.md) · [Every answer](../../docs/data/depth.csv) · [Matched comparisons](../../docs/data/depth-pairs.csv)",
        "",
        "Sixteen policies on six documents with eight questions each, using two Qwen3-VL checkpoints. Each row in the tables below uses the same questions as its reference. Scores count correct first numbers out of 24.",
        "",
        "We chose a placement for each model and budget using only the original 24 lookups. Ties favor fewer generated tokens and then the fixed schedule order. We applied that choice to 24 questions from three other documents.",
        "",
        "The 84 B layouts have the same stored prefix size as uniform K3/V2. The 92 B layouts use 8% less than uniform K4/V2. All compressed layouts use two-bit values and sign seed 0. Storage is the mean for a single KV head at one position across 36 layers.",
        "",
        "## Choices carried to new documents",
        "",
        "| Checkpoint | Bytes | Placement | Original | New | Reference on new | Gained | Lost | Output tokens, reference → chosen |",
        "| --- | ---: | --- | ---: | ---: | --- | ---: | ---: | ---: |",
    ]
    for key, model in CHECKPOINTS.items():
        for size in GROUPS:
            m = data["chosen"][key][str(size)]
            ref = REFERENCES[size]
            first, second = (
                p
                for p in pairs
                if p["model"] == key and p["test"] == "uniform" and p["candidate"] == m
            )
            assert first["panel"] == "original" and second["panel"] == "new"
            txt.append(
                f"| {model} | {size} | [{data['modes'][m]['name']}](https://dmoliveira.github.io/kv-cache-atlas/#depth?model={key}&budget={size}) | {first['candidate_passed']} | {second['candidate_passed']} | {NAMES[ref]} · {second['baseline_passed']} | {second['gains']} | {second['losses']} | {second['baseline_completion_tokens']} → {second['candidate_completion_tokens']} |"
            )
    txt.extend(
        [
            "",
            "Gains and losses count individual questions that changed grade relative to the uniform reference. A tie in the total can conceal a different set of correct answers. The additional placements below are exploratory on the new documents.",
        ]
    )
    for key, model in CHECKPOINTS.items():
        txt.extend(
            [
                "",
                f"## {model}",
                "",
                "A star marks the choice made on the original documents. Strict scoring stops at the first interruption in the digit string. Finished counts numeric hits with a stop token before the 32-token limit. Each cell gives the original and new totals in that order.",
                "",
                "| Layout | B/head | Correct | Strict | Finished | At limit | Output tokens |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for m, info in data["modes"].items():
            mixed = m not in UNIFORM
            label = info["name"]
            if mixed:
                label += f" · K{min(info['keys'])} + K4"
            if m in data["chosen"][key].values():
                label += " ★"
            panels = []
            for panel in DOCS:
                rs = [
                    r
                    for r in data["rows"]
                    if r["model"] == key and r["mode"] == m and r["split"] == panel
                ]
                assert len(rs) == 24
                panels.append(
                    [
                        sum(r["numeric_score"] for r in rs),
                        sum(r["score"] for r in rs),
                        sum(r["finished_hit"] for r in rs),
                        sum(r["stop"] == "cap" for r in rs),
                        sum(len(r["tokens"]) for r in rs),
                    ]
                )
            line = " | ".join(f"{a} / {b}" for a, b in zip(*panels, strict=True))
            txt.append(f"| {label} | {info['size']} | {line} |")
        for size in GROUPS:
            selected = data["chosen"][key][str(size)]
            originals = [
                p
                for p in pairs
                if p["model"] == key
                and p["panel"] == "original"
                and p["test"] == "uniform"
                and p["candidate"] in GROUPS[size]
            ]
            best = max(p["candidate_passed"] for p in originals)
            ties = [p for p in originals if p["candidate_passed"] == best]
            if len(ties) > 1:
                costs = ", ".join(
                    f"{data['modes'][p['candidate']]['name']} {p['candidate_completion_tokens']}"
                    for p in ties
                )
                txt.extend(
                    [
                        "",
                        f"At {size} B, {len(ties)} layouts tied at {best}/24 on the original set. The output token counts were {costs}. The tie rule selected {data['modes'][selected]['name']}.",
                    ]
                )
    regressions = sum(bool(p["losses"]) for p in pairs)
    equal = [r for r in pairs if r["candidate_passed"] >= r["baseline_passed"]]
    turns = sum(r["candidate_turns"] > r["baseline_turns"] for r in equal)
    extra = sum(
        r["candidate_completion_tokens"] > r["baseline_completion_tokens"]
        for r in equal
    )
    txt.extend(
        [
            "",
            "## Repeats and cost",
            "",
            f"Of 1,536 fresh generations, {len(matches)} repeat an earlier [uniform control](ALLOCATION.md). Token sequences agreed on {sum(matches)} repeats.",
            "",
            f"Each of the {len(pairs)} matched comparisons covers 24 prompts per side, one turn each. Of the {len(equal)} candidates with equal or higher numeric accuracy, {turns} required more turns and {extra} emitted more tokens. These comparisons overlap.",
            "",
            f"Of the {len(pairs)} candidates, {regressions} lost at least one correct answer. This includes {sum(bool(r['losses']) for r in equal)} candidates with equal or better total accuracy. See the [efficiency audit](DEPTH.md#efficiency-audit) for the per-prompt checks.",
            "",
            "The cost data include conversion amortized over eight questions and exclude shared prefill. Other work was active on the Mac. These times document the run and should not be used to rank speed.",
            "",
            "This small experiment uses text-only lookups, fixed layouts and a single sign seed. It does not reproduce the published allocation algorithms. Check [seed sensitivity](../transfer/SEEDS-RESULTS.md) before generalizing.",
            "",
        ]
    )
    return "\n".join(txt)
