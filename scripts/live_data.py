"""Pair two fresh decodes, then compare them with the archived replay."""

import csv
import io
import json

from depth_data import ROOT, rows_from, validate
from field_stop import boundary
from move import MODES

LOCKED = (
    "model",
    "index",
    "asked",
    "shift",
    "mode",
    "order",
    "key",
    "target",
    "prefix",
    "question",
    "input_sha256",
    "prefix_sha256",
    "cache_bytes",
    "target_token",
    "cap",
    "seed",
)
ARMS = ("natural", "field")


def live_data(previous):
    pairs = []
    for model in ("vl4", "vl8"):
        logs = rows_from(ROOT, model + "-live")
        assert len(logs) == 162
        it = iter(logs)
        for old in (r for r in previous if r["model"] == model):
            arms = {}
            first = (
                old["index"] + old["shift"] + old["asked"] + MODES.index(old["mode"])
            ) % 2
            pair = {k: old[k] for k in (*LOCKED, "third", "replay_tokens")}
            pair["first_arm"] = ARMS[first]
            for seq in range(2):
                r = next(it)
                arm = ARMS[(first + seq) % 2]
                assert r["arm"] == arm and r["sequence"] == seq
                assert all(r[k] == old[k] for k in LOCKED)
                value, n = boundary(r["response"], r["tokens"])
                closed = arm == "field" and value is not None
                validate(r, old["sign_hashes"], field_stop=closed)
                if closed:
                    assert n == len(r["tokens"])
                arms[arm] = r
                for name in (
                    "stop",
                    "response",
                    "wall_ms",
                    "first_ms",
                    "numeric_score",
                ):
                    pair[arm + "_" + name] = r[name]
                pair[arm + "_tokens"] = len(r["tokens"])
                # EOS is evaluated but is not appended to the saved output.
                pair[arm + "_calls"] = len(r["tokens"]) + int(r["stop"] == "eog")
            a, b = arms["natural"], arms["field"]
            assert all(a[k] == b[k] for k in ("prefill_ms", "prefill_peak", "setup_ms"))
            pair.update(
                natural_repeat=int(a["tokens"] == old["tokens"]),
                replay_match=int(b["tokens"] == old["tokens"][: old["replay_tokens"]]),
                same_prefix=int(b["tokens"] == a["tokens"][: len(b["tokens"])]),
                saved_tokens=len(a["tokens"]) - len(b["tokens"]),
                saved_ms=round(a["wall_ms"] - b["wall_ms"], 5),
            )
            pairs.append(pair)
        assert next(it, None) is None
    assert len(pairs) == 162
    return pairs


def live_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                k: json.dumps(v, ensure_ascii=False) if k.endswith("_response") else v
                for k, v in row.items()
            }
        )
    return buf.getvalue()


def live_pairs(rows):
    for model in ("vl4", "vl8"):
        for mode in MODES:
            group = [r for r in rows if r["model"] == model and r["mode"] == mode]
            seed = group[0]["seed"]
            for order in ("all", *ARMS):
                subset = [r for r in group if order == "all" or r["first_arm"] == order]
                meta = {
                    "model": model,
                    "panel": mode + "-" + order,
                    "baseline": "natural",
                    "candidate": "field",
                    "baseline_seed": seed,
                    "candidate_seed": seed,
                }
                runs = {}
                for side, arm in zip(("baseline", "candidate"), ARMS, strict=True):
                    runs[side] = [
                        {
                            "task_id": r["input_sha256"],
                            "passed": bool(r[arm + "_numeric_score"]),
                            "turns": 1,
                            "prompt_tokens": r["prefix"] + r["question"],
                            "cached_prompt_tokens": r["prefix"],
                            "completion_tokens": r[arm + "_tokens"],
                            "elapsed_seconds": r[arm + "_wall_ms"] / 1000,
                        }
                        for r in subset
                    ]
                yield meta, runs
