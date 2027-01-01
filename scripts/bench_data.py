"""Validate matched text probes, then expose the measurements to the site and CSV."""

import csv
import io
import json
import math
import re
from collections import defaultdict

MODES = ("full", "a8", "a4", "tq4", "ring")
DEPTHS = (10, 50, 95)
PREFIXES = (1024, 4096)


def measurements(root, models):
    """Every policy must use exactly the same prompt, query, answer and prefill."""
    checks = root / "checks"
    manifest = json.loads((checks / "manifest.json").read_text())
    observations = []
    for key, spec in manifest.items():
        file = checks / "runs" / f"{key}.jsonl"
        model = models[key]
        assert model["repo"] == "mlx-community/" + spec["name"]
        assert model["rev"] == spec["sha"]
        assert (
            sum(
                f["bytes"]
                for n, f in spec["files"].items()
                if n.endswith(".safetensors")
            )
            == model["bytes"]
        )
        trials = defaultdict(list)
        for line in file.read_text().splitlines():
            r = json.loads(line)
            size, probe = r["prefix"], r["probe"]
            assert r["model"] == key and size in PREFIXES and probe in range(12)
            assert r["depth"] == DEPTHS[probe % 3] and r["steps"] == 20
            assert r["answer"] == "ABCD"[(probe // 3 + probe % 3) % 4]
            assert re.fullmatch("[0-9a-f]{64}", r["digest"])
            assert r["dtype"] in {"float16", "bfloat16"}
            assert len(r["logits"]) == 4 and all(map(math.isfinite, r["logits"]))
            assert r["prediction"] == "ABCD"[r["logits"].index(max(r["logits"]))]
            assert 0 < r["ready_bytes"] <= r["peak_bytes"] and r["prefill_peak"] > 0
            assert all(
                math.isfinite(r[x]) and r[x] > 0
                for x in ("convert_ms", "decode_ms", "prefill_ms")
            )
            assert r["order"] == len(trials[size, probe])
            assert r["mode"] == MODES[(r["order"] + probe) % len(MODES)]
            trials[size, probe].append(r)
        assert len(trials) == 24
        assert len({t[0]["digest"] for t in trials.values()}) == 24
        for (size, _), rows in sorted(trials.items()):
            assert len(rows) == len(MODES)
            for col in (
                "answer",
                "depth",
                "digest",
                "prefill_ms",
                "prefill_peak",
                "layers",
                "dtype",
            ):
                assert len({row[col] for row in rows}) == 1, col
            b = {r["mode"]: r["cache_bytes"] for r in rows}
            # One group of 64 values costs four additional bytes in the affine cache.
            shape = re.fullmatch(r"(\d+) full × (\d+) KV × (\d+)", model["layout"])
            layers, heads, width = map(int, shape.groups())
            assert rows[0]["layers"] == layers
            assert b["full"] == 2 * 2 * layers * heads * width * size
            assert b["a4"] * 32 == 9 * b["full"] and b["a8"] * 32 == 17 * b["full"]
            assert b["ring"] * size == b["full"] * 512
            # The published 4-bit, width-128 buffers use 132 bytes per K/V pair.
            assert width == 128 and b["tq4"] * 128 == 33 * b["full"]
            observations.extend(rows)
    return observations


def replay_csv(data):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    fields = [
        "model",
        "prefix",
        "probe",
        "depth",
        "mode",
        "order",
        "answer",
        "prediction",
        "steps",
        "cache_bytes",
        "convert_ms",
        "decode_ms",
        "prefill_ms",
        "ready_bytes",
        "peak_bytes",
        "prefill_peak",
        "layers",
        "dtype",
        "digest",
    ]
    writer.writerow(
        fields
        + [
            "correct",
            "steps_per_second",
            *["logit_" + letter for letter in "ABCD"],
            "revision",
            "pinned_files",
        ]
    )
    for row in data["mac"]:
        model = data["models"][row["model"]]
        writer.writerow(
            [row[k] for k in fields]
            + [
                int(row["prediction"] == row["answer"]),
                round(1000 * row["steps"] / row["decode_ms"], 5),
                *row["logits"],
                model["rev"],
                model["files"],
            ]
        )
    return stream.getvalue()


def summary(data):
    """Render a readable export for GitHub, with rates kept per model and size."""
    from statistics import median

    lines = [
        "# 🍎 M5 Pro · text retrieval",
        "",
        "[Interactive view](https://dmoliveira.github.io/kv-cache-atlas/#mac) · [Procedure](README.md) · [All 360 observations](../docs/data/mac.csv)",
        "",
        "Each row covers 12 four-choice lookups, split evenly across three depths. Within each block, all five policies start from the same prefill. The first row is the 16-bit baseline.",
        "",
        "KV counts cache buffers at the end of setup. Timings and rates are medians. Each decode consists of 20 fixed question tokens. The MLX decode peak includes the model and the shared full prefix. A standalone server can have a different peak.",
    ]
    grouped = defaultdict(list)
    for r in data["mac"]:
        grouped[r["model"], r["prefix"], r["mode"]].append(r)
    names = [
        "Full KV",
        "Affine 8-bit",
        "Affine 4-bit",
        "TurboQuant 4-bit",
        "Rotating 512",
    ]
    for model in dict.fromkeys(r["model"] for r in data["mac"]):
        m = data["models"][model]
        lines.extend(
            [
                "",
                f"## {m['name']}",
                "",
                f"[Pinned weights]({m['files']}) · [Raw measurements](runs/{model}.jsonl)",
            ]
        )
        if model == "phi":
            lines.extend(
                [
                    "",
                    "The Phi experiment uses a local MLX-VLM adapter to decode with TurboQuant.",
                ]
            )
        for size in PREFIXES:
            baseline = grouped[model, size, "full"]
            prefill = median(r["prefill_ms"] for r in baseline)
            lines.extend(
                [
                    "",
                    f"### {size:,} tokens · {prefill:,.1f} ms prefill",
                    "",
                    "| Policy | KV MiB | Setup ms | Steps/s | Peak GiB | Early | Middle | Late | Total |",
                    "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for mode, name in zip(MODES, names, strict=True):
                rows = grouped[model, size, mode]
                url = f"https://dmoliveira.github.io/kv-cache-atlas/#mac?model={model}&prefix={size}&mode={mode}"
                kv = rows[0]["cache_bytes"] / 2**20
                setup = median(r["convert_ms"] for r in rows)
                speed = median(r["steps"] * 1000 / r["decode_ms"] for r in rows)
                peak = median(r["peak_bytes"] for r in rows) / 2**30
                scores = [
                    sum(
                        r["prediction"] == r["answer"]
                        for r in rows
                        if r["depth"] == depth
                    )
                    for depth in DEPTHS
                ]
                marks = " | ".join(f"{score}/4" for score in scores)
                lines.append(
                    f"| [{name}]({url}) | {kv:.7g} | {setup:.2f} | {speed:.2f} | {peak:.2f} | {marks} | **{sum(scores)}/12** |"
                )
    return "\n".join(lines) + "\n"
