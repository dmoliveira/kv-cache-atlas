"""Regrade the three observation windows and validate their retained-position counts."""

import csv
import io
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean, median

from transfer_data import CHECKPOINTS, EXTENDED, LIMIT, RETEST, STOP, TASKS, score

ROOT = Path(__file__).resolve().parents[1] / "checks/visibility"
sys.path.insert(0, str(ROOT))
from design import (
    BINS,
    BLOCKS,
    FAMILIES,
    FRACTIONS,
    HEADS,
    LAYERS,
    MODES,
    PROBES,
    SAMPLES,
    SINKS,
    WIDTH,
    WINDOW,
    bin_edges,
    condition,
    sequence,
)


def verify_mask(row, wider):
    """Check count bounds, protected ends, layer totals and nesting across budgets."""
    n = row["prefix"]
    edges = bin_edges(n)
    assert len(row["hist"]) == BLOCKS
    block_heads = HEADS * (LAYERS // BLOCKS)
    for group, bins in enumerate(row["hist"]):
        assert len(bins) == BINS and sum(bins) == block_heads * row["kept"]
        assert bins[0] >= block_heads * SINKS and bins[-1] >= block_heads * WINDOW
        for i, count in enumerate(bins):
            assert type(count) is int and 0 <= count <= block_heads * (
                edges[i + 1] - edges[i]
            )
            if wider:
                assert count <= wider["hist"][group][i]
    assert len(row["complete"]) == len(row["spans"])
    for t, heads in enumerate(row["complete"]):
        assert len(heads) == LAYERS and all(
            type(c) is int and 0 <= c <= HEADS for c in heads
        )
        if wider:
            assert all(c <= w for c, w in zip(heads, wider["complete"][t], strict=True))
    if wider:
        for field in ("probe_ms", "rank_ms"):
            assert row[field] == wider[field]
        assert row["selection_sha256"] != wider["selection_sha256"]


def checkpoint(key, previous):
    rows = list(
        map(json.loads, (ROOT / "runs" / f"{key}.jsonl").read_text().splitlines())
    )
    assert len(rows) == len(FAMILIES) * SAMPLES * len(MODES)
    lookup = {(r["task"], r["index"], r["mode"]): r for r in rows}
    assert len(lookup) == len(rows)
    for i, r in enumerate(rows):
        ix, order = divmod(i, len(MODES))
        task, index = FAMILIES[ix // SAMPLES], ix % SAMPLES
        mode = sequence(ix)[order]
        assert (r["model"], r["task"], r["index"], r["mode"], r["order"]) == (
            key,
            task,
            index,
            mode,
            order,
        )
        full = lookup[task, index, "full"]
        other = lookup[task, (index + 1) % SAMPLES, "full"]
        assert r["other_index"] == other["index"]
        assert r["other_length"] == other["question"] >= WINDOW
        assert r["other_sha256"] == other["question_sha256"] != r["question_sha256"]
        for field in (
            "source_id",
            "input_sha256",
            "question_sha256",
            "spans",
            "prefix",
            "question",
            "prefill_ms",
            "prefill_peak",
        ):
            assert r[field] == full[field]
        source = previous[key, task, index, "full"]
        for field in ("source_id", "prefix", "question"):
            assert r[field] == source[field]
        r["targets"] = source["targets"]
        assert len(r["spans"]) == (len(r["targets"]) if task.startswith("niah_") else 0)
        for start, end in r["spans"]:
            assert 0 <= start < end <= r["prefix"] and end - start == 7
        probe, d = condition(mode)
        assert r["kept"] == r["prefix"] // d
        assert r["cache_bytes"] == r["kept"] * LAYERS * HEADS * WIDTH * 4
        assert r["prefill_peak"] > full["cache_bytes"]
        assert r["cap"] == (EXTENDED if task == RETEST else LIMIT)
        assert 0 <= len(r["tokens"]) <= r["cap"] and not STOP.intersection(r["tokens"])
        assert r["stop"] == ("cap" if len(r["tokens"]) == r["cap"] else "eog")
        assert r["score"] == score(task, r["targets"], r["response"])
        assert r["first_ms"] <= r["wall_ms"]
        for field in (
            "prefill_ms",
            "probe_ms",
            "rank_ms",
            "setup_ms",
            "first_ms",
            "wall_ms",
        ):
            zero = (field == "probe_ms" and probe in ("full", "tail")) or (
                field == "rank_ms" and probe == "full"
            )
            assert r[field] == 0 if zero else 0 < r[field] < math.inf
        for field in ("input_sha256", "question_sha256", "other_sha256"):
            assert re.fullmatch("[0-9a-f]{64}", r[field])
        if probe == "full":
            assert not {"selection_sha256", "complete", "hist"}.intersection(r)
            r["replayed"] = r["tokens"] == source["tokens"]
        else:
            assert re.fullmatch("[0-9a-f]{64}", r["selection_sha256"])
            wider = (
                lookup[task, index, probe + str(FRACTIONS[0])]
                if d == FRACTIONS[-1]
                else None
            )
            verify_mask(r, wider)
    assert len({r["input_sha256"] for r in rows}) == len(FAMILIES) * SAMPLES
    return rows


def visibility_data(transfer):
    previous = {
        (r["model"], r["task"], r["index"], r["mode"]): r
        for r in transfer["rows"] + transfer["retest"]
    }
    rows = []
    for key in CHECKPOINTS:
        batch = checkpoint(key, previous)
        if rows:
            for a, b in zip(rows, batch, strict=True):
                for field in (
                    "task",
                    "index",
                    "source_id",
                    "input_sha256",
                    "other_sha256",
                    "question_sha256",
                    "targets",
                    "spans",
                    "mode",
                    "kept",
                    "cap",
                ):
                    assert a[field] == b[field]
        rows.extend(batch)
    return {
        "rows": rows,
        "probes": PROBES,
        "tasks": {k: TASKS[k] for k in FAMILIES},
        "divisors": FRACTIONS,
        "heads": HEADS,
        "layers": LAYERS,
        "bins": BINS,
        "blocks": BLOCKS,
    }


def visibility_csv(data):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    fields = (
        "model",
        "task",
        "index",
        "source_id",
        "mode",
        "order",
        "prefix",
        "kept",
        "cache_bytes",
        "question",
        "other_index",
        "other_length",
        "cap",
        "score",
        "stop",
        "prefill_peak",
        "prefill_ms",
        "probe_ms",
        "rank_ms",
        "setup_ms",
        "first_ms",
        "wall_ms",
        "input_sha256",
        "question_sha256",
        "other_sha256",
        "selection_sha256",
    )
    writer.writerow(
        [
            *fields,
            "answer_tokens",
            "targets_json",
            "answer_json",
            "spans_json",
            "complete_heads_json",
            "histogram_json",
        ]
    )
    for r in data["rows"]:
        writer.writerow(
            [
                *(r.get(k, "") for k in fields),
                len(r["tokens"]),
                *(
                    json.dumps(r.get(k, []), ensure_ascii=False, separators=(",", ":"))
                    for k in ("targets", "response", "spans", "complete", "hist")
                ),
            ]
        )
    return stream.getvalue()


def paired_table(key, batch, transfer):
    """Compare already recorded runs on the intersection of tasks and limits."""
    previous = {
        (r["task"], r["index"], r["mode"]): r
        for r in transfer["rows"] + transfer["retest"]
        if r["model"] == key
    }
    full = batch["full"]
    total = sum(r["cache_bytes"] for r in full)
    lines = [
        "",
        "### Same prompts and output limits",
        "",
        "The reference and candidate share a model and the same 15 inputs. The first three lines use the earlier task pilot as the reference, including the 128-token four-value follow-up. Storage is the sum of prefix bytes divided by the sum with full KV. The final columns count prompts that crossed the full-credit threshold. The runs have different setup costs.",
        "",
        "| Reference → candidate | Stored KV | Mean credit | Full credit | Gained | Lost |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    def compare(base, label, mode):
        a = batch.get(base) or [previous[r["task"], r["index"], base] for r in full]
        b = batch[mode]
        for u, v in zip(a, b, strict=True):
            assert all(
                u[k] == v[k]
                for k in ("source_id", "task", "index", "targets", "question", "prefix")
            )
        shifts = [
            int(v["score"] == 1) - int(u["score"] == 1)
            for u, v in zip(a, b, strict=True)
        ]
        share = " → ".join(
            f"{sum(r['cache_bytes'] for r in group) / total:.2%}" for group in (a, b)
        )
        avg = " → ".join(f"{mean(r['score'] for r in group):.1%}" for group in (a, b))
        hits = " → ".join(
            f"{sum(r['score'] == 1 for r in group)}/15" for group in (a, b)
        )
        lines.append(
            f"| {label} | {share} | {avg} | {hits} | {shifts.count(1)} | {shifts.count(-1)} |"
        )

    compare("a4", "Affine 4-bit → actual question 25%", "asked4")
    compare("tq4", "TurboQuant 4-bit → actual question 25%", "asked4")
    compare("tq4", "TurboQuant 4-bit → actual question 6.25%", "asked16")
    for d in FRACTIONS:
        compare(
            "other" + str(d),
            f"Other → actual question at {100 / d:g}%",
            "asked" + str(d),
        )
    return lines


def visibility_report(data, transfer):
    lines = [
        "# Which question did the selector see?",
        "",
        "[Interactive maps](https://dmoliveira.github.io/kv-cache-atlas/#visibility) · [Protocol and limits](README.md) · [CSV](../../docs/data/visibility.csv) · [Raw observations](runs/)",
        "",
        "Each checkpoint answers 15 prompts with full KV and six smaller caches. Each task contributes three examples. Mean credit includes partial answers. A gain or loss counts a change in full credit against the same full-cache example. Caps count answers that exhausted their allowance.",
        "",
        "All variants share a dense prefill. The time columns are separate medians in milliseconds from one run per example on a shared M5 Pro. Probe includes a disposable suffix pass when present. Rank includes sorting. Gather includes the cache branch. Answer starts after these stages. Output lengths vary. Do not infer throughput from these timings.",
    ]
    for key, name in CHECKPOINTS.items():
        rows = [r for r in data["rows"] if r["model"] == key]
        batch = {mode: [r for r in rows if r["mode"] == mode] for mode in MODES}
        full = batch["full"]
        lines.extend(
            [
                "",
                f"## {name}",
                "",
                f"{sum(r['replayed'] for r in full)} of {len(full)} full-cache token sequences matched the [earlier task run](../transfer/RESULTS.md) at the same output limit.",
                "",
                "| Selection | Mean | Full credit | Gained | Lost | Caps | Probe | Rank | Gather | Answer |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        lines.extend(paired_table(key, batch, transfer))
        details = []
        digits = []
        for mode, group in batch.items():
            probe, d = condition(mode)
            label = "Full KV" if d == 1 else f"{PROBES[probe]} · {100 / d:g}%"
            scores = [r["score"] for r in group]
            shifts = [
                (r["score"] == 1) - (s["score"] == 1)
                for r, s in zip(group, full, strict=True)
            ]
            times = " | ".join(
                f"{median(r[k + '_ms'] for r in group):,.1f}"
                for k in ("probe", "rank", "setup", "wall")
            )
            lines.append(
                f"| {label} | {mean(scores):.1%} | {scores.count(1)}/15 | {shifts.count(1)} | {shifts.count(-1)} | {sum(r['stop'] == 'cap' for r in group)} | {times} |"
            )
            cells = " | ".join(
                f"{mean(r['score'] for r in group if r['task'] == t):.1%}"
                for t in FAMILIES
            )
            details.append(f"| {label} | {cells} |")
            if d == 1:
                continue
            targets = [
                (sum(c), t in r["response"])
                for r in group
                for t, c in zip(r["targets"], r["complete"])
                if r["spans"]
            ]
            assert len(targets) == 18
            hits = [
                sum(bool(n) == keep and found == got for n, found in targets)
                for keep in (True, False)
                for got in (True, False)
            ]
            digits.append(f"| {label} | " + " | ".join(map(str, hits)) + " |")
        lines.extend(
            [
                "",
                "### Mean credit by task",
                "",
                "| Selection | Single key | Competing keys | Four values | Variables | Paragraph |",
                "|---|---:|---:|---:|---:|---:|",
                *details,
                "",
                "### Was the number intact?",
                "",
                "Each row counts 18 seven-digit targets in nine prompts. Intact means at least one of the 288 layer and KV-head pairs kept all seven token positions together. Found means the answer contained the digit string. A head may carry information about earlier positions even after their own KV entries are gone.",
                "",
                "| Selection | Intact and found | Intact and missed | Split or missing and found | Split or missing and missed |",
                "|---|---:|---:|---:|---:|",
                *digits,
            ]
        )
    return "\n".join(lines) + "\n"
