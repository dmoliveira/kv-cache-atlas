"""Validate all CSV joins, rendered files, internal links and public-only boundaries."""

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import build, load
from long_data import outcomes, tasks


def check_data():
    for script in ("build.py", "chapters.py"):
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script), "--check"],
            cwd=ROOT,
            check=True,
        )
    data = build()
    entries = data["entries"]
    assert [e["n"] for e in entries] == list(range(1, len(entries) + 1))
    techniques = [e for e in entries if e["kind"] == "Technique"]
    assert len(techniques) == 235 and len(entries) == 308
    assert sum(bool(e["alt"]) for e in techniques) == 235
    assert sum(e["essential"] for e in entries) == 24
    assert sum(bool(p[6]) for p in data["papers"]) == 273
    assert len(data["papers"]) == 1192 and len(data["models"]) == 86
    assert len({r[2] for r in load("github")}) == 773
    assert len(load("engines")) == 495
    assert len({e[0] for item in entries for e in item["engines"]}) == 60
    assert len(load("source-models")) == 716
    assert len({k for g in data["groups"].values() for k in g}) == 293
    assert all(e["primary"] and data["models"][e["pick"]]["files"] for e in techniques)
    assert sum(e["status"] == "Paper only" for e in techniques) == 24
    assert sum(not e["github"] for e in techniques) == 25
    assert len(data["paths"]) == 226
    matrix = load("matrix")
    assert len(matrix) == 235
    assert sum(cell != "Unknown" for r in matrix for cell in r[10:-7]) == 429
    assert sum(bool(r[8]) for r in matrix) == 235
    assert all(
        r[6].startswith("https://huggingface.co/") and "/tree/" in r[6] for r in matrix
    )
    assert (
        sum(
            r[6].endswith(data["models"][e["pick"]]["rev"])
            for r, e in zip(matrix, techniques, strict=True)
        )
        == 235
    )
    mapped = [
        (name, r) for paths in data["paths"].values() for name, r in paths.items()
    ]
    assert len(mapped) == 429 and len({p for p, r in mapped}) == 49
    assert (
        len(data["targets"]) == 234 and sum(map(len, data["targets"].values())) == 449
    )
    refs = [t for group in data["targets"].values() for t in group]
    assert len({t["files"] for t in refs}) == 115
    assert len({t["repo"] for t in refs}) == 113
    assert data["targets"]["gatesight"][0]["files"].endswith(
        "1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0"
    )
    assert data["targets"]["proofkv"][-1]["role"] == "Trained checkpoint"
    assert data["paths"]["tailkeep"]["Metal"]["status"] == "Research code"
    assert data["paths"]["gatesight"]["vLLM"]["status"] == "External integration"
    assert data["paths"]["memento"]["vLLM"]["status"] == "Reported experiment"
    assert data["paths"]["snap"]["MLX-VLM"]["status"] == "Adaptation"
    assert data["models"]["vl25"]["kv"] == [
        0.109,
        0.219,
        0.438,
        0.875,
        1.75,
        3.5,
        None,
        None,
    ]
    assert {e["id"] for e in techniques if e["id"] not in data["targets"]} == {
        "depthweave"
    }
    assert (
        sum(
            all(r["role"] == "Study family" for r in refs)
            for refs in data["targets"].values()
        )
        == 141
    )
    assert sum(r["status"] == "Reported experiment" for _, r in mapped) == 19
    assert data["paths"]["cardea"]["vLLM"]["status"] == "Reported experiment"
    assert data["paths"]["mla4"]["TensorRT-LLM"]["status"] == "Upstream"
    assert sum(bool(e["altNote"]) for e in techniques) == 30
    for row, e in zip(matrix, techniques, strict=True):
        assert row[8] == data["models"][e["alt"]]["files"]
        assert row[-1] == e["altNote"]
    assert len(data["targets"]["bits"]) == 6
    assert all(
        t["repo"].startswith("lucianbicsi/")
        for t in data["targets"]["bits"]
        if t["role"] == "Codec"
    )
    assert data["paths"]["tq"]["vLLM"]["status"] == "Upstream"
    assert data["paths"]["tq"]["SGLang"]["status"] == "Unmerged proposal"
    assert data["paths"]["tq"]["MLX-LM"]["status"] == "External integration"
    assert data["paths"]["tq"]["MLX-VLM"]["status"] == "Upstream"
    assert data["paths"]["commvq"]["VeloxQuant-MLX"]["status"] == "Related feature"
    for project in ("Transformers", "SGLang", "vLLM"):
        assert data["paths"]["paged"][project]["status"] == "Upstream"
    assert data["paths"]["snap"]["MLX-LM"]["status"] == "External integration"
    assert data["paths"]["snap"]["VeloxQuant-MLX"]["status"] == "Adaptation"
    assert "MLX-LM" not in data["paths"]["commvq"]
    assert "vLLM" not in data["paths"]["bits"]
    missing = {
        "Port candidate",
        "Unmerged proposal",
        "Related feature",
        "Reported experiment",
    }
    assert (
        sum(
            any(r["status"] not in missing for r in paths.values())
            for paths in data["paths"].values()
        )
        == 205
    )
    github_links = {r[2] for r in load("github")}
    assert sum(bool(p[9]) for p in data["papers"]) == 231
    refs = {url for p in data["papers"] for url in p[9]}
    assert len(refs) == 444 and refs <= github_links
    for _, r in mapped:
        for link in (r["source"], r["extra"]):
            if link.startswith("https://github.com/"):
                assert link in github_links, link
    studies = {study["id"]: study for study in data["benchmarks"]}
    settings = [setting for study in studies.values() for setting in study["sets"]]
    assert len(studies) == 67 and len(settings) == 163
    assert sum(len(s["rows"]) for s in settings) == len(load("benchmarks")) == 714
    assert {e["id"] for e in entries if e["name"].startswith("AsymKV")} == {
        "asymmerge",
        "asymbits",
    }
    assert studies["asymbits"]["sets"][0]["rows"][-1][1:] == ["85.27", "65.50"]
    assert studies["asymshort"]["sets"][0]["rows"][-1][1:] == ["38.77", "58.12"]
    assert studies["asymmerge"]["sets"][0]["rows"][-1][1:] == ["39.39", "43.95"]
    assert studies["kvmix"]["sets"][0]["rows"][2][1:] == ["11.97", "8.73"]
    assert studies["ratequant"]["sets"][1]["rows"][1][1:] == ["9.88", "9.59"]
    assert studies["pmkvqspeed"]["sets"][0]["rows"][-1][1:] == ["424.72", "269.51"]
    assert studies["pmkvq"]["sets"][0]["rows"][2][1:] == ["40.21", "28.96"]
    for config in studies["multialloc"]["sets"]:
        assert len({v for _, v, _ in config["rows"][1:]}) == 1
        assert len(config["rows"]) == 5
    assert studies["allotrope"]["sets"][0]["rows"][2][1:] == ["1261", "56.9"]
    assert data["paths"]["ratequant"]["VeloxQuant-MLX"]["status"] == "Adaptation"
    assert (
        data["paths"]["asymmerge"]["KVCache-Factory"]["status"]
        == "External integration"
    )
    for project in ("vLLM", "SGLang"):
        assert data["paths"]["allotrope"][project]["status"] == "Reported experiment"
    assert studies["defect"]["sets"][0]["rows"][2] == ["TurboQuant", "4.61", "68.19"]
    assert studies["spill"]["sets"][1]["rows"][0] == ["Window + search", "22.2", "33.3"]
    assert studies["quill"]["sets"][1]["rows"][1] == ["KeyDiff", "35.53", "37.56"]
    assert data["paths"]["nova"]["SGLang"]["status"] == "Research code"
    assert data["paths"]["fas"]["KVpress"]["status"] == "External integration"
    assert data["targets"]["spill"][-1]["role"] == "Trained checkpoint"
    assert studies["nvfp4mla"]["sets"][1]["rows"][-1] == ["NVFP4 MLA", "9072", "80.28"]
    assert studies["turboquant"]["sets"][0]["rows"][-1] == ["3-bit NC", "104", "72"]
    assert studies["lastkv"]["sets"][0]["rows"][-1] == ["LastKV", "2", "62.0"]
    assert studies["kvbits"]["sets"][2]["rows"][-1] == ["KVBits", "2.05", "49.62"]
    assert studies["peak"]["sets"][0]["rows"][0] == ["Eviction alone", "34.1", "804"]
    assert studies["peak"]["sets"][0]["rows"][-1] == ["Eviction + 3-bit", "18.2", "851"]
    assert studies["speed"]["sets"][1]["rows"][1] == ["K8 V4", "7113", "15.0"]
    assert studies["kvquant"]["right"][2] == "lower"
    assert studies["kivi"]["source"][1].endswith("#page=9")
    assert studies["lookaheadkv"]["sets"][0]["rows"][-1] == [
        "LookaheadKV",
        "69.45",
        "54.83",
    ]
    assert studies["faithfulness"]["sets"][0]["rows"][4] == ["HeadKV", "48.1", "61.1"]
    assert studies["dropkv"]["sets"][1]["rows"][2] == ["PyramidKV", "78.6", "74.38"]
    assert studies["fastkv"]["sets"][2]["rows"][-1] == ["FastKV", "10", "77.2"]
    assert studies["grkv"]["sets"][2]["rows"][-1][-2:] == ["31.68", "22.43"]
    assert data["paths"]["drop"]["KVpress"]["status"] == "Library"
    assert data["paths"]["drop"]["MLX-LM"]["status"] == "Port candidate"
    assert data["paths"]["lookkv"]["Transformers"]["status"] == "Research code"
    assert all(
        r["id"] in data["targets"] for r in techniques if r["id"] != "depthweave"
    )
    for k, expected in {
        "l31": 4,
        "q4": 4.5,
        "phi": 6.25,
        "qw4": 0.625,
        "kimi": 0.246,
        "ds": 8.438,
    }.items():
        assert data["models"][k]["kv"][4] == expected
    for m in data["models"].values():
        for i, kv in enumerate(m["kv"]):
            if kv is not None:
                assert (
                    kv > 0 and m["weight"] and (not m["cap"] or m["cap"] >= 2048 * 2**i)
                )
    assert studies["visibility"]["sets"][0]["rows"][0] == ["SnapKV", "13", "25"]
    assert studies["taskpress"]["sets"][1]["rows"][-1] == ["TaskPress", "10.6", "68.4"]
    assert studies["proofkv"]["sets"][2]["rows"][-1] == ["ProofKV", "69.3", "64.6"]
    assert studies["tailkeep"]["sets"][2]["rows"][-1] == ["TailKeep", "50.60", "0.6802"]
    assert studies["tqmrcr"]["sets"][0]["rows"][-1] == ["3-bit NC", "3", "31.2"]
    assert studies["lastscale"]["sets"][3]["rows"][-1] == ["LastKV", "11", "833.2"]
    assert studies["bitsdetail"]["sets"][1]["rows"][-1] == [
        "KVBits + SnapKV",
        "45.00",
        "16.83",
    ]
    assert studies["contrast"]["sets"][0]["rows"][-1] == [
        "ContrastKV",
        "62.00",
        "27.20",
    ]
    assert studies["baton"]["sets"][0]["rows"][-2] == [
        "BatonKV 1R MaxPct",
        "83.75",
        "63.32",
    ]
    assert studies["daric"]["sets"][0]["rows"][-1] == ["DARIC", "1417.39", "68.40"]
    assert studies["ordercheck"]["left"][2] == studies["kvboost"]["right"][2] == "lower"
    assert studies["repurpose"]["sets"][0]["rows"][1][-1] == "0.50"
    assert studies["recache"]["sets"][1]["rows"][-1][-2:] == ["60.8", "92.8"]
    fork = "Tangram (vLLM fork)"
    assert {k for k, v in data["paths"].items() if fork in v} == {
        "tangram",
        "snap",
        "fastzip",
        "keydiff",
        "tova",
        "expected",
        "stream",
    }
    assert all(
        p[fork]["status"] == "Research code"
        for p in data["paths"].values()
        if fork in p
    )
    assert data["paths"]["redknot"]["vLLM"]["status"] == "External integration"
    assert (
        data["paths"]["redknot"]["SGLang"]["source"]
        != data["paths"]["redknot"]["vLLM"]["source"]
    )
    assert data["paths"]["daric"]["vLLM"]["status"] == "External integration"
    assert "ordercheck" not in data["paths"]
    check_reuse(data["reuse"])
    check_guides(data["reuse"])
    check_allocation(data["allocation"])
    check_visibility(data["visibility"])
    check_long(data["long"])
    check_samples(data["transfer"])
    check_seeds(data)
    check_depth(data["depth"])
    check_move(data["move"])
    check_qa(data)
    check_extended(data)
    check_live(data)
    check_replay(data)
    mac = data["mac"]
    assert len(mac) == len(load("mac")) == 360
    assert Counter(r["model"] for r in mac) == {"vl4": 120, "vl8": 120, "phi": 120}
    assert len({(r["model"], r["digest"]) for r in mac}) == 72
    for key in ("vl4", "vl8", "phi"):
        assert data["models"][key]["files"] in {
            t["files"] for t in data["targets"]["tq"] if t["role"] == "Atlas benchmark"
        }
    held = [r for r in mac if r["model"] == "vl4" and r["prefix"] == 4096]
    assert Counter(r["mode"] for r in held if r["answer"] == r["prediction"]) == {
        "full": 12,
        "a8": 12,
        "a4": 12,
        "tq4": 12,
        "ring": 5,
    }
    assert {r["cache_bytes"] for r in held if r["mode"] == "tq4"} == {155713536}
    assert Counter(r["mode"] for r in mac if r["answer"] == r["prediction"]) == {
        "full": 70,
        "a8": 70,
        "a4": 72,
        "tq4": 70,
        "ring": 39,
    }
    assert len(data["cache"]) == 15 and len(data["layers"]) == 5
    assert all(row[7] == "True" for row in data["cache"]) and all(
        row[8] == "True" for row in data["layers"]
    )
    assert Counter(entry["route"] for entry in techniques)["MLX adaptation"] == 31
    assert next(e["route"] for e in techniques if e["id"] == "commvq") == "Port needed"
    print(
        "Research counts, paired benchmarks, configuration limits and synthetic results passed."
    )


def check_replay(data):
    import csv

    from field_stop import boundary

    assert boundary(" **1234567", [1]) == (None, 1)
    assert boundary(" **12345678**", [1]) == (None, 1)
    assert boundary(" **12,34,567**", [1]) == (None, 1)
    assert boundary(" **1234567**", [3070, 16, 17, 18, 19, 20, 21, 22, 334]) == (
        "1234567",
        9,
    )
    for name, rows in (("depth", data["depth"]["rows"]), ("move", data["move"])):
        with (ROOT / f"docs/data/{name}.csv").open() as f:
            for r, c in zip(rows, csv.DictReader(f), strict=True):
                assert 0 <= int(c["replay_tokens"]) <= len(r["tokens"])
                assert bool(int(c["replay_tokens"])) == bool(r["tokens"])
                assert int(c["field_correct"]) == (c["field_value"] == r["target"])
                assert (
                    not c["field_value"]
                    or int(c["field_correct"]) == r["numeric_score"]
                )
                if not c["field_value"]:
                    assert int(c["replay_tokens"]) == len(r["tokens"])
    depth = data["depth"]["rows"]
    assert sum(not r["tokens"] for r in depth) == 82
    assert sum(r["field_value"] is not None for r in depth) == 1019
    assert sum(r["field_correct"] for r in depth) == 810


def check_extended(data):
    import csv
    import json

    from document_qa import grade
    from extended_data import extended_pairs

    rows = data["extended"]
    assert len(rows) == 36
    assert sum(r["short_stop"] == "cap" for r in rows) == 18
    assert len({(r["model"], r["input_sha256"], r["mode"]) for r in rows}) == 36
    with (ROOT / "docs/data/extended.csv").open(newline="") as f:
        for r, rec in zip(rows, csv.DictReader(f), strict=True):
            assert r["short_tokens"] <= r["source_tokens"] <= r["long_tokens"]
            assert (
                r["source_limit"]
                == {"qasper": 128, "multifieldqa_en": 64, "2wikimqa": 32}[r["dataset"]]
            )
            for arm in ("short", "source", "long"):
                response = json.loads(rec[arm + "_response"])
                assert response == r[arm + "_response"]
                assert grade(response, r["target"]) == (
                    float(rec[arm + "_score"]),
                    int(rec[arm + "_exact"]),
                )
            if r["source_limit"] == 32:
                assert r["source_response"] == r["short_response"]
            if r["source_limit"] >= r["long_tokens"]:
                assert r["source_response"] == r["long_response"]
    groups = list(extended_pairs(rows))
    assert len(groups) == 6
    for _, pair in groups:
        assert len(pair["baseline"]) == 6
        for a, b in zip(pair["baseline"], pair["candidate"], strict=True):
            assert a["task_id"] == b["task_id"] and a["turns"] == b["turns"] == 1
            assert a["completion_tokens"] <= b["completion_tokens"]


def check_qa(data):
    import csv
    import json

    from document_qa import grade
    from qa_data import qa_pairs

    assert grade("A new, NEW plan!", ["no", "the new plan"]) == (0.8, 0)
    assert grade("Green, blue.", ["blue green"]) == (1, 0)
    assert grade("THE apple!", ["fruit", "an apple"]) == (1, 1)
    assert grade("", [""]) == (0, 0)
    rows = data["qa"]
    assert len(rows) == 108
    with (ROOT / "docs/data/qa.csv").open(newline="") as f:
        for record, r in zip(csv.DictReader(f), rows, strict=True):
            assert json.loads(record["response"]) == r["response"]
            assert json.loads(record["target"]) == r["target"]
            assert grade(r["response"], r["target"]) == (
                float(record["score"]),
                int(record["exact"]),
            )
    groups = list(qa_pairs(rows))
    assert len(groups) == 24
    for meta, sides in groups:
        assert len(sides["baseline"]) == (18 if meta["panel"] == "all" else 6)
        for a, b in zip(sides["baseline"], sides["candidate"], strict=True):
            assert a["task_id"] == b["task_id"]
            assert a["turns"] == b["turns"] == 1


def check_live(data):
    import csv
    import json

    from live_data import live_pairs
    from panels import numeric_answer

    rows = data["live"]
    with (ROOT / "docs/data/live.csv").open() as f:
        records = list(csv.DictReader(f))
    assert len(rows) == len(records) == 162
    assert len({(r["model"], r["mode"], r["input_sha256"]) for r in rows}) == 162
    for record, r in zip(records, rows, strict=True):
        assert r["natural_repeat"] == r["replay_match"] == r["same_prefix"] == 1
        assert r["field_tokens"] == r["replay_tokens"]
        assert r["saved_tokens"] == r["natural_tokens"] - r["field_tokens"]
        assert r["saved_ms"] == round(r["natural_wall_ms"] - r["field_wall_ms"], 5)
        for arm in ("field", "natural"):
            response = json.loads(record[arm + "_response"])
            assert response == r[arm + "_response"]
            assert int(record[arm + "_numeric_score"]) == (
                numeric_answer(response) == r["target"]
            )
            assert int(record[arm + "_calls"]) == r[arm + "_tokens"] + (
                r[arm + "_stop"] == "eog"
            )
    for key, total in (
        ("natural_tokens", 2504),
        ("field_tokens", 1534),
        ("natural_numeric_score", 160),
        ("field_numeric_score", 160),
    ):
        assert sum(r[key] for r in rows) == total
    assert sum(r["saved_ms"] > 0 for r in rows) == 128
    capped = [r for r in rows if r["natural_stop"] == "cap"]
    assert len(capped) == 37 and sum(r["saved_tokens"] for r in capped) == 846
    assert all(r["saved_ms"] > 0 for r in capped)
    groups = list(live_pairs(rows))
    assert len(groups) == 18
    for summary, pair in groups:
        b, c = pair["baseline"], pair["candidate"]
        assert len(b) == len(c)
        assert len(b) == 27 if summary["panel"].endswith("-all") else len(b) in (13, 14)
        for x, y in zip(b, c, strict=True):
            assert x["task_id"] == y["task_id"] and x["turns"] == y["turns"] == 1
            assert x["passed"] == y["passed"]
            assert x["completion_tokens"] >= y["completion_tokens"]


def check_move(rows):
    import csv
    import json

    from panels import numeric_answer

    with (ROOT / "docs/data/move.csv").open() as f:
        records = list(csv.DictReader(f))
    assert len(records) == len(rows) == 162
    groups = {}
    for r, c in zip(rows, records, strict=True):
        assert json.loads(c["tokens"]) == r["tokens"]
        assert json.loads(c["response"]) == r["response"]
        hit = numeric_answer(r["response"]) == r["target"]
        assert int(c["numeric_score"]) == hit
        assert int(c["finished_hit"]) == (hit and len(r["tokens"]) < 32)
        assert int(c["output_tokens"]) == len(r["tokens"])
        key = r["model"], r["key"], r["target"], r["mode"]
        groups.setdefault(key, []).append(r)
    assert len(groups) == 54
    for group in groups.values():
        assert sorted(r["third"] for r in group) == [0, 1, 2]
        assert len({r["input_sha256"] for r in group}) == 3
        assert len({r["prefix"] for r in group}) == 1
    assert sum(r["repeat_match"] is True for r in rows) == 54
    for model, mode, hits, correct, tokens, replay in (
        ("vl4", "full", [9, 9, 9], 27, 297, 270),
        ("vl4", "tq42", [7, 5, 9], 25, 378, 264),
        ("vl4", "first-92", [8, 6, 8], 27, 399, 265),
        ("vl8", "full", [9, 9, 9], 27, 274, 247),
        ("vl8", "tq42", [7, 4, 5], 27, 512, 245),
        ("vl8", "first-92", [6, 2, 2], 27, 644, 243),
    ):
        sample = [r for r in rows if r["model"] == model and r["mode"] == mode]
        assert sum(r["numeric_score"] for r in sample) == correct
        assert sum(r["field_correct"] for r in sample) == correct
        assert sum(r["replay_tokens"] for r in sample) == replay
        assert [
            sum(r["finished_hit"] for r in sample if r["third"] == t) for t in range(3)
        ] == hits
        assert sum(r["output_tokens"] for r in sample) == tokens


def check_depth(data):
    import csv
    import json

    from depth_data import GROUPS, depth_pairs, validate
    from reuse_data import first_number, numeric_answer

    with (ROOT / "docs/data/depth.csv").open() as stream:
        exported = list(csv.DictReader(stream))
    rs = data["rows"]
    assert len(exported) == len(rs) == len(load("depth")) == 1536
    assert len({r["input_sha256"] for r in rs}) == 48
    assert sum(r["repeat_match"] is not None for r in rs) == 192
    assert len({r["key"] for r in rs}) == len({r["target"] for r in rs}) == 48
    for r, rec in zip(rs, exported, strict=True):
        assert json.loads(rec["response"]) == r["response"]
        assert json.loads(rec["tokens"]) == r["tokens"]
        assert int(rec["score"]) == (first_number(r["response"]) == r["target"])
        assert int(rec["numeric_score"]) == (
            numeric_answer(r["response"]) == r["target"]
        )
        assert int(rec["finished_hit"]) == int(
            r["numeric_score"] and r["stop"] == "eog"
        )
        assert int(rec["completion_tokens"]) == len(r["tokens"])
        assert int(rec["target_token"]) == r["target_token"] < r["prefix"]
        assert int(rec["cache_bytes"]) == r["bytes_per_head"] * r["prefix"] * 288
    for model in ("vl4", "vl8"):
        for m in data["modes"]:
            subset = [
                r
                for r in rs
                if r["model"] == model and r["mode"] == m and r["split"] == "new"
            ]
            assert Counter(3 * r["target_token"] // r["prefix"] for r in subset) == {
                0: 9,
                1: 8,
                2: 7,
            }
        assert r["split"] == ("original" if r["index"] < 3 else "new")
        assert (rec["selected"] == "True") == (
            r["mode"] in data["chosen"][r["model"]].values()
        )
    for size, low in ((84, 2), (92, 3)):
        layouts = [data["modes"][mode]["keys"] for mode in GROUPS[size]]
        assert len({tuple(layout) for layout in layouts}) == 6
        for layout in layouts:
            assert Counter(layout) == {low: 18, 4: 18}
        for first, second in zip(layouts[::2], layouts[1::2], strict=True):
            assert all(a + b == 4 + low for a, b in zip(first, second, strict=True))
        for model in ("vl4", "vl8"):
            ranks = []
            for m in GROUPS[size]:
                group = [
                    r
                    for r in rs
                    if r["model"] == model and r["mode"] == m and r["index"] < 3
                ]
                assert len(group) == 24 and {r["bytes_per_head"] for r in group} == {
                    size
                }
                ranks.append(
                    (
                        -sum(r["numeric_score"] for r in group),
                        sum(len(r["tokens"]) for r in group),
                    )
                )
            assert (
                data["chosen"][model][str(size)]
                == GROUPS[size][ranks.index(min(ranks))]
            )
    sample = next(r for r in rs if r["mode"] == "first-84")
    for patch in (
        {"seed": 1},
        {"cache_bytes": sample["cache_bytes"] + 1},
        {"key_bits": "3" * 36},
        {"numeric_score": 1 - sample["numeric_score"]},
        {"sign_hashes": []},
        {"value_bits": 4},
    ):
        try:
            validate({**sample, **patch}, sample["sign_hashes"])
        except AssertionError:
            continue
        raise AssertionError(
            "Accepted inconsistent layer schedule, size, signs or grade"
        )
    with (ROOT / "docs/data/depth-pairs.csv").open() as stream:
        pairs = list(csv.DictReader(stream))
    assert len(pairs) == len(load("depth-pairs")) == 96
    assert sum(int(r["losses"]) > 0 for r in pairs) == 48
    assert all(
        int(r["losses"])
        or int(r["prompts_with_more_output_tokens"])
        or int(r["prompts_with_more_elapsed_time"])
        for r in pairs
    )
    for rec, (summary, runs) in zip(pairs, depth_pairs(data), strict=True):
        for field, metric in [
            ("prompts_with_more_output_tokens", "completion_tokens"),
            ("prompts_with_more_elapsed_time", "elapsed_seconds"),
        ]:
            assert int(rec[field]) == sum(
                round(y[metric] - x[metric], 9) > 0
                for x, y in zip(runs["baseline"], runs["candidate"], strict=True)
            )
        assert rec == {k: str(v) for k, v in summary.items()}
        assert summary["candidate_turns"] == summary["baseline_turns"] == 24
        assert (
            summary["gains"] - summary["losses"]
            == summary["candidate_passed"] - summary["baseline_passed"]
        )
        assert summary["candidate_bytes_per_head"] - summary[
            "baseline_bytes_per_head"
        ] in (0, -8, 8)
        assert {r["task_id"] for r in runs["baseline"]} == {
            r["task_id"] for r in runs["candidate"]
        }
    print(
        "Checked 36-layer schedules, 1,536 answers, original-only selection and 96 comparisons."
    )


def check_seeds(data):
    import csv
    import json

    from reuse_data import first_number, numeric_answer
    from seed_data import check_answer, pair_runs, stability
    from transfer_data import score

    batch = data["seeds"]
    tasks, lookups = batch["rows"], batch["lookups"]
    assert batch["seeds"] == (0, 17, 42)
    assert len(tasks) == len(load("seeds")) == 468
    assert len(lookups) == len(load("seed-lookups")) == 624
    assert len(load("seed-pairs")) == 142
    assert Counter(r["origin"] for r in lookups) == {
        "tasks": 48,
        "allocation": 240,
        "lookup": 336,
    }
    assert sum(r["cap"] == 128 for r in tasks) == 78
    for key, total in (("repeat_32", 72), ("repeat_128", 12), ("repeat_grid", 30)):
        assert Counter(r[key] for r in tasks) == {True: total, None: 468 - total}
    assert (
        sum(r["repeat_grid"] is not None or r["repeat_32"] is not None for r in tasks)
        == 90
    )

    for fname, rows in (("seeds", tasks), ("seed-lookups", lookups)):
        with (ROOT / "docs/data" / (fname + ".csv")).open(
            newline="", encoding="utf-8"
        ) as src:
            for r, entry in zip(rows, csv.DictReader(src), strict=True):
                assert r["response"] == json.loads(entry["response"])
                assert r["tokens"] == json.loads(entry["tokens"])
                assert r["targets"] == json.loads(entry["targets"])
                assert r["digest"] == entry["digest"]
                assert r["cache_bytes"] == r["prefix"] * 147456 * float(
                    entry["prefix_ratio"]
                )
                assert len(r["tokens"]) == int(entry["output_tokens"])
                if fname == "seeds":
                    assert r["early"] == json.loads(entry["early"])
                    expected = score(r["task"], r["targets"], r["response"])
                    assert score(r["task"], r["targets"], r["early"]) == float(
                        entry["short_score"]
                    )
                else:
                    assert (
                        r["setup_uses"]
                        == {"allocation": 8, "tasks": 1, "lookup": 7}[r["origin"]]
                    )
                    expected = int(numeric_answer(r["response"]) == r["targets"][0])
                    assert int(first_number(r["response"]) == r["targets"][0]) == int(
                        entry["strict_score"]
                    )
                assert expected == float(entry["score"])

    for model in ("vl4", "vl8"):
        tb = [r for r in tasks if r["model"] == model]
        lb = [r for r in lookups if r["model"] == model]
        assert len({r["digest"] for r in tb}) == 18
        assert len({r["digest"] for r in lb}) == 24
        keys = ("index", "mode", "seed")
        original = {
            tuple(r[f] for f in keys): r for r in tb if r["task"] == "niah_multikey_2"
        }
        for r in lb:
            if r["asked"] == 0:
                before = original[tuple(r[f] for f in keys)]
                assert all(
                    before[f] == r[f]
                    for f in ("tokens", "response", "prefix", "question", "targets")
                )
        by_seed = {}
        for r in tb:
            check_answer(r, by_seed)
        assert len({digest for pair in by_seed.values() for digest in pair}) == 6
        sample = next(r for r in tb if r["seed"] == 0)
        for change in (
            {"seed": 1},
            {"sign_hashes": by_seed[17]},
            {"cache_bytes": sample["cache_bytes"] + 1},
        ):
            try:
                check_answer({**sample, **change}, by_seed)
            except AssertionError:
                continue
            raise AssertionError(
                "Accepted an inconsistent seed, sign vector or cache size"
            )
        for subset in (tb, lb):
            for mode in ("tq4", "tq42", "tq3", "tq24"):
                hits, counts, changed = stability(subset, mode)
                assert sum(counts) == len(subset) // 13
                assert sum(hits) == sum(i * n for i, n in enumerate(counts))
                assert counts[1] + counts[2] <= changed <= sum(counts)
    small = [r for r in tasks if r["model"] == "vl4"]
    assert stability(small, "tq42") == ([13, 15, 14], [3, 0, 3, 12], 3)
    assert stability(small, "tq4") == ([14, 13, 13], [4, 1, 0, 13], 1)
    assert stability(small, "tq42", "short_score")[0] == [12, 12, 12]
    assert stability(small, "tq24")[1][-1] == 0

    large = [r for r in tasks if r["model"] == "vl8"]
    assert stability(large, "tq4") == ([14, 15, 14], [3, 1, 0, 14], 1)
    assert stability(large, "tq42") == ([12, 15, 15], [2, 2, 2, 12], 4)
    small_lookup = [r for r in lookups if r["model"] == "vl4"]
    large_lookup = [r for r in lookups if r["model"] == "vl8"]
    for cohort in (small_lookup, large_lookup):
        for m in ("tq4", "tq42"):
            assert stability(cohort, m) == ([24, 24, 24], [0, 0, 0, 24], 0)
        assert stability(cohort, "tq24") == ([0, 0, 0], [24, 0, 0, 0], 0)
    assert stability(large_lookup, "tq42", "strict_score")[0] == [22, 23, 23]
    assert stability(large_lookup, "tq3")[0] == [18, 19, 23]
    assert stability(small_lookup, "tq3") == ([0, 2, 4], [18, 6, 0, 0], 6)
    same_answers = {
        frozenset(
            r["digest"]
            for r in small
            if r["mode"] == m and r["seed"] == s and r["short_score"] == 1
        )
        for m in ("tq4", "tq42")
        for s in batch["seeds"]
    }
    assert len(same_answers) == 1
    panels = Counter()
    extra_tokens = []
    for summary, runs in pair_runs(batch):
        left, right = runs["baseline"], runs["candidate"]
        n = summary["prompts"]
        panels[summary["panel"]] += 1
        if (summary["panel"], summary["baseline"], summary["candidate"]) == (
            "lookups",
            "tq4",
            "tq42",
        ):
            extra_tokens.append(
                summary["candidate_completion_tokens"]
                - summary["baseline_completion_tokens"]
            )
        assert summary["baseline_turns"] == summary["candidate_turns"] == n
        assert len({r["task_id"] for r in left}) == n
        assert (
            summary["candidate_passed"] - summary["baseline_passed"]
            == summary["gains"] - summary["losses"]
        )
        for x, y in zip(left, right, strict=True):
            assert all(
                x[f] == y[f]
                for f in ("task_id", "prompt_tokens", "cached_prompt_tokens")
            )
            if summary["panel"] == "limit":
                assert x["completion_tokens"] == min(32, y["completion_tokens"])
    assert extra_tokens == [101, 62, 62, 150, 63, 197]
    assert panels == {"tasks": 58, "lookups": 58, "limit": 26}
    print(
        "TurboQuant seed controls, CSV grades, sign vectors and 142 matched comparisons passed."
    )


def check_allocation(data):
    import csv
    import json
    from statistics import mean

    def exported(name):
        with (ROOT / "docs/data" / (name + ".csv")).open(newline="") as f:
            return list(csv.DictReader(f))

    answers, checks, pairs = map(
        exported, ("allocation", "attention", "allocation-pairs")
    )
    assert len(answers) == len(data["rows"]) == len(load("allocation")) == 816
    assert len(checks) == len(data["checks"]) == len(load("attention")) == 432
    assert len(pairs) == len(load("allocation-pairs")) == 72
    assert len(data["modes"]) == 17 and len(data["codecs"]) == 9
    assert {tuple(v) for v in data["codecs"].values()} == {
        (k, v) for k in (2, 3, 4) for v in (2, 3, 4)
    }
    for r, c in zip(data["rows"], answers, strict=True):
        assert json.loads(c["answer_json"]) == r["response"]
        assert int(c["numeric_score"]) == r["numeric_score"]
        assert c["question_id"] == "ABCDEFGH"[r["asked"]]
        assert int(c["cache_bytes"]) == r["cache_bytes"]
        assert c["used_for_selection"] == str(
            r["asked"] < 4 and r["complete"] is not None
        )
        if r["complete"] is not None:
            assert 0 < float(c["shuffle_expected_heads"]) < 288
        else:
            assert not c["shuffle_expected_heads"]
    for model in ("vl4", "vl8"):
        rows = [r for r in data["rows"] if r["model"] == model]
        lookup = {(r["mode"], r["index"], r["asked"]): r for r in rows}
        assert len({r["input_sha256"] for r in rows}) == 24
        assert Counter(r["repeat_match"] for r in rows) == {True: 60, None: 348}
        assert Counter(r["session"] for r in rows) == {"budget": 312, "cross": 96}
        assert sum(r["used_for_selection"] for r in rows) == 72
        groups = {
            m: [lookup[m, i, j] for i in range(3) for j in range(8)]
            for m in data["modes"]
        }
        for mode, (k, v) in data["codecs"].items():
            assert {r["prefix_ratio"] for r in groups[mode]} == {
                (16 * (k + v) + 4) / 512
            }
            samples = [
                r for r in data["checks"] if r["model"] == model and r["mode"] == mode
            ]
            assert len(samples) == 24
            assert {r["layer"] for r in samples} == {0, 11, 23, 35}
            assert {r["asked"] for r in samples} == {0, 4}
        for p in pairs:
            if p["model"] != model:
                continue
            a, b = groups[p["baseline"]], groups[p["candidate"]]
            assert p["baseline_turns"] == p["candidate_turns"] == p["tasks"] == "24"
            assert int(p["candidate_passed"]) - int(p["baseline_passed"]) == int(
                p["gains"]
            ) - int(p["losses"])
            assert (p["equal_prefix_bytes"] == "True") == all(
                x["cache_bytes"] == y["cache_bytes"] for x, y in zip(a, b, strict=True)
            )
            assert (p["same_session"] == "True") == (a[0]["session"] == b[0]["session"])
            deltas = [int(p[f"document_{i + 1}_delta"]) for i in range(3)]
            assert deltas == [
                sum(
                    y["numeric_score"] - x["numeric_score"]
                    for x, y in zip(a, b, strict=True)
                    if x["index"] == i
                )
                for i in range(3)
            ]
            assert int(p["drop_one_min_delta"]) == sum(deltas) - max(deltas)
            assert int(p["drop_one_max_delta"]) == sum(deltas) - min(deltas)
            for label, side in (("baseline", a), ("candidate", b)):
                assert int(p[label + "_passed"]) == sum(
                    r["numeric_score"] for r in side
                )
                assert int(p[label + "_output_tokens"]) == sum(
                    len(r["tokens"]) for r in side
                )
                assert int(p[label + "_uncached_prompt_tokens"]) == sum(
                    r["question"] * (1 + r["used_for_selection"]) for r in side
                )
                cost = sum(r["wall_ms"] for r in side) + sum(
                    r["probe_ms"] + r["rank_ms"] + r["setup_ms"]
                    for r in side
                    if not r["asked"]
                )
                assert abs(float(p[label + "_seconds"]) - cost / 1000) < 0.00001
        actual = {
            m: sum(r["numeric_score"] for r in group) for m, group in groups.items()
        }
        assert sum(r["stop"] == "cap" for r in groups["tq42"]) == 8
        assert actual["tq4"] == actual["tq42"] == actual["a4"] == actual["full"] == 24
        assert actual["tq24"] == actual["tq2"] == 0
        assert (
            sum(len(r["tokens"]) for r in groups["tq42"])
            == {"vl4": 427, "vl8": 416}[model]
        )
        if model == "vl4":
            assert all(
                actual[m] == (24 if k == 4 else 0)
                for m, (k, v) in data["codecs"].items()
            )
            assert [
                actual[m]
                for m in (
                    "pool-4",
                    "reserve-4",
                    "tile-4",
                    "pool-16",
                    "reserve-16",
                    "tile-16",
                )
            ] == [7, 11, 15, 1, 7, 12]
            assert (
                sum(r["complete"] for r in groups["tile-16"] if r["asked"] < 4) == 618
            )
            assert (
                round(
                    mean(
                        r["shuffle_expected_heads"]
                        for r in groups["tile-16"]
                        if r["asked"] >= 4
                    ),
                    2,
                )
                == 8.82
            )
        else:
            assert actual["tq3"] == 18
            assert sum(r["score"] for r in groups["tq42"]) == 22
            assert [
                actual[m]
                for m in (
                    "pool-4",
                    "reserve-4",
                    "tile-4",
                    "pool-16",
                    "reserve-16",
                    "tile-16",
                )
            ] == [8, 10, 13, 4, 7, 10]
            for m, heads, number in (
                ("pool-16", 2, "6272748"),
                ("tile-16", 43, "6725374"),
            ):
                example = lookup[m, 2, 1]
                assert example["target"] == "6272748" and example["complete"] == heads
                assert example["numeric_answer"] == number
            assert (
                lookup["a4", 2, 2]["score"] == 0
                and lookup["a4", 2, 2]["numeric_score"] == 1
            )
    print(
        "Verified 816 matched answers, 432 attention checks, 120 repeats and 72 cost comparisons."
    )


def check_reuse(data):
    from paired import pair
    from panels import first_number, numeric_answer

    assert first_number("9,646,460") == "9"
    assert numeric_answer("9,646,460") == "9646460"
    assert numeric_answer("9,64,6460 can also be 9646460") == ""
    assert numeric_answer("3199059, correction 3190059") == "3199059"
    assert numeric_answer("missing") == ""
    rows = data["rows"]
    assert len(rows) == len(load("reuse")) == 360
    assert len({r["prefix_sha256"] for r in rows}) == 3
    assert len({r["input_sha256"] for r in rows}) == 12
    assert data["heads"] == 288
    for model in ("vl4", "vl8"):
        batch = [r for r in rows if r["model"] == model]
        assert (
            len(batch) == 180
            and len({r["selection_sha256"] for r in batch if r["selection_sha256"]})
            == 36
        )
        for d in (4, 16):
            single = [
                r
                for r in batch
                if r["mode"].startswith("q") and r["mode"].endswith(f"-{d}")
            ]
            same = [r for r in single if int(r["mode"][1]) == r["asked"]]
            assert len(single) == 48 and len(same) == 12
            assert sum(r["score"] for r in same) == (
                11 if d == 4 else {"vl4": 10, "vl8": 9}[model]
            )
            assert sum(r["score"] for r in single if r not in same) == 0
            assert (
                sum(r["score"] for r in batch if r["mode"] == f"pool-{d}")
                == {"vl4": {4: 7, 16: 1}, "vl8": {4: 8, 16: 4}}[model][d]
            )
            for label in ("different", "same", "pool", "a4", "tq4", "tail"):
                comparison = pair(batch, label, d, numeric=True)
                a, b = comparison["baseline"], comparison["candidate"]
                assert len(b) == (36 if label == "different" else 12)
                assert all(
                    u["task_id"] == v["task_id"]
                    and u["turns"] == v["turns"] == 1
                    and u["passed"]
                    for u, v in zip(a, b, strict=True)
                )
                extra = sum(
                    v["prompt_tokens"] - u["prompt_tokens"]
                    for u, v in zip(a, b, strict=True)
                )
                assert extra == (452 if label in ("same", "pool", "different") else 0)
        assert all(
            r["numeric_score"] for r in batch if r["mode"] in ("full", "a4", "tq4")
        )
        changed = [
            (r["mode"], r["asked"]) for r in batch if r["score"] != r["numeric_score"]
        ]
        assert sorted(changed) == ([("a4", 2), ("a4", 3)] if model == "vl8" else [])


def check_guides(data):
    from guide_data import by_count, changes, routes
    from paired import pair
    from panels import SUBSETS

    assert len(data["subsets"]) == 480
    csv_rows = load("guides")
    assert len(csv_rows) == 840
    assert Counter(r[-1] for r in csv_rows) == {
        "known": 384,
        "held out": 384,
        "control": 72,
    }
    assert len({r["input_sha256"] for r in data["subsets"]}) == 12
    for model in ("vl4", "vl8"):
        rows, extra = (
            [r for r in data[f] if r["model"] == model] for f in ("rows", "subsets")
        )
        t = {(r["index"], r["mode"], r["asked"]): r for r in rows + extra}
        assert len(t) == 420
        assert len({r["selection_sha256"] for r in extra}) == 60
        for d in (4, 16):
            for n, expected in enumerate(
                [(0, 12), (12, 36), (36, 36), (36, 12), (12, 0)]
            ):
                a, b = by_count(t, d, n)
                assert (len(a), len(b)) == expected
                if 0 < n < 4:
                    assert not any(r["numeric_score"] for r in b)
                if n in (2, 3):
                    counts = {
                        ("vl4", 4): (33, 27),
                        ("vl4", 16): (12, 4),
                        ("vl8", 4): (30, 27),
                        ("vl8", 16): (15, 14),
                    }
                    assert sum(r["numeric_score"] for r in a) == counts[model, d][n - 2]
            for n, totals in enumerate([(36, 36), (36, 72), (12, 36)], 1):
                assert tuple(sum(c.values()) for c in changes(t, d, n)) == totals
            for group in SUBSETS:
                runs = pair(rows, group, d, True, extra)
                for a, b in zip(runs["baseline"], runs["candidate"], strict=True):
                    i, j, _ = map(int, a["task_id"].split("-"))
                    r = t[i, group + "-" + str(d), j]
                    assert (
                        a["task_id"] == b["task_id"] and a["turns"] == b["turns"] == 1
                    )
                    assert a["passed"] and b["passed"] == bool(r["numeric_score"])
                    assert b["prompt_tokens"] - a["prompt_tokens"] == (
                        r["question"] if "abcd"[j] in group else 0
                    )
        shared, private, tq, affine, full = list(routes(t))
        assert (shared[1], private[1]) == (1, 4)
        assert (private[-1][1], private[-1][-1]) == {"vl4": (3, 0), "vl8": (2, 1)}[
            model
        ]
        assert (
            sum(r["stop"] == "cap" for r in private[3]) == {"vl4": 2, "vl8": 12}[model]
        )
        assert 0.249 < private[2] <= shared[2] <= 0.25
        assert tq[2] == 132 / 512 and affine[2] == 144 / 512 and full[2] == 1
        match = pair(rows, "routed", 4, True)
        for layout, key in [(shared, "baseline"), (private, "candidate")]:
            for r, a in zip(layout[3], match[key], strict=True):
                assert r["numeric_score"] == a["passed"] and a["turns"] == 1
                assert a["completion_tokens"] == len(r["tokens"])
    print("Verified all subsets, 840 grades, matched routing and storage accounting.")


def check_visibility(data):
    rows = data["rows"]
    assert len(rows) == len(load("visibility")) == 210
    assert sum(r["mode"] == "full" for r in rows) == 30
    assert all(r["replayed"] for r in rows if r["mode"] == "full")
    eight = [r for r in rows if r["model"] == "vl8"]
    assert Counter(r["mode"] for r in eight if r["score"] == 1) == {
        "full": 15,
        "tail4": 5,
        "other4": 10,
        "asked4": 13,
        "tail16": 1,
        "other16": 10,
        "asked16": 10,
    }
    assert len({r["input_sha256"] for r in rows}) == 15
    assert len({r["selection_sha256"] for r in rows if r["mode"] != "full"}) == 180
    assert len({r["task"] for r in rows}) == 5
    four = [r for r in rows if r["model"] == "vl4"]
    assert Counter(r["mode"] for r in four if r["score"] == 1) == {
        "full": 13,
        "tail4": 5,
        "other4": 11,
        "asked4": 14,
        "tail16": 1,
        "other16": 9,
        "asked16": 13,
    }
    assert (
        sum(sum(c) > 0 for r in four if r["mode"] == "tail4" for c in r["complete"])
        == 18
    )
    assert (
        sum(
            t in r["response"]
            for r in four
            if r["mode"] == "tail4" and r["spans"]
            for t in r["targets"]
        )
        == 2
    )


def check_samples(transfer):
    from transfer_data import score

    rows = transfer["rows"]
    assert len(rows) == 216
    assert len(transfer["retest"]) == 36
    assert len(load("task-runs")) == 252
    assert all(r["task"] == "niah_multivalue" for r in transfer["retest"])
    assert all(r["score"] == 0 for r in rows if r["task"] == "passage_count")
    for model in transfer["models"]:
        assert Counter(
            r["mode"] for r in rows if r["model"] == model and r["score"] == 1
        ) == {"full": 12, "a4": 12, "tq4": 12, "recent": 1, "sink": 1}
    assert len({r["digest"] for r in rows}) == 18
    assert (min(r["prefix"] for r in rows), max(r["prefix"] for r in rows)) == (
        7503,
        16289,
    )
    assert sum(len(r["trace_ms"]) for r in rows) == 216
    assert score("vt", ["ABC", "DEF"], "ABC, abc") == 0.5
    assert score("passage_retrieval_en", ["Paragraph 15"], "15 or 151") == 0.5
    assert score("passage_count", ["3"], "none") == 0
    assert all(
        r["stop"] == "cap"
        for r in rows
        if r["task"] == "niah_multivalue" and r["mode"] in ("a4", "full", "tq4")
    )
    for key in transfer["models"]:
        own = [r for r in rows if r["model"] == key]
        assert sum(r["mode"] == "full" for r in own) == 18
        assert all(
            r["score"] == 1
            for r in own
            if r["task"] in ("niah_single_1", "niah_multikey_2", "passage_retrieval_en")
            and r["mode"] in ("full", "a4", "tq4")
        )


def check_long(data):
    pairs = data["pairs"]
    assert len(pairs) == len(load("long-summary")) == 28
    assert len(load("long-cases")) == 252
    assert len(data["profiles"]) == 7 and len(data["tasks"]) == 4
    assert (
        sum(
            len(c["turns"])
            for pair in pairs
            for which in ("short", "long")
            for c in pair[which]["cases"]
        )
        == 616
    )
    assert Counter(row[-1] for pair in pairs for row in outcomes(pair)) == {
        "kept": 127,
        "lost": 12,
        "gained": 1,
        "missed": 112,
    }
    for pair in pairs:
        changes = Counter(row[-1] for row in outcomes(pair))
        assert changes["kept"] + changes["gained"] == pair["long"]["score"]
        assert changes["kept"] + changes["lost"] == pair["short"]["score"]
        assert pair["short"]["prefix"] == 1024
    held = {p["mode"]: p["long"] for p in pairs if p["size"] == 65536}
    assert [held[m]["score"] for m in data["profiles"]] == [5, 4, 4, 5, 5, 4, 3]
    assert held["tq4"]["cache_bytes"] == 544 * 2**20
    assert held["cpp4"]["cases"][2]["turns"][0]["response"] == "370"
    assert held["cpp8"]["cases"][1]["turns"][0]["response"] == "370"
    assert held["cpp16"]["cases"][5]["turns"][0]["note"]
    # The expression checker must reject syntax outside the small arithmetic grammar.
    assert tasks.grade("x*x - 4*x + 4", "(x-2)**2", "Python")
    assert tasks.grade("15.", "15", "Reasoning")
    assert not tasks.grade("6*4 - 9 = 15", "15", "Reasoning")
    for text in ("x=2*x+3", "abs(x)*2+3", "2*x-3", "x**999", "(2*x+3)//1"):
        assert not tasks.grade(text, "2*x+3", "Python")
    print("Matched long-context inputs, strict scores, memory and 616 turns passed.")


def check_files():
    files = [
        p
        for d in ["docs", "research", "checks"]
        for p in (ROOT / d).rglob("*")
        if p.is_file()
    ]
    for p in files:
        if p.suffix == ".svg":
            ElementTree.parse(p)
        if p.suffix not in (
            ".csv",
            ".json",
            ".jsonl",
            ".html",
            ".md",
            ".js",
            ".py",
            ".sh",
            ".css",
        ):
            continue
        s = p.read_text(encoding="utf-8")
        assert not re.search(
            r"/Users/|/Volumes/|/private/tmp|file://|/home/[^ ]+/|On-disk control|Disk comparison|Local selected bytes|Path under Research|^.*\bgh[pousr]_[A-Za-z0-9]{20}",
            s,
            flags=re.MULTILINE,
        ), p
    for file in [
        "README.md",
        "NOTICES.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "checks/README.md",
        "checks/RESULTS.md",
        "checks/long/README.md",
        "checks/long/RESULTS.md",
        "checks/transfer/README.md",
        "checks/transfer/RESULTS.md",
        "checks/transfer/SEEDS.md",
        "checks/transfer/SEEDS-RESULTS.md",
        "checks/reuse/README.md",
        "checks/reuse/RESULTS.md",
        "checks/reuse/GUIDES.md",
        "checks/reuse/DEPTH.md",
        "checks/reuse/MOVE.md",
        "checks/reuse/LIVE.md",
        "checks/reuse/DEPTH-RESULTS.md",
        "checks/reuse/BUDGET.md",
        "checks/reuse/ALLOCATION.md",
        "checks/visibility/README.md",
        "checks/visibility/RESULTS.md",
        "research/README.md",
    ]:
        p = ROOT / file
        source = p.read_text(encoding="utf-8")
        refs = re.findall(r'(?:\]\(|(?:src|href)=")([^)"\n]+)', source)
        for ref in refs:
            if ref.startswith(("http:", "https:", "#")):
                continue
            assert (p.parent / ref.split("#")[0]).exists(), (p, ref)
    for rel in re.findall(
        r'(?:src|href)="([^"]+)"', (ROOT / "docs/index.html").read_text()
    ):
        if not rel.startswith(("https:", "#")):
            assert (ROOT / "docs" / rel).exists(), rel
    print("Public file and local-link checks passed.")


if __name__ == "__main__":
    check_data()
    check_files()
