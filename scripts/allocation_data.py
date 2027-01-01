"""Verify matched budgets and one-token attention replays before publishing."""

import csv
import io
import json
import math
import re
from itertools import product
from statistics import mean, median

from reuse_data import (
    ASK,
    CHECKPOINTS,
    DOC,
    DOCS,
    HEADS,
    LAYERS,
    LIMIT,
    ROOT,
    SHARED,
    STOP,
    WINDOW,
    first_number,
    numeric_answer,
    reuse_csv,
    rotate,
)

# reuse_data adds the offline experiment modules to the import path.
# isort: split
from budget import (
    BLIND,
    CODECS,
    CONDITIONS,
    EXTRA,
    GUIDES,
    LABELS,
    LAYER_SAMPLE,
    PER_HEAD,
    PROBE_ASKS,
    TILE,
    sequence,
)
from compare_budget import ALL, COMPARISONS, EXTRA_PAIRS, pair_budget
from design import SINKS
from span_control import intact

QUESTIONS = range(len(LABELS))
ERRORS = ("key_only", "value_only", "both", "decode_vs_full", "decode_vs_unpacked")
DETAILS = (
    "session",
    "question_id",
    "panel",
    "used_for_selection",
    "key_bits",
    "value_bits",
    "prefix_ratio",
    "repeat_match",
    "shuffle_expected_heads",
    "straddles_block",
)
BITS = {"full": (16, 16), "a4": (4, 4), **CODECS}
NAMES = {
    "full": "BF16",
    "a4": "Affine 4/4",
    **{k: f"TQ {b}/{v}" for k, (b, v) in CODECS.items()},
}
DISPLAY = [
    "full",
    "a4",
    *sorted(CODECS, key=lambda k: CODECS[k], reverse=True),
    *(m for m in CONDITIONS if m not in PER_HEAD),
]


def load_log(key, part):
    return list(
        map(json.loads, (ROOT / f"runs/{key}-{part}.jsonl").read_text().splitlines())
    )


def answers(key, original):
    rows = load_log(key, "budget") + load_log(key, "cross")
    table = {(r["index"], r["mode"], r["asked"]): r for r in rows}
    assert len(rows) == len(table) == len(DOCS) * len(ALL) * len(LABELS)
    seq = iter(rows)
    for session in ("budget", "cross"):
        for i in DOCS:
            order = sequence(i) if session == "budget" else rotate(list(EXTRA), i)
            doc = table[i, order[0], 0]
            assert all(doc[f] == original[i, "full", 0][f] for f in DOC[:3])
            assert doc["prefill_peak"] > table[i, "full", 0]["cache_bytes"]
            for f in ("target", "key", "question_sha256", "input_sha256"):
                assert len({table[i, "full", j][f] for j in QUESTIONS}) == len(LABELS)
            for ix, mode in enumerate(order):
                shared = table[i, mode, 0]
                rule, _, divisor = mode.partition("-")
                selection = bool(divisor)
                for j in rotate(list(QUESTIONS), i + ix):
                    r = table[i, mode, j]
                    assert next(seq) is r and r["model"] == key and r["order"] == ix
                    assert all(r[f] == doc[f] for f in DOC)
                    assert all(r[f] == shared[f] for f in SHARED)
                    assert all(r[f] == table[i, "full", j][f] for f in ASK)
                    if j < GUIDES:
                        assert all(r[f] == original[i, "full", j][f] for f in ASK)
                    else:
                        assert (
                            abs(r["span"][0] / r["prefix"] - BLIND[j - GUIDES]) < 0.035
                        )
                    old = original.get((i, mode, j))
                    assert r["repeat_match"] is (
                        r["tokens"] == old["tokens"] if old else None
                    )
                    if old:
                        for f in ("selection_sha256", "cache_bytes", "complete"):
                            assert r[f] == old[f]
                    lo, hi = r["span"]
                    assert 0 <= lo < hi <= r["prefix"] and hi - lo == 7
                    assert r["question"] >= WINDOW and re.fullmatch(
                        r"\d{7}", r["target"]
                    )
                    for f in ("input_sha256", "question_sha256", "prefix_sha256"):
                        assert re.fullmatch("[0-9a-f]{64}", r[f])
                    assert r["kept"] == r["prefix"] // int(divisor or "1")
                    assert (
                        r["cache_bytes"]
                        == r["kept"] * PER_HEAD.get(mode, 512) * HEADS * LAYERS
                    )
                    r["straddles_block"] = (lo - SINKS) // TILE != (
                        hi - 1 - SINKS
                    ) // TILE
                    r["shuffle_expected_heads"] = None
                    if selection:
                        protected = SINKS + WINDOW
                        chance = intact(
                            r["prefix"] - protected,
                            r["kept"] - protected,
                            lo - SINKS,
                            hi - SINKS,
                            TILE if rule == "tile" else 1,
                        )
                        r["shuffle_expected_heads"] = float(chance * LAYERS * HEADS)
                        assert re.fullmatch("[0-9a-f]{64}", r["selection_sha256"])
                        wide = table[i, rule + "-4", j]
                        assert 0 <= r["complete"] <= wide["complete"] <= LAYERS * HEADS
                        assert all(r[f] == wide[f] for f in ("probe_ms", "rank_ms"))
                    else:
                        assert r["complete"] is r["selection_sha256"] is None
                    for f in (
                        "probe_ms",
                        "rank_ms",
                        "setup_ms",
                        "first_ms",
                        "wall_ms",
                        "prefill_ms",
                    ):
                        assert (
                            r[f] == 0
                            if not selection and f in ("probe_ms", "rank_ms")
                            else 0 < r[f] < math.inf
                        )
                    assert r["first_ms"] <= r["wall_ms"]
                    assert r["cap"] == LIMIT and len(r["tokens"]) <= LIMIT
                    assert r["stop"] == ("cap" if len(r["tokens"]) == LIMIT else "eog")
                    assert not STOP.intersection(r["tokens"])
                    assert r["score"] == int(first_number(r["response"]) == r["target"])
                    r["numeric_answer"] = numeric_answer(r["response"])
                    r["numeric_score"] = int(r["numeric_answer"] == r["target"])
                    r["session"] = session
                    r["question_id"] = LABELS[j]
                    r["panel"] = "A–D" if j < GUIDES else "E–H"
                    r["used_for_selection"] = selection and j < GUIDES
                    r["key_bits"], r["value_bits"] = BITS.get(mode, (16, 16))
                    r["prefix_ratio"] = (
                        r["cache_bytes"] / table[i, "full", j]["cache_bytes"]
                    )
    assert sum(r["repeat_match"] is not None for r in rows) == 60
    return rows, table


def diagnostics(key, table):
    samples = load_log(key, "attention")
    expected = list(product(DOCS, PROBE_ASKS, LAYER_SAMPLE, CODECS))
    isolated = {}
    for r, (i, j, layer, mode) in zip(samples, expected, strict=True):
        assert (r["model"], r["index"], r["asked"], r["layer"], r["mode"]) == (
            key,
            i,
            j,
            layer,
            mode,
        )
        assert all(
            r[f] == table[i, mode, j][f] for f in ("input_sha256", "prefix", "question")
        )
        assert all(0 <= r[f] < math.inf for f in ERRORS)
        r["question_id"] = LABELS[j]
        r["key_bits"], r["value_bits"] = CODECS[mode]
        # Holding one side in BF16 must remove the effect of its assigned bit width.
        for field, bits in (
            ("key_only", r["key_bits"]),
            ("value_only", r["value_bits"]),
        ):
            prior = isolated.setdefault((i, j, layer, field, bits), r[field])
            assert math.isclose(prior, r[field], abs_tol=1e-6)
        # Triangle inequality bounds the change of reference between the two distances.
        assert (
            abs(r["both"] - r["decode_vs_full"])
            <= r["decode_vs_unpacked"] * (1 + r["both"]) + 1e-4
        )
    return samples


def allocation_data(reuse):
    rows, checks = [], []
    for key in CHECKPOINTS:
        original = {
            (r["index"], r["mode"], r["asked"]): r
            for r in reuse["rows"]
            if r["model"] == key
        }
        batch, table = answers(key, original)
        if rows:
            for a, b in zip(rows, batch, strict=True):
                assert all(
                    a[f] == b[f]
                    for f in (*ASK, *DOC[:3], "mode", "cache_bytes", "kept")
                )
        rows.extend(batch)
        checks.extend(diagnostics(key, table))
    return {"rows": rows, "checks": checks, "codecs": CODECS, "modes": DISPLAY}


def allocation_csv(data):
    return reuse_csv(data, extras=DETAILS)


def attention_csv(data):
    stream = io.StringIO()
    writer = csv.DictWriter(
        stream,
        fieldnames=[
            "model",
            "index",
            "asked",
            "question_id",
            "layer",
            "prefix",
            "question",
            "input_sha256",
            "mode",
            "key_bits",
            "value_bits",
            *ERRORS,
        ],
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(data["checks"])
    return stream.getvalue()


def paired_csv(data, keys=None):
    """Run the same accounting as the two-policy efficiency exporter."""
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        [
            "model",
            "baseline",
            "candidate",
            "tasks",
            "gains",
            "losses",
            "same_session",
            "equal_prefix_bytes",
            *(f"document_{i + 1}_delta" for i in DOCS),
            "drop_one_min_delta",
            "drop_one_max_delta",
            *[
                f"{side}_{f}"
                for side in ("baseline", "candidate")
                for f in (
                    "passed",
                    "turns",
                    "uncached_prompt_tokens",
                    "output_tokens",
                    "seconds",
                )
            ],
        ]
    )
    for key in keys or CHECKPOINTS:
        rows = [r for r in data["rows"] if r["model"] == key]
        for a, b in COMPARISONS + EXTRA_PAIRS:
            runs = pair_budget(rows, a, b)
            pairs = list(zip(runs["baseline"], runs["candidate"], strict=True))
            changes = [
                sum(
                    x["passed"] != y["passed"] and y["passed"] == gain for x, y in pairs
                )
                for gain in (True, False)
            ]
            by_doc = [
                sum(
                    y["passed"] - x["passed"]
                    for x, y in pairs
                    if x["task_id"].startswith(f"{i}-")
                )
                for i in DOCS
            ]
            omitted = [sum(by_doc) - n for n in by_doc]
            assert sum(by_doc) == changes[0] - changes[1]
            totals = []
            for run in runs.values():
                totals.extend(
                    [
                        sum(r["passed"] for r in run),
                        sum(r["turns"] for r in run),
                        sum(
                            r["prompt_tokens"] - r["cached_prompt_tokens"] for r in run
                        ),
                        sum(r["completion_tokens"] for r in run),
                        round(sum(r["elapsed_seconds"] for r in run), 5),
                    ]
                )
            same_session = (a in EXTRA) == (b in EXTRA)
            storage = {
                m: [r["cache_bytes"] for r in rows if r["mode"] == m and not r["asked"]]
                for m in (a, b)
            }
            writer.writerow(
                [
                    key,
                    a,
                    b,
                    len(pairs),
                    *changes,
                    same_session,
                    storage[a] == storage[b],
                    *by_doc,
                    min(omitted),
                    max(omitted),
                    *totals,
                ]
            )
    return stream.getvalue()


def allocation_report(data):
    lines = [
        "# Same cache budget, different answers",
        "",
        "[Interactive grid](https://dmoliveira.github.io/kv-cache-atlas/#allocation) · [Protocol and reproduction](BUDGET.md) · [Answers](../../docs/data/allocation.csv) · [Paired comparisons](../../docs/data/allocation-pairs.csv) · [Attention checks](../../docs/data/attention.csv)",
        "",
        "Apple M5 Pro, 64 GiB, text only. Each row uses the same 24 requests on three documents. A–D guided the three position selectors. E–H never did. The formats need no questions up front. The two panels contain different facts, so compare policies on the same column. Each panel has 12 requests. Numeric scoring accepts grouped commas. Strict takes the first uninterrupted run of digits.",
        "",
        "Prefix share divides the sum of stored bytes by the matched BF16 sum, counting each document once. K/V denotes bits per key and value coordinate. The final column counts generated tokens across the 24 requests. Setup and answer time include other workloads on the Mac. Timing comparisons here cannot establish speedups.",
    ]
    for key, name in CHECKPOINTS.items():
        rows = [r for r in data["rows"] if r["model"] == key]
        samples = [r for r in data["checks"] if r["model"] == key]
        reference = sum(
            r["cache_bytes"] for r in rows if r["mode"] == "full" and not r["asked"]
        )
        repeats = [r for r in rows if r["repeat_match"] is not None]
        lines.extend(
            [
                "",
                f"## {name}",
                "",
                f"{sum(r['repeat_match'] for r in repeats)}/{len(repeats)} control reruns matched the earlier token IDs. {sum(r['numeric_score'] != r['score'] for r in rows)} of {len(rows)} answers changed grade under the comma rule.",
                "",
                "| Policy | Prefix | A–D | E–H | Numeric | Strict | No number | At cap | Tokens |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for m in DISPLAY:
            group = [r for r in rows if r["mode"] == m]
            ratio = sum(r["cache_bytes"] for r in group if not r["asked"]) / reference
            a, b = (
                sum(r["numeric_score"] for r in group if (r["asked"] < GUIDES) == first)
                for first in (True, False)
            )
            lines.append(
                f"| [{NAMES.get(m, m)}](https://dmoliveira.github.io/kv-cache-atlas/#allocation?model={key}&mode={m}) | {ratio:.3%} | {a}/12 | {b}/12 | {a + b}/24 | {sum(r['score'] for r in group)}/24 | {sum(not first_number(r['response']) for r in group)} | {sum(r['stop'] == 'cap' for r in group)} | {sum(len(r['tokens']) for r in group)} |"
            )
        lines.extend(
            [
                "",
                "### Equal storage, paired changes",
                "",
                "A gain is a miss that became correct on the same prompt. A loss is the reverse. Each document contributes eight prompts. The three signed changes show the net gain on each document. Dropping one reports the smallest and largest net gains after removing each document in turn, out of 16 remaining prompts. Seconds include selection or conversion once per document plus all 24 answers, excluding prefill. Each side uses 24 turns. See the pairs CSV for the full comparison set.",
                "",
                "| From | To | Gains | Losses | By document | Dropping one | Output tokens | Seconds |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for r in csv.DictReader(io.StringIO(paired_csv({"rows": rows}, [key]))):
            a, b = r["baseline"], r["candidate"]
            if r["equal_prefix_bytes"] != "True":
                continue
            deltas = " / ".join(f"{int(r[f'document_{i + 1}_delta']):+d}" for i in DOCS)
            low, high = (int(r[f"drop_one_{v}_delta"]) for v in ("min", "max"))
            interval = f"{low:+d} to {high:+d}" if low != high else f"{low:+d}"
            lines.append(
                f"| {NAMES.get(a, a)} | {NAMES.get(b, b)} | {r['gains']} | {r['losses']} | {deltas} | {interval} | {r['baseline_output_tokens']} → {r['candidate_output_tokens']} | {float(r['baseline_seconds']):.2f} → {float(r['candidate_seconds']):.2f} |"
            )
        lines.extend(
            [
                "",
                "### Did the seven digits stay together?",
                "",
                "Mean layer–head pairs out of 288 keeping all seven digit positions. Shuffled is the exact expected count if the same budget were filled in uniformly random order, with the same protected ends. Each selector uses its own unit, individual positions or blocks. The shuffled control predicts storage only. No answers were generated from it.",
                "",
                "| Rule | Seen | Shuffled | Held out | Shuffled |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for m in DISPLAY:
            if m in PER_HEAD:
                continue
            subgroups = [
                [r for r in rows if r["mode"] == m and r["used_for_selection"] == seen]
                for seen in (True, False)
            ]
            values = [
                mean(r[f] for r in group)
                for group in subgroups
                for f in ("complete", "shuffle_expected_heads")
            ]
            lines.append(
                "| "
                + m
                + " | "
                + " | ".join("<0.01" if 0 < v < 0.01 else f"{v:.2f}" for v in values)
                + " |"
            )
        lines.extend(
            [
                "",
                "### Attention output on fixed inputs",
                "",
                "Each cell gives the median relative L2 error across 24 samples per bit pair. The first four errors use BF16 attention as their reference. The last two compare native packed decode with explicit unpacking of both arrays. The final column reports the largest such difference. These values measure a single attention output before projection.",
                "",
                "| K/V | Keys only | Values only | Both unpacked | Native | Native vs unpacked | Max |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for m in DISPLAY:
            if m not in CODECS:
                continue
            group = [r for r in samples if r["mode"] == m]
            values = [median(r[f] for r in group) for f in ERRORS] + [
                max(r["decode_vs_unpacked"] for r in group)
            ]
            lines.append(
                "| " + NAMES[m] + " | " + " | ".join(f"{v:.3%}" for v in values) + " |"
            )
        deviations = [r["decode_vs_unpacked"] for r in samples]
        lines.extend(
            [
                "",
                f"Over all {len(deviations)} replays, the native versus unpacked median was {median(deviations):.3%} and the largest difference was {max(deviations):.3%}. The same 24 fixed inputs occur under all nine bit pairs.",
            ]
        )
    return "\n".join(lines) + "\n"
