"""Build a deterministic offline data bundle from the public, reviewable CSVs."""

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
TARGET = ROOT / "docs" / "catalog.js"


def load(name, expected=None):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        head = next(reader)
        if expected:
            assert head == expected, (name, head)
        records = list(reader)
        for n, fields in enumerate(records, 2):
            assert len(fields) == len(head), (name, n)
            assert not any(re.match(r"^\s*[=+@]", s) for s in fields), (name, n)
    return records


def safe_url(url):
    if url:
        parsed = urlsplit(url)
        assert parsed.scheme == "https" and parsed.netloc and not parsed.username, url
    return url


def parse_pairs(field):
    return [value.rsplit(" — ", 1) for value in field.split(" | ") if value]


def number(v):
    return float(v) if v else None


def comparisons(entries):
    """Group paired observations without rounding source values or mixing settings."""
    columns = [
        "Study ID",
        "Timeline ID",
        "Study",
        "Focus",
        "Setting",
        "Model",
        "Variant",
        "Reference",
        "Left metric",
        "Left unit",
        "Left preferred",
        "Left value",
        "Right metric",
        "Right unit",
        "Right preferred",
        "Right value",
        "Conditions",
        "Interpretation",
        "Source label",
        "Source URL",
    ]
    studies, settings = {}, {}
    for r in load("benchmarks", columns):
        key, entry, name, focus, setting, model, variant, reference = r[:8]
        assert all(v.strip() for v in r) and re.fullmatch(r"[a-z0-9-]+", key)
        assert entry in entries and reference in ("yes", "no"), key
        for label, unit, direction, raw in (r[8:12], r[12:16]):
            assert direction in ("lower", "higher")
            assert re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", raw) and 0 <= float(
                raw
            ) < float("inf")
            assert unit != "%" or float(raw) <= 100
            assert reference != "yes" or float(raw) > 0
        study = {
            "id": key,
            "entry": entry,
            "name": name,
            "focus": focus,
            "left": r[8:11],
            "right": r[12:15],
            "source": [r[18], safe_url(r[19])],
        }
        existing = studies.setdefault(key, study)
        assert existing == study, key
        info = {"name": setting, "model": model, "conditions": r[16], "note": r[17]}
        meta, rows = settings.setdefault((key, setting), (info, []))
        assert meta == info and (reference == "yes") == (not rows), (
            key,
            setting,
            variant,
        )
        assert all(row[0] != variant for row in rows), (key, setting, variant)
        rows.append([variant, r[11], r[15]])
    for (key, setting), (info, rows) in settings.items():
        assert len(rows) >= 2, (key, setting)
        studies[key].setdefault("sets", []).append(dict(**info, rows=rows))
    return list(studies.values())


def build():
    models = {}
    for m in load("models"):
        assert m[0] not in models
        if m[2]:
            assert re.fullmatch(r"[0-9a-f]{40}", m[6]) and m[6] in m[8]
        models[m[0]] = {
            "name": m[1],
            "repo": m[2],
            "file": m[3],
            "updated": m[5],
            "rev": m[6],
            "hub": safe_url(m[7]),
            "files": safe_url(m[8]),
            "config": safe_url(m[9]),
            "bytes": int(m[13] or 0),
            "weight": number(m[14]),
            "layout": m[15],
            "cap": int(m[16] or 0),
            "flag": m[17],
            "note": m[20],
            "kv": [number(v) for v in m[21::2]],
        }
    experiments = {r[0]: r for r in load("experiments")}
    timeline = load("timeline")
    ids = {int(e[0]): e[24] for e in timeline}
    assert len(ids) == len(set(ids.values())) == len(timeline)
    assert set(ids.values()) == set(experiments)
    routes = defaultdict(list)
    for row in load("engines"):
        routes[ids[int(row[6])]].append([row[0], row[2]])
    entries = []
    for t in timeline:
        key = t[24]
        x = experiments[key]
        assert t[1] == x[1] and x[2] == t[6] and x[3] == t[22], key
        assert re.fullmatch(r"[a-z0-9-]+", key), key
        assert x[8] in models or (x[8] == "none" and x[3] != "Technique"), key
        assert x[11] in models or not x[11]
        if x[8] in models:
            assert x[21] == models[x[8]]["files"]
        links = [[label, safe_url(url)] for label, url in parse_pairs(t[18])]
        assert links
        entries.append(
            {
                "id": key,
                "n": int(t[0]),
                "date": date.fromisoformat(t[1]).isoformat(),
                "event": t[5],
                "name": t[6],
                "family": t[7],
                "who": t[8],
                "how": t[9],
                "claim": t[10],
                "impact": t[11],
                "follow": t[12],
                "status": t[13],
                "engine": t[15],
                "engines": routes[key],
                "links": links,
                "essential": t[20] == "Yes",
                "related": [
                    ids[int(p.split(" ", 1)[0])] for p in t[19].split(" | ") if p
                ],
                "kind": t[22],
                "arxiv": t[25],
                "seen": x[5],
                "route": x[6],
                "tool": x[7],
                "pick": x[8],
                "role": x[10],
                "alt": x[11],
                "test": x[16],
                "requirement": safe_url(x[20]),
            }
        )
    assert [e["date"] for e in entries] == sorted(e["date"] for e in entries)
    source_models = defaultdict(list)
    for row in load("source-models"):
        assert row[1] in experiments
        source_models[row[0]].append(row[1])
    by_title = {e["name"]: e["id"] for e in entries}
    papers = []
    for p in load("papers"):
        papers.append(
            [
                p[0],
                p[4],
                p[5],
                p[6],
                safe_url(p[7]),
                p[14],
                by_title.get(p[11], ""),
                p[18],
                p[19],
            ]
        )
    assert len({p[1] for p in papers}) == len(papers)
    return {
        "updated": max(t[21] for t in timeline),
        "entries": entries,
        "models": models,
        "papers": papers,
        "groups": source_models,
        "benchmarks": comparisons(experiments),
        "cache": load("cache-checks"),
        "layers": load("layer-checks"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify that the bundle matches the CSVs"
    )
    args = parser.parse_args()
    data = build()
    content = (
        "// Generated from data/*.csv by scripts/build.py\nwindow.ATLAS = "
        + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        )
        + ";\n"
    )
    if args.check:
        if TARGET.read_text(encoding="utf-8") != content:
            raise SystemExit("Stale catalog. Run python3 scripts/build.py")
    else:
        TARGET.write_text(content, encoding="utf-8")
    print(
        {
            key: len(value)
            for key, value in data.items()
            if isinstance(value, (list, dict))
        }
    )
