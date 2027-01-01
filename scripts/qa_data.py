"""Check the three matched layouts for every LongBench question."""

from itertools import combinations

from depth_data import PROMPT, ROOT, rows_from, validate_decode

# isort: split
from document_qa import COUNT, TASKS, grade
from move import MODES


def qa_data(depth):
    rows = []
    cases = {}
    for model in ("vl4", "vl8"):
        signs = next(
            r["sign_hashes"]
            for r in depth["rows"]
            if r["model"] == model and r["mode"] == "tq42"
        )
        seq = iter(rows_from(ROOT, model + "-qa"))
        for i in range(COUNT * len(TASKS)):
            for j in range(len(MODES)):
                r = next(seq)
                assert (r["model"], r["index"], r["order"], r["mode"], r["asked"]) == (
                    model,
                    i,
                    j,
                    MODES[(i + j) % 3],
                    0,
                )
                assert (r["dataset"], r["sample"]) == (TASKS[i // COUNT], i % COUNT)
                assert (
                    r["query"].strip()
                    and r["target"]
                    and all(isinstance(x, str) for x in r["target"])
                )
                assert r["prefix"] > 0 and r["question"] > 0
                validate_decode(r, signs)
                assert (r["score"], r["exact"]) == grade(r["response"], r["target"])
                case = tuple(r[k] for k in (*PROMPT, "query"))
                assert cases.setdefault(i, case) == case
                stats = (r["prefill_ms"], r["prefill_peak"])
                if j == 0:
                    shared = stats
                assert stats == shared
                rows.append(r)
        assert next(seq, None) is None
    assert (
        len({r["input_sha256"] for r in rows})
        == len({r["key"] for r in rows})
        == len(cases)
    )
    return rows


def qa_pairs(rows):
    for model in ("vl4", "vl8"):
        for a, b in combinations(MODES, 2):
            for panel in ("all", *TASKS):
                meta = {
                    "model": model,
                    "panel": panel,
                    "baseline": a,
                    "candidate": b,
                    "baseline_seed": None if a == "full" else 0,
                    "candidate_seed": 0,
                }
                runs = {}
                for side, mode in (("baseline", a), ("candidate", b)):
                    runs[side] = [
                        {
                            "task_id": r["input_sha256"],
                            "passed": bool(r["exact"]),
                            "turns": 1,
                            "prompt_tokens": r["prefix"] + r["question"],
                            "cached_prompt_tokens": r["prefix"],
                            "completion_tokens": len(r["tokens"]),
                            "elapsed_seconds": (r["setup_ms"] + r["wall_ms"]) / 1000,
                        }
                        for r in rows
                        if r["model"] == model
                        and r["mode"] == mode
                        and (panel == "all" or panel == r["dataset"])
                    ]
                yield meta, runs
