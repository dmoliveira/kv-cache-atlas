"""Validate matched position trials and preserve the original grade alongside completion."""

import csv
import io
import json

from depth_data import ROOT, rows_from, validate
from field_stop import replay
from move import MODES


def move_data(depth):
    rows = []
    prompts = {}
    for model in ("vl8", "vl4"):
        for r in model_rows(depth, model):
            case = (r["index"], r["shift"], r["asked"])
            identity = tuple(
                r[f]
                for f in (
                    "prefix_sha256",
                    "input_sha256",
                    "key",
                    "target",
                    "target_token",
                    "prefix",
                    "question",
                )
            )
            assert prompts.setdefault(case, identity) == identity
            r.update(replay(r))
            rows.append(r)
    assert len(prompts) == 27
    return rows


def model_rows(depth, model):
    old = {
        (r["index"], r["mode"], r["asked"] - 1): r
        for r in depth["rows"]
        if r["model"] == model
        and r["index"] >= 3
        and r["mode"] in MODES
        and 1 <= r["asked"] <= 3
    }
    assert len(old) == 27
    rows = rows_from(ROOT, model + "-move")
    assert len(rows) == 81
    seq = iter(rows)
    prefixes, inputs, offsets = {}, {}, {}
    for i in range(3, 6):
        for shift in range(3):
            order = (i + shift) % 3
            for k, m in enumerate(MODES[order:] + MODES[:order]):
                for j in range(3):
                    r = next(seq)
                    orig = old[i, m, j]
                    assert (
                        r["index"],
                        r["shift"],
                        r["mode"],
                        r["asked"],
                        r["order"],
                    ) == (i, shift, m, j, k)
                    validate(r, orig["sign_hashes"])
                    assert all(
                        r[f] == orig[f]
                        for f in (
                            "key",
                            "target",
                            "model",
                            "prefix",
                            "question",
                            "cache_bytes",
                        )
                    )
                    assert (
                        prefixes.setdefault((i, shift), r["prefix_sha256"])
                        == r["prefix_sha256"]
                    )
                    assert (
                        inputs.setdefault((i, shift, j), r["input_sha256"])
                        == r["input_sha256"]
                    )
                    assert (
                        offsets.setdefault((i, shift, j), r["target_token"])
                        == r["target_token"]
                    )
                    r["third"] = 3 * r["target_token"] // r["prefix"]
                    assert r["third"] == (j + shift) % 3
                    r["finished_hit"] = int(r["numeric_score"] and r["stop"] == "eog")
                    r["output_tokens"] = len(r["tokens"])
                    if not shift:
                        assert all(
                            orig[f] == r[f]
                            for f in ("prefix_sha256", "input_sha256", "target_token")
                        )
                        r["repeat_match"] = orig["tokens"] == r["tokens"]
                    else:
                        r["repeat_match"] = None
    assert len(set(prefixes.values())) == 9 and len(set(inputs.values())) == 27
    return rows


def move_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                k: json.dumps(v, ensure_ascii=False)
                if isinstance(v, list) or k == "response" or k.endswith("_response")
                else v
                for k, v in row.items()
            }
        )
    return buf.getvalue()


def move_pairs(rows):
    """Compare caches on identical inputs. Rotation changes the prompt digest."""
    for model in sorted({r["model"] for r in rows}):
        yield from model_pairs([r for r in rows if r["model"] == model], model)


def model_pairs(rows, model):
    for grade in ("numeric_score", "finished_hit"):
        for label, third in (("all", None), ("early", 0), ("middle", 1), ("late", 2)):
            for base, candidate in (
                ("full", "tq42"),
                ("full", "first-92"),
                ("tq42", "first-92"),
            ):
                meta = {
                    "model": model,
                    "panel": f"{grade}-{label}",
                    "baseline": base,
                    "candidate": candidate,
                }
                runs = {}
                for side, mode in (("baseline", base), ("candidate", candidate)):
                    meta[side + "_seed"] = None if mode == "full" else 0
                    runs[side] = [
                        {
                            "task_id": r["input_sha256"],
                            "passed": bool(r[grade]),
                            "turns": 1,
                            "prompt_tokens": r["prefix"] + r["question"],
                            "cached_prompt_tokens": r["prefix"],
                            "completion_tokens": len(r["tokens"]),
                            "elapsed_seconds": (r["wall_ms"] + r["setup_ms"] / 3)
                            / 1000,
                        }
                        for r in rows
                        if r["mode"] == mode and (third is None or r["third"] == third)
                    ]
                    assert len(runs[side]) == (27 if third is None else 9)
                    meta[side + "_passed"] = sum(r["passed"] for r in runs[side])
                    meta[side + "_output_tokens"] = sum(
                        r["completion_tokens"] for r in runs[side]
                    )
                assert all(
                    a["task_id"] == b["task_id"]
                    for a, b in zip(runs["baseline"], runs["candidate"], strict=True)
                )
                yield meta, runs
