"""Validate the complete document × selector × question cross, then export it."""

import csv
import io
import json
import math
import re
import sys
from pathlib import Path

from transfer_data import CHECKPOINTS, HEAD_BYTES, LIMIT, POLICIES, STOP
from visibility_data import HEADS, LAYERS, WIDTH, WINDOW

ROOT = Path(__file__).resolve().parents[1] / "checks/reuse"
sys.path.insert(0, str(ROOT))
from panels import (
    BASE,
    LETTERS,
    MODES,
    SUBSET_MODES,
    TASK,
    first_number,
    numeric_answer,
    rotate,
)

Q = range(4)
DOCS = range(3)
ASK = (
    "index",
    "asked",
    "key",
    "target",
    "span",
    "question",
    "question_sha256",
    "input_sha256",
)
DOC = ("prefix", "prefix_sha256", "source_id", "prefill_peak", "prefill_ms")
SHARED = ("selection_sha256", "kept", "cache_bytes", "probe_ms", "rank_ms", "setup_ms")


def check_run(key, original, controls, reference=None):
    subsets = reference is not None
    modes = SUBSET_MODES if subsets else MODES
    run = key + ("-subsets" if subsets else "")
    rows = list(map(json.loads, (ROOT / f"runs/{run}.jsonl").read_text().splitlines()))
    table = {(r["index"], r["mode"], r["asked"]): r for r in rows}
    assert len(rows) == len(table) == len(DOCS) * len(modes) * len(Q)
    baseline = reference if subsets else table
    seq = iter(rows)
    for i in DOCS:
        doc = table[i, modes[0], 0]
        assert all(doc[f] == baseline[i, "full", 0][f] for f in DOC[:3])
        assert doc["source_id"] == str(i)
        assert doc["prefill_peak"] > baseline[i, "full", 0]["cache_bytes"]
        for field in ("target", "key", "question_sha256", "input_sha256"):
            assert len({baseline[i, "full", j][field] for j in Q}) == 4
        for ix, mode in enumerate(rotate(modes, i * (7 if subsets else 5))):
            shared = table[i, mode, 0]
            source, _, divisor = mode.partition("-")
            for j in rotate(list(Q), i + ix):
                r = table[i, mode, j]
                assert next(seq) is r and r["model"] == key and r["order"] == ix
                assert all(r[f] == doc[f] for f in DOC)
                assert all(r[f] == shared[f] for f in SHARED)
                assert all(r[f] == baseline[i, "full", j][f] for f in ASK)
                assert r["question"] >= WINDOW and re.fullmatch(r"\d{7}", r["target"])
                lo, hi = r["span"]
                assert 0 <= lo < hi <= r["prefix"] and hi - lo == 7
                if j:
                    assert abs(lo / r["prefix"] - (0.15, 0.50, 0.85)[j - 1]) < 0.035
                for f in ("input_sha256", "prefix_sha256", "question_sha256"):
                    assert re.fullmatch("[a-f0-9]{64}", r[f])
                assert r["kept"] == r["prefix"] // int(divisor or "1")
                per_head = HEAD_BYTES.get(mode, WIDTH * 4)
                assert r["cache_bytes"] == LAYERS * HEADS * per_head * r["kept"]
                assert r["cap"] == LIMIT and len(r["tokens"]) <= LIMIT
                assert r["stop"] == ("cap" if len(r["tokens"]) == LIMIT else "eog")
                assert not STOP.intersection(r["tokens"])
                assert r["score"] == int(first_number(r["response"]) == r["target"])
                r["numeric_answer"] = numeric_answer(r["response"])
                r["numeric_score"] = int(r["numeric_answer"] == r["target"])
                assert r["first_ms"] <= r["wall_ms"]
                for f in (
                    "prefill_ms",
                    "probe_ms",
                    "rank_ms",
                    "setup_ms",
                    "wall_ms",
                    "first_ms",
                ):
                    zero = (f == "rank_ms" and mode in BASE) or (
                        f == "probe_ms" and source in BASE + ["tail"]
                    )
                    assert r[f] == 0 if zero else 0 < r[f] < math.inf
                if mode in BASE:
                    assert r["complete"] is None and r["selection_sha256"] is None
                else:
                    assert re.fullmatch("[a-f0-9]{64}", r["selection_sha256"])
                    assert 0 <= r["complete"] <= LAYERS * HEADS
                    wide = table[i, source + "-4", j]
                    assert r["complete"] <= wide["complete"]
                    assert (
                        r["probe_ms"] == wide["probe_ms"]
                        and r["rank_ms"] == wide["rank_ms"]
                    )
                    if source == "pool":
                        assert r["probe_ms"] >= sum(
                            table[i, f"q{k}-4", 0]["probe_ms"] for k in Q
                        )
                # Original question and the single-window rules repeat earlier measurements.
                if not j:
                    prior = original[key, i, "full"]
                    assert all(
                        r[f] == prior[f]
                        for f in (
                            "prefix",
                            "question",
                            "input_sha256",
                            "question_sha256",
                        )
                    )
                    assert (
                        r["span"] == prior["spans"][0]
                        and [r["target"]] == prior["targets"]
                    )
                    if mode in BASE:
                        old = controls[key, i, mode]
                        assert old["cache_bytes"] == r["cache_bytes"]
                        assert old["tokens"] == r["tokens"]
                    elif source in ("q0", "tail"):
                        old = original[
                            key, i, ("asked" if source == "q0" else "tail") + divisor
                        ]
                        assert r["selection_sha256"] == old["selection_sha256"]
                        assert r["complete"] == sum(old["complete"][0])
                        assert r["tokens"] == old["tokens"]
    return rows


def reuse_data(probes, transfer):
    def by_id(dataset):
        return {
            (r["model"], r["index"], r["mode"]): r
            for r in dataset["rows"]
            if r["task"] == TASK
        }

    original, controls = by_id(probes), by_id(transfer)
    rows, subsets = [], []
    for key in CHECKPOINTS:
        batch = check_run(key, original, controls)
        reference = {(r["index"], r["mode"], r["asked"]): r for r in batch}
        extra = check_run(key, original, controls, reference)
        if rows:
            for a, b in zip(rows + subsets, batch + extra, strict=True):
                assert all(
                    a[f] == b[f]
                    for f in (*ASK, "prefix", "prefix_sha256", "mode", "kept")
                )
        rows.extend(batch)
        subsets.extend(extra)
    return {"rows": rows, "subsets": subsets, "heads": HEADS * LAYERS}


def reuse_csv(data, guides=False, *, extras=()):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    fields = (
        "model",
        "source_id",
        "mode",
        "order",
        "index",
        "asked",
        "key",
        "target",
        "prefix",
        "question",
        "kept",
        "cache_bytes",
        "complete",
        "score",
        "numeric_answer",
        "numeric_score",
        "stop",
        "cap",
        "prefill_ms",
        "prefill_peak",
        "probe_ms",
        "rank_ms",
        "setup_ms",
        "first_ms",
        "wall_ms",
        "prefix_sha256",
        "question_sha256",
        "input_sha256",
        "selection_sha256",
    )
    writer.writerow(
        [
            *fields,
            "start",
            "end_exclusive",
            "output_tokens",
            "first_number",
            "answer_json",
            *(["guide_keys", "ask_key", "role"] if guides else []),
            *extras,
        ]
    )
    for r in data["rows"]:
        meta = []
        if guides:
            src = r["mode"].split("-")[0]
            ask = LETTERS[r["asked"]]
            keys = (
                LETTERS
                if src == "pool"
                else ""
                if src in BASE + ["tail"]
                else LETTERS[int(src[1])]
                if src.startswith("q")
                else src
            )
            meta = [
                keys.upper(),
                ask.upper(),
                "control" if src in BASE else "known" if ask in keys else "held out",
            ]
        writer.writerow(
            [
                *(r[f] for f in fields),
                *r["span"],
                len(r["tokens"]),
                first_number(r["response"]),
                json.dumps(r["response"], ensure_ascii=False),
                *meta,
                *(r[f] for f in extras),
            ]
        )
    return stream.getvalue()


def reuse_report(data):
    lines = [
        "# Four independent questions per cache",
        "",
        "[Inspect every pairing](https://dmoliveira.github.io/kv-cache-atlas/#reuse) · [Protocol](README.md) · [Download CSV](../../docs/data/reuse.csv)",
        "",
        "Three documents per checkpoint, four questions each. Both rules use the first number. Numeric accepts correctly grouped commas. Strict takes the first uninterrupted run of digits, as recorded during generation. Two 8B affine answers change grade because of commas. Each question guides one selection, then all four questions use separate branches of that same cache. A diagonal success means the guiding question was answered. The other three cells test reuse. Each requested answer occurs three times in the off-diagonal rate.",
        "",
        "The all-four rule knows the full set of questions before compression. The document tail and both quantizers need no questions. Storage is the sum of prefix bytes relative to matched full KV. The head count averages complete seven-digit spans over the 288 layer and KV-head combinations per selected cache. Capped counts responses reaching the 32-token limit. The last column sums generated tokens for each row. The different-question row covers three times as many answers.",
    ]
    for key in CHECKPOINTS:
        rows = [r for r in data["rows"] if r["model"] == key]
        table = {(r["index"], r["mode"], r["asked"]): r for r in rows}
        lines.extend(
            [
                "",
                "## " + CHECKPOINTS[key],
                "",
                "| Selection | Retained | Prefix bytes | Numeric | Strict | Full spans / 288 | Capped | Output tokens |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )

        def emit(name, budget, batch, table=table):
            ratio = sum(r["cache_bytes"] for r in batch) / sum(
                table[r["index"], "full", r["asked"]]["cache_bytes"] for r in batch
            )
            numeric = sum(r["numeric_score"] for r in batch)
            count = sum(r["score"] for r in batch)
            kept = (
                "—"
                if batch[0]["complete"] is None
                else f"{sum(r['complete'] for r in batch) / len(batch):.1f}"
            )
            capped = sum(r["stop"] == "cap" for r in batch)
            lines.append(
                f"| {name} | {budget} | {ratio:.3%} | {numeric}/{len(batch)} | {count}/{len(batch)} | {kept} | {capped} | {sum(len(r['tokens']) for r in batch)} |"
            )

        for mode in BASE:
            emit(POLICIES[mode], "100%", [r for r in rows if r["mode"] == mode])
        for d in (4, 16):
            budget = f"{100 / d:g}%"
            for m, label in [("tail", "Document tail"), ("pool", "All four known")]:
                emit(label, budget, [r for r in rows if r["mode"] == f"{m}-{d}"])
            singles = [
                r
                for r in rows
                if r["mode"].startswith("q") and r["mode"].endswith(f"-{d}")
            ]
            for same, name in [(True, "Own question"), (False, "Different question")]:
                emit(
                    name,
                    budget,
                    [r for r in singles if (int(r["mode"][1]) == r["asked"]) == same],
                )
        lines.extend(
            [
                "",
                "### Correct answers per cell",
                "",
                "Both grading rules agree on these single-question caches. Every cell contains three attempts, one for each document. A is the published key. B, C and D are queries near 15%, 50% and 85% of the text.",
                "",
                "| Retained | Selected with | Asked A | Asked B | Asked C | Asked D |",
                "| --- | --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for d in (4, 16):
            for k in Q:
                totals = [
                    sum(table[i, f"q{k}-{d}", j]["score"] for i in DOCS) for j in Q
                ]
                lines.append(
                    f"| {100 / d:g}% | {'ABCD'[k]} | "
                    + " | ".join(f"{n}/3" for n in totals)
                    + " |"
                )
    return "\n".join(lines) + "\n"
