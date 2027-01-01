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
    assert len(techniques) == 188 and len(entries) == 256
    assert sum(bool(e["alt"]) for e in techniques) == 188
    assert sum(e["essential"] for e in entries) == 24
    assert sum(bool(p[6]) for p in data["papers"]) == 221
    assert len(data["papers"]) == 1184 and len(data["models"]) == 85
    assert len({r[2] for r in load("github")}) == 569
    assert len(load("engines")) == 416
    assert len({e[0] for item in entries for e in item["engines"]}) == 57
    assert len(load("source-models")) == 564
    assert len({k for g in data["groups"].values() for k in g}) == 241
    assert all(e["primary"] and data["models"][e["pick"]]["files"] for e in techniques)
    assert sum(e["status"] == "Paper only" for e in techniques) == 24
    assert sum(not e["github"] for e in techniques) == 20
    assert len(data["paths"]) == 179
    matrix = load("matrix")
    assert len(matrix) == 188
    assert sum(cell != "Unknown" for r in matrix for cell in r[10:58]) == 356
    assert sum(bool(r[8]) for r in matrix) == 188
    assert all(
        r[6].startswith("https://huggingface.co/") and "/tree/" in r[6] for r in matrix
    )
    assert (
        sum(
            r[6].endswith(data["models"][e["pick"]]["rev"])
            for r, e in zip(matrix, techniques, strict=True)
        )
        == 188
    )
    mapped = [
        (name, r) for paths in data["paths"].values() for name, r in paths.items()
    ]
    assert len(mapped) == 356 and len({p for p, r in mapped}) == 48
    assert (
        len(data["targets"]) == 187 and sum(map(len, data["targets"].values())) == 300
    )
    assert (
        len({t["files"] for ts in data["targets"].values() for t in ts})
        == len({t["repo"] for ts in data["targets"].values() for t in ts})
        == 84
    )
    assert {e["id"] for e in techniques if e["id"] not in data["targets"]} == {
        "depthweave"
    }
    assert (
        sum(
            all(r["role"] == "Study family" for r in refs)
            for refs in data["targets"].values()
        )
        == 140
    )
    assert sum(r["status"] == "Reported experiment" for _, r in mapped) == 11
    assert data["paths"]["cardea"]["vLLM"]["status"] == "Reported experiment"
    assert data["paths"]["mla4"]["TensorRT-LLM"]["status"] == "Upstream"
    assert sum(bool(e["altNote"]) for e in techniques) == 12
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
        == 163
    )
    github_links = {r[2] for r in load("github")}
    for _, r in mapped:
        for link in (r["source"], r["extra"]):
            if link.startswith("https://github.com/"):
                assert link in github_links, link
    studies = {study["id"]: study for study in data["benchmarks"]}
    settings = [setting for study in studies.values() for setting in study["sets"]]
    assert len(studies) == 12 and len(settings) == 31
    assert sum(len(s["rows"]) for s in settings) == len(load("benchmarks")) == 109
    assert studies["nvfp4mla"]["sets"][1]["rows"][-1] == ["NVFP4 MLA", "9072", "80.28"]
    assert studies["turboquant"]["sets"][0]["rows"][-1] == ["3-bit NC", "104", "72"]
    assert studies["lastkv"]["sets"][0]["rows"][-1] == ["LastKV", "2", "62.0"]
    assert studies["kvbits"]["sets"][2]["rows"][-1] == ["KVBits", "2.05", "49.62"]
    assert studies["peak"]["sets"][0]["rows"][0] == ["Eviction alone", "34.1", "804"]
    assert studies["peak"]["sets"][0]["rows"][-1] == ["Eviction + 3-bit", "18.2", "851"]
    assert studies["speed"]["sets"][1]["rows"][1] == ["K8 V4", "7113", "15.0"]
    assert studies["kvquant"]["right"][2] == "lower"
    assert studies["kivi"]["source"][1].endswith("#page=9")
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
    check_long(data["long"])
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
    assert Counter(entry["route"] for entry in techniques)["MLX adaptation"] == 30
    assert next(e["route"] for e in techniques if e["id"] == "commvq") == "Port needed"
    print(
        "Research counts, paired benchmarks, configuration limits and synthetic results passed."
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
