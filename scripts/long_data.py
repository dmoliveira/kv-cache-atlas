"""Verify matched controls and build the long-context explorer from raw observations."""

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

DIRECTORY = Path(__file__).resolve().parents[1] / "checks/long"
sys.path.insert(0, str(DIRECTORY))
import tasks
from run import SHA

PROFILES = {
    "cpp16": ("llama.cpp", "F16", 32768),
    "cpp8": ("llama.cpp", "Q8_0", 17408),
    "cpp4": ("llama.cpp", "Q4_0", 9216),
    "mlx16": ("MLX", "FP16", 32768),
    "mlx8": ("MLX", "Affine 8-bit", 17408),
    "mlx4": ("MLX", "Affine 4-bit", 9216),
    "tq4": ("MLX", "TurboQuant 4-bit", 8704),
}
TITLES = (
    "Early lookup",
    "Middle lookup",
    "Late lookup",
    "Box arithmetic",
    "Sum two codes",
    "Double and add",
    "Square a difference",
    "Update a room",
    "Recall a locker",
)


def review(response, answer, family):
    """A non-scoring annotation for narrowly identifiable format mismatches."""
    raw = response.strip()
    if family == "Python":
        m = re.fullmatch(r"(?:x|y|result)\s*=\s*([^=]+)", raw)
        if m and tasks.grade(m.group(1), answer, family):
            return "The right side passes the seven checks. The prompt excludes assignments."
    elif family == "Reasoning":
        m = re.fullmatch(r"(\d{1,3})\s*\+\s*(\d{1,3})\s*=\s*(\d+)\.?", raw)
        if m and int(m.group(1)) + int(m.group(2)) == int(m.group(3)) == int(answer):
            return "The equation gives the expected number. The prompt asks for the number alone."
    return ""


def check(row):
    """Check each output, including errors, against the same grading code as the runner."""
    mode = row["mode"]
    size = row.get("control_for", row["prefix"])
    n = row["prefix"]
    assert size in tasks.SIZES and n == (1024 if "control_for" in row else size)
    assert re.fullmatch("[0-9a-f]{64}", row["digest"])
    assert row["cache_bytes"] == n * PROFILES[mode][2], (mode, n, row["cache_bytes"])
    assert len(row["trace_ms"]) == 3
    assert all(
        math.isfinite(t) and t > 0 for t in [row["prefill_ms"], *row["trace_ms"]]
    )
    assert math.isfinite(row["setup_ms"]) and row["setup_ms"] >= 0
    assert (row["setup_ms"] > 0) == (mode in {"mlx4", "mlx8", "tq4"})
    for spec, case in zip(tasks.cards(size), row["cases"], strict=True):
        assert spec["key"] == case["key"]
        for turn, ref in zip(case["turns"], spec["answers"], strict=True):
            assert all(type(t) is int and 0 <= t < 128256 for t in turn["tokens"])
            assert len(turn["tokens"]) == turn["completion_tokens"] <= tasks.LIMIT
            assert turn["stop"] == (
                "cap" if len(turn["tokens"]) == tasks.LIMIT else "eog"
            )
            assert 0 < turn["input_tokens"] <= 512
            assert 0 < turn["first_ms"] <= turn["wall_ms"] and math.isfinite(
                turn["wall_ms"]
            )
            assert turn["correct"] is tasks.grade(turn["response"], ref, spec["family"])
            if not turn["correct"]:
                note = review(turn["response"], ref, spec["family"])
                if note:
                    turn["note"] = note
        assert case["passed"] is all(t["correct"] for t in case["turns"])
    return mode, size, "short" if n == 1024 else "long"


def compact(row):
    timings = row["trace_ms"]
    turns = [t for c in row["cases"] for t in c["turns"]]
    return {
        **row,
        "rate": round(median(1000 * tasks.CHASE / t for t in timings), 4),
        "ttft": round(median(t["first_ms"] for t in turns), 4),
        "score": sum(case["passed"] for case in row["cases"]),
    }


def sweep_data():
    manifest = json.loads((DIRECTORY / "manifest.json").read_text())
    alignment = json.loads((DIRECTORY / "alignment.json").read_text())
    assert manifest["sha256"] == SHA
    assert manifest["reserve"] == max(tasks.SIZES) + manifest["batch"]
    assert len(alignment) == 2 and all(
        r["tokens"] == 128256
        and r["common_top10"] == 10
        and r["cpp_top"] == r["mlx_top"]
        and 0.9999 < r["cosine"] <= 1
        for r in alignment
    )
    reservations = (DIRECTORY / "reservations.txt").read_text()
    for mode in ("cpp16", "cpp8", "cpp4"):
        _, policy, width = PROFILES[mode]
        total = manifest["reserve"] * width / 2**20
        assert any(
            f"{total:.2f} MiB" in line
            and str(manifest["reserve"]) in line
            and f"K ({policy.lower()})" in line
            and f"V ({policy.lower()})" in line
            for line in reservations.splitlines()
        )
    raw = defaultdict(dict)
    matches = defaultdict(set)
    for file in sorted((DIRECTORY / "runs").glob("*.jsonl")):
        for line in file.read_text().splitlines():
            r = json.loads(line)
            mode, size, which = check(r)
            engine = mode if mode.startswith("cpp") else "mlx"
            name = engine + ("-short" if which == "short" else "") + ".jsonl"
            assert file.name == name
            key = mode, size
            assert which not in raw[key]
            raw[key][which] = compact(r)
            matches[size, which].add(r["digest"])
    assert set(raw) == {(m, s) for m in PROFILES for s in tasks.SIZES}
    assert all(set(pair) == {"short", "long"} for pair in raw.values())
    assert all(len(d) == 1 for d in matches.values())
    assert len(set.union(*matches.values())) == len(tasks.SIZES) * 2
    for size in tasks.SIZES:
        for which in ("short", "long"):
            assert (
                len(
                    {
                        raw[m, size][which]["prefill_ms"]
                        for m in PROFILES
                        if PROFILES[m][0] == "MLX"
                    }
                )
                == 1
            )
        for mode in PROFILES:
            assert [
                t["input_tokens"]
                for c in raw[mode, size]["long"]["cases"]
                for t in c["turns"]
            ] == [
                t["input_tokens"]
                for c in raw[mode, size]["short"]["cases"]
                for t in c["turns"]
            ]
    return {
        "manifest": manifest,
        "alignment": alignment,
        "profiles": PROFILES,
        "tasks": {
            size: [
                {**card, "title": title}
                for card, title in zip(tasks.cards(size), TITLES, strict=True)
            ]
            for size in tasks.SIZES
        },
        "pairs": [
            {"mode": mode, "size": size, **raw[mode, size]}
            for size in tasks.SIZES
            for mode in PROFILES
        ],
    }


def outcomes(pair):
    """Case-level transitions. A control and its long trial use the same questions."""
    for spec, short, long in zip(
        tasks.cards(pair["size"]),
        pair["short"]["cases"],
        pair["long"]["cases"],
        strict=True,
    ):
        label = (
            ("kept" if short["passed"] else "gained")
            if long["passed"]
            else ("lost" if short["passed"] else "missed")
        )
        yield spec, short, long, label


def tables(data):
    import csv
    import io

    scores = io.StringIO()
    cases = io.StringIO()
    summary = csv.writer(scores, lineterminator="\n")
    detail = csv.writer(cases, lineterminator="\n")
    common = ["engine", "kv", "mode", "prefix", "long_digest", "control_digest"]
    summary.writerow(
        common
        + [
            "kv_bytes",
            "prefill_ms",
            "conversion_ms",
            "trace_1_ms",
            "trace_2_ms",
            "trace_3_ms",
            "median_steps_s",
            "warm_first_ms",
            "control_correct",
            "long_correct",
            "kept",
            "lost",
            "gained",
            "missed",
            "gguf_sha256",
        ]
    )
    detail.writerow(
        common
        + ["task", "family", "depth_pct", "questions", "expected", "change"]
        + [
            f"{k}_{field}"
            for k in ("control", "long")
            for field in (
                "pass",
                "answers",
                "tokens_out",
                "first_ms",
                "wall_ms",
                "stop",
            )
        ]
    )

    def encode(values):
        return json.dumps(values, ensure_ascii=False, separators=(",", ":"))

    for p in data["pairs"]:
        m, n = p["mode"], p["size"]
        a, b = p["short"], p["long"]
        base = [*PROFILES[m][:2], m, n, b["digest"], a["digest"]]
        labels = []
        for spec, left, right, label in outcomes(p):
            labels.append(label)
            cells = base + [
                spec["key"],
                spec["family"],
                spec.get("depth", ""),
                encode(spec["questions"]),
                encode(spec["answers"]),
                label,
            ]
            for c in left, right:
                cells.append(int(c["passed"]))
                for field in (
                    "response",
                    "completion_tokens",
                    "first_ms",
                    "wall_ms",
                    "stop",
                ):
                    cells.append(encode([r[field] for r in c["turns"]]))
            detail.writerow(cells)
        summary.writerow(
            base
            + [
                b["cache_bytes"],
                b["prefill_ms"],
                b["setup_ms"],
                *b["trace_ms"],
                b["rate"],
                b["ttft"],
                a["score"],
                b["score"],
                *[labels.count(tag) for tag in ("kept", "lost", "gained", "missed")],
                data["manifest"]["sha256"],
            ]
        )
    return scores.getvalue(), cases.getvalue()


def markdown(data):
    lines = [
        "# 🧭 Long-context results on Apple Silicon",
        "",
        "[Explore the charts](https://dmoliveira.github.io/kv-cache-atlas/#long) · [Reproduce](README.md) · [Summary CSV](../../docs/data/long-summary.csv) · [Matched answers](../../docs/data/long-cases.csv)",
        "",
        "One Llama 3.2 1B Instruct GGUF, seven cache configurations and four archive lengths on a 64 GiB M5 Pro. Follow a policy name to inspect its answers. Every long trial has a 1,024-token control with the same target facts and questions.",
        "",
        "**Read each column separately.** KV is the prefix payload. llama.cpp reserves room for 66,048 positions and stores its selected format during prefill. MLX shares a full prefill across policies, then converts the cache. The conversion cost appears under Setup. Neither size is a process peak.",
        "",
        "Decode rate is the median of three timed 24-token replays. First is the median warm time to a first token across 11 user turns. Prefill adds the timed archive chunks up to that length. The nine tasks include three lookups, two arithmetic questions, two Python expressions and two conversations. A conversation needs two correct turns.",
        "",
        "Lost counts tasks correct at 1K and wrong at the selected length. Gained counts the reverse. The archive and distractors change with length, and the sample is small. Scores alone cannot isolate a cache effect.",
    ]
    lines.extend(
        [
            "",
            "## Where did the answers change?",
            "",
            "| Task family | 1K passed | Long passed | Pass at both | Only 1K | Only long | Miss at both |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    cases = [row for pair in data["pairs"] for row in outcomes(pair)]
    for family in dict.fromkeys(spec["family"] for spec, *_ in cases):
        changes = [status for spec, _, _, status in cases if spec["family"] == family]
        k, lost, gained, missed = [
            changes.count(k) for k in ("kept", "lost", "gained", "missed")
        ]
        lines.append(
            f"| {family} | {k + lost}/{len(changes)} | {k + gained}/{len(changes)} | {k} | {lost} | {gained} | {missed} |"
        )
    lines.extend(
        [
            "",
            "The same [middle lookup at 16K](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=cpp16&size=16384&case=middle) accounts for seven lost answers across the seven policies. At 64K the [MLX affine 4-bit locker exchange](https://dmoliveira.github.io/kv-cache-atlas/#long?mode=mlx4&case=recall) passes after a miss at 1K. A higher score at a longer prefix can occur in this test.",
            "",
            "## Compare each cache with its runtime baseline",
            "",
            "Each row includes the same 36 long tasks in 44 user turns. Generation time sums the individual answer times, excluding archive prefill, conversion and the fixed replay. Answer lengths can differ. Compare timings with the observed output token count and use the fixed replays below to hold decode work constant.",
            "",
            "| Runtime | Policy | Passed | Change vs 16-bit | Turns | Generated tokens | Total generation s |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    reference = {}
    for mode, (engine, policy, _) in PROFILES.items():
        rows = [p["long"] for p in data["pairs"] if p["mode"] == mode]
        turns = [t for r in rows for c in r["cases"] for t in c["turns"]]
        passed = sum(r["score"] for r in rows)
        if mode.endswith("16"):
            reference[engine] = passed
        change = passed - reference[engine]
        n = sum(t["completion_tokens"] for t in turns)
        elapsed = sum(t["wall_ms"] for t in turns) / 1000
        lines.append(
            f"| {engine} | {policy} | {passed}/36 | {change:+d} | {len(turns)} | {n} | {elapsed:.2f} |"
        )
    for n in tasks.SIZES:
        lines.extend(
            [
                "",
                f"## {n:,} tokens",
                "",
                "| Runtime | KV policy | KV MiB | Prefill s | Setup ms | Steps/s | First ms | 1K | Long | Lost | Gained |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for p in data["pairs"]:
            if p["size"] != n:
                continue
            m = p["mode"]
            a, b = p["short"], p["long"]
            engine, policy, _ = PROFILES[m]
            labels = [label for *_, label in outcomes(p)]
            url = f"https://dmoliveira.github.io/kv-cache-atlas/#long?size={n}&mode={m}"
            setup = f"{b['setup_ms']:.1f}" if b["setup_ms"] else "—"
            lines.append(
                f"| {engine} | [{policy}]({url}) | {b['cache_bytes'] / 2**20:g} | {b['prefill_ms'] / 1000:.2f} | {setup} | {b['rate']:.2f} | {b['ttft']:.1f} | {a['score']}/9 | **{b['score']}/9** | {labels.count('lost')} | {labels.count('gained')} |"
            )
    return "\n".join(lines) + "\n"
