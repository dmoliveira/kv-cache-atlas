"""Validate all CSV joins, rendered files, internal links and public-only boundaries."""

import csv
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import build, load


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
    assert sum(bool(e["alt"]) for e in techniques) == 176
    assert sum(e["essential"] for e in entries) == 24
    assert sum(bool(p[6]) for p in data["papers"]) == 221
    assert len(data["papers"]) == 1184 and len(data["models"]) == 85
    assert len(set(r[2] for r in load("github"))) == 314
    assert len(load("engines")) == 210
    assert len({e[0] for item in entries for e in item["engines"]}) == 44
    assert len(load("source-models")) == 564
    assert len(set(k for g in data["groups"].values() for k in g)) == 241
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
    assert len(data["cache"]) == 15 and len(data["layers"]) == 5
    assert all(row[7] == "True" for row in data["cache"]) and all(
        row[8] == "True" for row in data["layers"]
    )
    assert Counter(entry["route"] for entry in techniques)["MLX adaptation"] == 31
    print("Research counts, configuration limits and synthetic results passed.")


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
        if p.suffix not in (".csv", ".html", ".md", ".js", ".py", ".sh", ".css"):
            continue
        s = p.read_text(encoding="utf-8")
        assert not re.search(
            r"/Users/|/Volumes/|/private/tmp|file://|/home/[^ ]+/|On-disk control|Disk comparison|Local selected bytes|Path under Research|^.*\bgh[pousr]_[A-Za-z0-9]{20}",
            s,
            flags=re.M,
        ), p
    for file in [
        "README.md",
        "NOTICES.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "checks/README.md",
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
