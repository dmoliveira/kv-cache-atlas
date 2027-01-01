"""Join the six-task run and the repeated lookups without counting a launch twice."""

import csv
import io
import json
import math
import re
from itertools import product
from statistics import mean

from reuse_data import DOCS, first_number, numeric_answer, rotate
from reuse_data import ROOT as REUSE
from transfer_data import CHECKPOINTS, EXTENDED, LIMIT, RETEST, ROOT, STOP, TASKS, score

# reuse_data and transfer_data place the offline experiment modules on sys.path.
# isort: split
from budget import LABELS
from panels import TASK
from seed_design import CODECS, HEAD_BYTES, PANEL, SEEDS, limit, order

METHODS = {"full": "BF16", **{m: f"{k}/{v}" for m, (k, v) in CODECS.items()}}
INPUT_FIELDS = (
    "source_id",
    "prefix",
    "question",
    "targets",
    "layers",
    "dtype",
    "digest",
)
NEW_PAIRS = [(m, s) for m, s in PANEL if s not in (None, 0)]
IDENTITY = ("model", "index", "mode", "seed")
TASK_IDS = list(product(TASKS, DOCS))
LOOKUP_IDS = list(product(DOCS, range(len(LABELS))))


def rows_from(folder, name):
    return list(
        map(json.loads, (folder / "runs" / f"{name}.jsonl").read_text().splitlines())
    )


def check_answer(r, signs):
    assert r["cache_bytes"] == r["prefix"] * 36 * 8 * HEAD_BYTES[r["mode"]]
    assert r["prefill_peak"] > r["cache_bytes"]
    assert len(r["tokens"]) <= r["cap"] and not STOP.intersection(r["tokens"])
    assert r["stop"] == ("cap" if len(r["tokens"]) == r["cap"] else "eog")
    assert all(
        0 < r[f] < math.inf for f in ("setup_ms", "first_ms", "wall_ms", "prefill_ms")
    )
    assert r["first_ms"] <= r["wall_ms"]
    if r["mode"] == "full":
        assert r["seed"] is None and not r["sign_hashes"]
    else:
        assert r["seed"] in SEEDS and len(r["sign_hashes"]) == 2
        assert all(re.fullmatch("[0-9a-f]{64}", h) for h in r["sign_hashes"])
        assert signs.setdefault(r["seed"], r["sign_hashes"]) == r["sign_hashes"]


def task_runs(key, transfer, archive, signs):
    original = {
        (r["task"], r["index"], r["mode"]): r
        for r in transfer["rows"]
        if r["model"] == key
    }
    long = {(r["index"], r["mode"]): r for r in transfer["retest"] if r["model"] == key}
    rows = rows_from(ROOT, key + "-seeds")
    assert len(rows) == len(TASK_IDS) * len(PANEL)
    for offset, r in enumerate(rows):
        ix, pos = divmod(offset, len(PANEL))
        t, i = TASK_IDS[ix]
        m, s = order(ix)[pos]
        assert tuple(r[f] for f in IDENTITY) == (key, i, m, s)
        assert (r["task"], r["order"], r["cap"]) == (t, pos, limit(t))
        assert all(r[f] == original[t, i, "full"][f] for f in INPUT_FIELDS)
        assert all(
            r[f] == rows[offset - pos][f] for f in ("prefill_ms", "prefill_peak")
        )
        check_answer(r, signs)
        assert r["first_ms"] <= r["short_ms"] <= r["wall_ms"]
        if r["cap"] == LIMIT or len(r["tokens"]) <= LIMIT:
            assert r["early"] == r["response"]
        assert score(t, r["targets"], r["early"]) == r["short_score"]
        assert score(t, r["targets"], r["response"]) == r["score"]
        old = original.get((t, i, m)) if s in (None, 0) else None
        assert r["repeat_32"] is (r["tokens"][:LIMIT] == old["tokens"] if old else None)
        assert r["repeat_128"] is (
            r["tokens"] == long[i, m]["tokens"] if old and t == RETEST else None
        )
        # The published grid also asked the original multikey question for every split.
        previous = archive[i, 0, m] if t == TASK and s in (None, 0) else None
        r["repeat_grid"] = r["tokens"] == previous["tokens"] if previous else None
        r["origin"] = "tasks"
        r["setup_uses"] = 1
    return rows


def extra_runs(key, archive, signs):
    rows = rows_from(REUSE, key + "-lookup")
    expected = [
        (i, pos, j, m, s)
        for i in DOCS
        for pos, (m, s) in enumerate(rotate(NEW_PAIRS, 3 * i))
        for j in rotate(list(range(1, len(LABELS))), i + pos)
    ]
    assert len(rows) == len(expected)
    by_doc = {}
    by_cache = {}
    for r, (i, pos, j, m, s) in zip(rows, expected, strict=True):
        assert tuple(r[f] for f in IDENTITY) == (key, i, m, s)
        assert (r["order"], r["asked"], r["cap"]) == (pos, j, LIMIT)
        check_answer(r, signs)
        old = archive[i, j, m]
        assert all(
            r[f] == old[f]
            for f in (
                "key",
                "target",
                "input_sha256",
                "prefix",
                "question",
                "cache_bytes",
            )
        )
        assert r["score"] == int(first_number(r["response"]) == r["target"])
        stats = (r["prefill_ms"], r["prefill_peak"])
        assert by_doc.setdefault(i, stats) == stats
        assert by_cache.setdefault((i, m, s), r["setup_ms"]) == r["setup_ms"]
    return {(r["index"], r["asked"], r["mode"], r["seed"]): r for r in rows}


def lookup_runs(key, archive, primary, extra):
    """Archived seed zero and BF16, question A from the pilot, B–H from new branches."""
    first = {
        (r["index"], r["mode"], r["seed"]): r for r in primary if r["task"] == TASK
    }
    rows = []
    for (i, j), (m, s) in product(LOOKUP_IDS, PANEL):
        old = archive[i, j, m]
        if s in (None, 0):
            r, origin, uses = old, "allocation", len(LABELS)
        elif j == 0:
            r, origin, uses = first[i, m, s], "tasks", 1
            assert r["targets"] == [old["target"]]
        else:
            r, origin, uses = extra[i, j, m, s], "lookup", len(LABELS) - 1
        assert all(
            r[f] == old[f] for f in ("model", "prefix", "question", "cache_bytes")
        )
        strict = int(first_number(r["response"]) == old["target"])
        numeric = int(numeric_answer(r["response"]) == old["target"])
        rows.append(
            dict(
                model=key,
                task=TASK,
                source_id=old["source_id"],
                index=i,
                asked=j,
                key=old["key"],
                targets=[old["target"]],
                digest=old["input_sha256"],
                mode=m,
                seed=s,
                origin=origin,
                setup_uses=uses,
                sign_hashes=r.get("sign_hashes"),
                score=numeric,
                strict_score=strict,
                **{
                    f: r[f]
                    for f in (
                        "prefix",
                        "question",
                        "order",
                        "cache_bytes",
                        "setup_ms",
                        "first_ms",
                        "wall_ms",
                        "prefill_ms",
                        "prefill_peak",
                        "tokens",
                        "response",
                        "stop",
                        "cap",
                    )
                },
            )
        )
    return rows


def seed_data(transfer, allocation):
    tasks, lookups, signs = [], [], {}
    for key in CHECKPOINTS:
        archive = {
            (r["index"], r["asked"], r["mode"]): r
            for r in allocation["rows"]
            if r["model"] == key and r["mode"] in METHODS
        }
        assert len(archive) == len(LOOKUP_IDS) * len(METHODS)
        batch = task_runs(key, transfer, archive, signs)
        extra = extra_runs(key, archive, signs)
        tasks.extend(batch)
        lookups.extend(lookup_runs(key, archive, batch, extra))
    assert set(signs) == set(SEEDS) and len(
        {h for pair in signs.values() for h in pair}
    ) == 2 * len(SEEDS)
    return {"rows": tasks, "lookups": lookups, "methods": METHODS, "seeds": SEEDS}


def seed_csv(data, panel):
    stream = io.StringIO()
    rows = data[panel]
    fields = list(rows[0])
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        [
            "checkpoint",
            "format",
            "key_bits",
            "value_bits",
            "prefix_ratio",
            "output_tokens",
            *fields,
        ]
    )
    for r in rows:
        assert set(r) == set(fields)
        fields_out = [
            json.dumps(r[f], ensure_ascii=False)
            if isinstance(r[f], list) or f in ("early", "response")
            else r[f]
            for f in fields
        ]
        writer.writerow(
            [
                CHECKPOINTS[r["model"]],
                METHODS[r["mode"]],
                *CODECS.get(r["mode"], (16, 16)),
                HEAD_BYTES[r["mode"]] / 512,
                len(r["tokens"]),
                *fields_out,
            ]
        )
    return stream.getvalue()


def cohorts(data, key):
    for panel, field, short in (
        ("tasks", "rows", False),
        ("lookups", "lookups", False),
        ("limit", "rows", True),
    ):
        rows = [
            r
            for r in data[field]
            if r["model"] == key and (not short or r["task"] == RETEST)
        ]
        table = {(r["digest"], r["mode"], r["seed"]): r for r in rows}
        tasks = list(dict.fromkeys(r["digest"] for r in rows))
        assert len(tasks) == {"tasks": 18, "lookups": 24, "limit": 3}[panel]
        assert len(table) == len(rows) == len(PANEL) * len(tasks)
        groups = {(m, s): [table[d, m, s] for d in tasks] for m, s in PANEL}
        if short:
            settings = [((m, s), (m, s)) for m, s in PANEL]
        else:
            settings = [(("full", None), (m, s)) for m, s in PANEL if s is not None]
            settings += [
                ((ref, s), ("tq42", s)) for s in SEEDS for ref in ("tq4", "tq3", "tq24")
            ]
            settings += [((m, 0), (m, s)) for m in CODECS for s in SEEDS[1:]]
        for a, b in settings:
            yield panel, a, b, groups[a], groups[b], short


def measure(r, short):
    return {
        "task_id": r["digest"],
        "passed": r["short_score" if short else "score"] == 1,
        "turns": 1,
        "prompt_tokens": r["prefix"] + r["question"],
        "cached_prompt_tokens": r["prefix"],
        "completion_tokens": min(len(r["tokens"]), LIMIT)
        if short
        else len(r["tokens"]),
        "elapsed_seconds": (
            r["setup_ms"] / r["setup_uses"] + r["short_ms" if short else "wall_ms"]
        )
        / 1000,
    }


def pair_runs(data):
    """Match by prompt token digest within one checkpoint, protocol and score rule."""
    for key in CHECKPOINTS:
        for panel, a, b, before, after, short in cohorts(data, key):
            assert all(
                x["digest"] == y["digest"] and x["targets"] == y["targets"]
                for x, y in zip(before, after, strict=True)
            )
            runs = {
                "baseline": [measure(r, short) for r in before],
                "candidate": [measure(r, False) for r in after],
            }
            summary = {
                "model": key,
                "panel": panel,
                "baseline": a[0],
                "baseline_seed": a[1],
                "candidate": b[0],
                "candidate_seed": b[1],
                "prompts": len(before),
            }
            changes = [
                int(y["passed"]) - int(x["passed"])
                for x, y in zip(runs["baseline"], runs["candidate"], strict=True)
            ]
            summary.update(gains=changes.count(1), losses=changes.count(-1))
            for side, rows in runs.items():
                for f in ("passed", "turns", "completion_tokens", "elapsed_seconds"):
                    summary[side + "_" + f] = round(sum(r[f] for r in rows), 6)
            yield summary, runs


def seed_pairs_csv(data):
    stream = io.StringIO()
    rows = [s for s, _ in pair_runs(data)]
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def stability(rs, m, field="score"):
    """Count prompts by the number of seeds receiving full credit."""
    assert field in ("score", "short_score", "strict_score")
    rows = [r for r in rs if r["mode"] == m]
    per_input = {}
    for row in rows:
        per_input.setdefault(row["digest"], []).append(row[field])
    assert all(len(scores) == len(SEEDS) for scores in per_input.values())
    counts = [scores.count(1) for scores in per_input.values()]
    hits = [sum(r[field] == 1 for r in rows if r["seed"] == s) for s in SEEDS]
    return (
        hits,
        [counts.count(i) for i in range(4)],
        sum(len(set(xs)) > 1 for xs in per_input.values()),
    )


def seed_report(data):
    base = "https://dmoliveira.github.io/kv-cache-atlas/#seeds"
    lines = [
        "# What changes with the TurboQuant seed?",
        "",
        f"[Interactive results]({base}) · [Protocol and commands](SEEDS.md) · [Task rows](../../docs/data/seeds.csv) · [Lookup rows](../../docs/data/seed-lookups.csv) · [Matched comparisons](../../docs/data/seed-pairs.csv)",
        "",
        "The six-task panel includes 18 prompts. Only the four-value task gets up to 128 tokens in the extended view. The 32-token view reads the same generations up to token 32. On 24 lookups, numeric scoring accepts correctly grouped commas in the first number. Strict scoring reads the first uninterrupted digit run. Three prompts appear in both panels. Compare scores within a panel.",
        "",
        "Each seed column counts full-credit responses. All, mixed and none count distinct prompts receiving full credit at three, one or two, or zero seeds. The count of different scores includes partial-credit changes. Full BF16 runs once per prompt and has no quantizer seed.",
    ]
    pairs = [r for r, _ in pair_runs(data)]
    for key, name in CHECKPOINTS.items():
        tasks = [r for r in data["rows"] if r["model"] == key]
        lookups = [r for r in data["lookups"] if r["model"] == key]
        lines.extend(["", f"## {name}", ""])
        for note, batch, field, query in (
            ("Six tasks · 32 tokens", tasks, "short_score", f"&cap={LIMIT}"),
            (
                "Six tasks · longer four-value answers",
                tasks,
                "score",
                f"&cap={EXTENDED}",
            ),
            ("24 lookups · numeric scoring", lookups, "score", ""),
            ("24 lookups · strict scoring", lookups, "strict_score", "&grade=strict"),
        ):
            panel = "lookups" if batch is lookups else "tasks"
            controls = [r for r in batch if r["mode"] == "full"]
            n = len(controls)
            lines.extend(
                [
                    f"### {note}",
                    "",
                    f"BF16 scored {sum(r[field] == 1 for r in controls)}/{n}. All cache sizes are relative to the stored BF16 prefix.",
                    "",
                    "| K/V bits | Prefix | Seed 0 | Seed 17 | Seed 42 | All | Mixed | None | Different scores |",
                    "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for m in CODECS:
                hits, (none, one, two, always), changed = stability(batch, m, field)
                url = f"{base}?model={key}&panel={panel}&mode={m}{query}"
                lines.append(
                    f"| [{METHODS[m]}]({url}) | {HEAD_BYTES[m] / 512:.2%} | "
                    + " | ".join(f"{h}/{n}" for h in hits)
                    + f" | {always} | {one + two} | {none} | {changed} |"
                )
            lines.append("")
        lines.extend(
            [
                "### Mean credit by task",
                "",
                "Each BF16 cell averages three prompts. Each K/V cell gives three percentages, ordered by seed 0, 17 and 42. Each percentage averages the same three prompts. RULER uses target coverage. LongBench uses numeric precision.",
                "",
                "| Task | BF16 | 4/4 | 4/2 | 3/3 | 2/4 |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for t, (_, label, _) in TASKS.items():
            for tcap in [LIMIT, EXTENDED] if t == RETEST else [LIMIT]:
                field = "short_score" if tcap == LIMIT else "score"
                cells = []
                for m in METHODS:
                    groups = [
                        [
                            r[field]
                            for r in tasks
                            if r["task"] == t and r["mode"] == m and r["seed"] == s
                        ]
                        for s in (SEEDS if m != "full" else [None])
                    ]
                    assert all(len(xs) == 3 for xs in groups)
                    cells.append(" / ".join(f"{mean(xs):.1%}" for xs in groups))
                lines.append(
                    f"| [{label} · {tcap}]({base}?model={key}&task={t}&cap={tcap}) | "
                    + " | ".join(cells)
                    + " |"
                )
        lines.extend(
            [
                "",
                "### Cost and changes from 4/4 to 4/2",
                "",
                "The two sides use the same number of turns and prompts. Each gain or loss crosses the full-credit threshold. Elapsed seconds include conversion and answering. Machine load and different sessions make these unsuitable for estimating a speedup.",
                "",
                "| Panel | Seed | Gains | Losses | Output tokens | Seconds |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        matched = [r for r in pairs if r["model"] == key]
        for r in matched:
            if r["baseline"] != "tq4" or r["candidate"] != "tq42":
                continue
            lines.append(
                f"| {r['panel']} | {r['baseline_seed']} | {r['gains']} | {r['losses']} | "
                f"{r['baseline_completion_tokens']} → {r['candidate_completion_tokens']} | "
                f"{r['baseline_elapsed_seconds']:.2f} → {r['candidate_elapsed_seconds']:.2f} |"
            )
        lines.extend(
            [
                "",
                "### When did equal or higher scores cost more?",
                "",
                "Each row counts matched comparisons. The final three columns cover only comparisons in which the candidate earned full credit on at least as many prompts as the baseline. A loss can be offset by a gain on another prompt. Limit pairs compare the first 32 tokens with the longer answer on the same three four-value prompts.",
                "",
                "| Panel | Comparisons | Equal or higher | More turns | More output tokens | Lost at least one prompt |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for panel in ("tasks", "lookups", "limit"):
            comparisons = [r for r in matched if r["panel"] == panel]
            ok = [
                r for r in comparisons if r["candidate_passed"] >= r["baseline_passed"]
            ]
            turns = sum(r["candidate_turns"] > r["baseline_turns"] for r in ok)
            extra = sum(
                r["candidate_completion_tokens"] > r["baseline_completion_tokens"]
                for r in ok
            )
            lost = sum(r["losses"] > 0 for r in ok)
            lines.append(
                f"| {panel} | {len(comparisons)} | {len(ok)} | {turns} | {extra} | {lost} |"
            )
    return "\n".join(lines) + "\n"
