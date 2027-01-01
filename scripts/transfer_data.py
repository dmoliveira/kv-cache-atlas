"""Check paired observations, export source-level scores and prepare the task explorer."""

import csv
import io
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1] / "checks/transfer"
sys.path.insert(0, str(ROOT))
from protocol import (
    EXTENDED,
    LIMIT,
    POLICIES,
    REPEATS,
    RETEST,
    STEPS,
    STOP,
    TASKS,
    budget,
    score,
)

# K and V together per retained position in one 128-dimensional KV head.
HEAD_BYTES = {"a4": 144, "tq4": 132}
CHECKPOINTS = {"vl4": "Qwen3-VL 4B", "vl8": "Qwen3-VL 8B"}


def checkpoint(key, path, extended=False):
    records = list(map(json.loads, path.read_text().splitlines()))
    modes = list(POLICIES)
    tasks = [RETEST] if extended else list(TASKS)
    cap = EXTENDED if extended else LIMIT
    assert len(records) == len(tasks) * 3 * len(modes)
    for offset, row in enumerate(records):
        example, order = divmod(offset, len(modes))
        task, index = tasks[example // 3], example % 3
        mode = modes[(list(TASKS).index(task) * 3 + index + order) % len(modes)]
        assert (row["model"], row["task"], row["index"]) == (key, task, index)
        assert (row["mode"], row["order"]) == (mode, order)
        assert row["layers"] == 36 and row["dtype"] == "bfloat16"
        assert re.fullmatch("[0-9a-f]{64}", row["digest"])
        if TASKS[task][0] == "RULER":
            assert row["source_id"] == str(index)
        else:
            assert re.fullmatch("[0-9a-f]+", row["source_id"])
        assert row["prefix"] > 7000 and row["question"] > 0
        kept = budget(mode, row["prefix"])
        assert row["kept"] == kept
        assert row["cache_bytes"] == kept * 36 * 8 * HEAD_BYTES.get(mode, 512)
        original = records[offset - order]
        for k in (
            "digest",
            "prefix",
            "question",
            "targets",
            "source_id",
            "prefill_ms",
            "prefill_peak",
        ):
            assert original[k] == row[k]
        assert len(row["targets"]) == {"vt": 5, "niah_multivalue": 4}.get(task, 1)
        assert all(isinstance(t, str) and t for t in row["targets"])
        assert 0 <= len(row["tokens"]) <= cap and not STOP.intersection(row["tokens"])
        assert row["stop"] == ("cap" if len(row["tokens"]) == cap else "eog")
        assert score(task, row["targets"], row["response"]) == row["score"]
        assert row["first_ms"] <= row["wall_ms"]
        assert len(row["trace_ms"]) == (0 if index else REPEATS)
        timings = [row[k] for k in ("prefill_ms", "setup_ms", "first_ms", "wall_ms")]
        assert all(0 < t < math.inf for t in timings + row["trace_ms"])
        assert (
            row["prefill_peak"] > row["cache_bytes"]
            and row["additional_peak_bytes"] >= 0
        )
    assert len({r["digest"] for r in records}) == len(tasks) * 3
    return records


def task_data(models):
    """Both tokenizers must yield the same prefix, question and forced trace."""
    manifest = json.loads((ROOT.parent / "manifest.json").read_text())
    runs = []
    repeats = []
    for key in CHECKPOINTS:
        assert models[key]["files"].endswith(manifest[key]["sha"])
        rows = checkpoint(key, ROOT / "runs" / (key + ".jsonl"))
        if runs:
            for a, b in zip(runs, rows, strict=True):
                for k in (
                    "digest",
                    "source_id",
                    "targets",
                    "prefix",
                    "question",
                    "mode",
                    "task",
                    "index",
                ):
                    assert a[k] == b[k], (k, a["task"], a["index"])
        extra = checkpoint(key, ROOT / "runs" / f"{key}-{EXTENDED}.jsonl", True)
        originals = [r for r in rows if r["task"] == RETEST]
        for original, retest in zip(originals, extra, strict=True):
            for field in (
                "model",
                "task",
                "index",
                "source_id",
                "targets",
                "prefix",
                "question",
                "digest",
                "order",
                "mode",
                "kept",
                "cache_bytes",
            ):
                assert original[field] == retest[field], (key, field)
            assert original["tokens"] == retest["tokens"][:LIMIT], (
                key,
                original["index"],
                original["mode"],
            )
            if original["stop"] == "eog":
                assert retest["tokens"] == original["tokens"]
        runs.extend(rows)
        repeats.extend(extra)
    return {
        "rows": runs,
        "retest": repeats,
        "extended": EXTENDED,
        "retestTask": RETEST,
        "tasks": TASKS,
        "policies": POLICIES,
        "models": CHECKPOINTS,
        "limit": LIMIT,
        "steps": STEPS,
    }


def observations(data):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    columns = list(data["rows"][0])
    writer.writerow(["benchmark", "checkpoint", "policy", "output_limit", *columns])
    for cap, r in [
        (limit, r)
        for key, limit in (("rows", LIMIT), ("retest", EXTENDED))
        for r in data[key]
    ]:
        assert list(r) == columns
        # Preserve newlines and arbitrary generated text inside an explicit JSON string.
        fields = [
            json.dumps(r[k], ensure_ascii=False)
            if k == "response" or isinstance(r[k], list)
            else str(r[k])
            for k in columns
        ]
        assert not any(re.match(r"^\s*[=+@-]", value) for value in fields)
        writer.writerow(
            [
                TASKS[r["task"]][0],
                CHECKPOINTS[r["model"]],
                POLICIES[r["mode"]],
                cap,
                *fields,
            ]
        )
    return stream.getvalue()


def task_report(data):
    lines = [
        "# RULER and LongBench samples on a 64 GiB M5 Pro",
        "",
        "[Interactive answers](https://dmoliveira.github.io/kv-cache-atlas/#tasks) · [Protocol and limits](README.md) · [252 observations](../../docs/data/task-runs.csv) · [Raw runs](runs/)",
        "",
        "The main run has 216 answers. Each task column shows mean partial credit on three examples. **Full** counts prompts earning 100% credit. **Capped** counts answers that hit the 32-token limit, including any with full credit. A full score can include extraneous text. These samples cannot estimate performance across either benchmark.",
        "",
        "Active KV is the payload before the question, relative to full BF16 at the same length. The experiment shares a dense prefill. It cannot measure end-to-end memory savings from eviction.",
    ]
    for key, name in CHECKPOINTS.items():
        group = [r for r in data["rows"] if r["model"] == key]
        heads = " | ".join(t[1] for t in TASKS.values())
        lines.extend(
            [
                "",
                f"## {name} Instruct · 4-bit weights",
                "",
                f"| Policy | Active KV | {heads} | Full | Capped |",
                "|---|" + "---:|" * (len(TASKS) + 3),
            ]
        )
        for mode, label in POLICIES.items():
            rows = [r for r in group if r["mode"] == mode]
            fraction = mean(r["cache_bytes"] / (r["prefix"] * 147456) for r in rows)
            grades = [
                f"{mean(r['score'] for r in rows if r['task'] == task):.1%}"
                for task in TASKS
            ]
            hits = sum(r["score"] == 1 for r in rows)
            caps = sum(r["stop"] == "cap" for r in rows)
            url = f"https://dmoliveira.github.io/kv-cache-atlas/#tasks?model={key}&mode={mode}"
            lines.append(
                f"| [{label}]({url}) | {fraction:.1%} | "
                + " | ".join(grades)
                + f" | {hits}/18 | {caps}/18 |"
            )
    lines.extend(
        [
            "",
            "The first four tasks use RULER reference coverage. The last two use LongBench numeric precision. See individual targets and responses before interpreting a score.",
        ]
    )
    lines.extend(
        [
            "",
            "## Four-value retest",
            "",
            "The 32-token limit cut off every full, affine and TurboQuant answer for this task. We repeated all six policies with 128 tokens. Each original token sequence matches the start of its repeat. The 36 repeats are a follow-up on the same three prompts per checkpoint. They are excluded from the tables above.",
            "",
            "| Checkpoint | Policy | Credit at 32 | Credit at 128 | Full at 128 | Capped at 128 |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for key, name in CHECKPOINTS.items():
        for mode, label in POLICIES.items():
            main = [
                r
                for r in data["rows"]
                if r["task"] == RETEST and r["mode"] == mode and r["model"] == key
            ]
            late = [
                r for r in data["retest"] if r["mode"] == mode and r["model"] == key
            ]
            a, b = (mean(r["score"] for r in rows) for rows in (main, late))
            url = f"https://dmoliveira.github.io/kv-cache-atlas/#tasks?model={key}&mode={mode}&task={RETEST}&cap={EXTENDED}"
            lines.append(
                f"| {name} | [{label}]({url}) | {a:.1%} | {b:.1%} | {sum(r['score'] == 1 for r in late)}/3 | {sum(r['stop'] == 'cap' for r in late)}/3 |"
            )
    lines.extend(
        [
            "",
            "## Answer cost in the original run",
            "",
            "Each checkpoint and policy received the same 18 prompts, one turn per example. Seconds sum warm question-to-stop time and exclude setup and shared prefill. Output lengths varied. Background activity was uncontrolled, so use the totals to identify costs to investigate.",
            "",
            "| Checkpoint | Policy | Output tokens | Answer seconds |",
            "|---|---|---:|---:|",
        ]
    )
    for key, name in CHECKPOINTS.items():
        for mode, label in POLICIES.items():
            selected = [
                r for r in data["rows"] if r["model"] == key and r["mode"] == mode
            ]
            lines.append(
                f"| {name} | {label} | {sum(len(r['tokens']) for r in selected)} | {sum(r['wall_ms'] for r in selected) / 1000:.2f} |"
            )
    return "\n".join(lines) + "\n"
