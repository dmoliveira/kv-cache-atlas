"""Build a deterministic offline data bundle from the public, reviewable CSVs."""

import argparse
import csv
import io
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from allocation_data import (
    allocation_csv,
    allocation_data,
    allocation_report,
    attention_csv,
    paired_csv,
)
from bench_data import measurements, replay_csv, summary
from depth_data import depth_csv, depth_data, depth_report, web_data
from extended_data import extended_data
from guide_data import guide_csv, guide_report
from live_data import live_csv, live_data
from long_data import markdown, sweep_data, tables
from move_data import move_csv, move_data
from qa_data import qa_data
from reuse_data import reuse_csv, reuse_data, reuse_report
from seed_data import seed_csv, seed_data, seed_pairs_csv, seed_report
from transfer_data import observations, task_data, task_report
from visibility_data import visibility_csv, visibility_data, visibility_report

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
    paths = defaultdict(dict)
    for row in load("engines"):
        key = ids[int(row[6])]
        assert row[15] == key
        assert row[1] == experiments[key][2] and row[8] == experiments[key][3]
        assert row[0] not in [r[0] for r in routes[key]]
        routes[key].append([row[0], row[2]])
        if row[8] == "Technique":
            assert row[2] in {
                "Upstream",
                "Model support",
                "External integration",
                "Library",
                "Adaptation",
                "Research code",
                "Related feature",
                "Reported experiment",
                "Unmerged proposal",
                "Port candidate",
            }, (key, row[0], row[2])
            assert row[12] and row[13]
            paths[key][row[0]] = {
                "status": row[2],
                "source": safe_url(row[12]),
                "note": row[13],
                "extra": safe_url(row[14]),
                "reviewed": date.fromisoformat(row[11]).isoformat(),
            }
    targets = defaultdict(list)
    for row in load("targets"):
        key, role, repo, revision, files, access, note, evidence, reviewed = row
        assert experiments[key][3] == "Technique"
        assert re.fullmatch(r"[0-9a-f]{40}", revision)
        assert files == f"https://huggingface.co/{repo}/tree/{revision}"
        assert access in ("Gated", "Public") and role and note and evidence
        assert all(t["repo"] != repo for t in targets[key])
        targets[key].append(
            {
                "role": role,
                "repo": repo,
                "files": safe_url(files),
                "access": access,
                "note": note,
                "source": safe_url(evidence),
                "reviewed": date.fromisoformat(reviewed).isoformat(),
            }
        )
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
        if t[22] == "Technique":
            assert x[21] and (not x[11] or x[22] == models[x[11]]["files"]), key
            assert not routes[key] or sorted(parse_pairs(t[23])) == sorted(
                routes[key]
            ), key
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
                "altNote": x[25],
                "test": x[16],
                "requirement": safe_url(x[20]),
                "primary": safe_url(t[16]),
                "github": [safe_url(url) for url in t[17].split(" | ") if url],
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
                [safe_url(url) for url in p[20].split(" | ") if url],
            ]
        )
    assert len({p[1] for p in papers}) == len(papers)
    transfer = task_data(models)
    probes = visibility_data(transfer)
    reuse = reuse_data(probes, transfer)
    allocation = allocation_data(reuse)
    seeds = seed_data(transfer, allocation)
    depth = depth_data(allocation, seeds)
    move = move_data(depth)
    qa = qa_data(depth)
    return {
        "updated": max(t[21] for t in timeline),
        "entries": entries,
        "paths": paths,
        "targets": targets,
        "githubCount": len(load("github")),
        "models": models,
        "papers": papers,
        "groups": source_models,
        "benchmarks": comparisons(experiments),
        "mac": measurements(ROOT, models),
        "long": sweep_data(),
        "transfer": transfer,
        "visibility": probes,
        "reuse": reuse,
        "allocation": allocation,
        "seeds": seeds,
        "depth": depth,
        "move": move,
        "qa": qa,
        "extended": extended_data(qa),
        "live": live_data(move),
        "cache": load("cache-checks"),
        "layers": load("layer-checks"),
    }


def matrix(data):
    """One exportable row per technique, preserving unknowns and provenance."""
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    projects = sorted(
        {name for paths in data["paths"].values() for name in paths}, key=str.casefold
    )
    writer.writerow(
        [
            "Timeline ID",
            "Technique",
            "Family",
            "Mac route",
            "First checkpoint role",
            "First model",
            "First model files",
            "Second model",
            "Second model files",
            "Plan and sources",
            *projects,
            "Representative study models",
            "Additional models and codecs",
            "Additional pinned files",
            "Primary source",
            "GitHub citations",
            "Test or blocker",
            "Second checkpoint role and limits",
        ]
    )
    for e in data["entries"]:
        if e["kind"] != "Technique":
            continue
        key = e["id"]
        first = data["models"][e["pick"]]
        other = data["models"].get(e["alt"], {})
        sources = data["targets"].get(key, [])
        paths = data["paths"].get(key, {})
        writer.writerow(
            [
                key,
                e["name"],
                e["family"],
                e["route"],
                e["role"],
                first["name"],
                first["files"],
                other.get("name", ""),
                other.get("files", ""),
                "https://dmoliveira.github.io/kv-cache-atlas/#test/" + key,
                *(paths[p]["status"] if p in paths else "Unknown" for p in projects),
                e["seen"],
                " | ".join(t["repo"] for t in sources),
                " | ".join(t["files"] for t in sources),
                e["primary"],
                " | ".join(e["github"]),
                e["test"],
                e["altNote"],
            ]
        )
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify that the bundle matches the CSVs"
    )
    args = parser.parse_args()
    data = build()
    long_table, long_answers = tables(data["long"])
    content = (
        "// Generated from data/*.csv and checks/**/runs/*.jsonl by scripts/build.py\nwindow.ATLAS = "
        + json.dumps(
            {**data, "depth": web_data(data["depth"])},
            ensure_ascii=False,
            separators=(",", ":"),
        ).replace("<", r"\u003c")
        + ";\n"
    )
    for path, text in [
        (TARGET, content),
        (DATA / "matrix.csv", matrix(data)),
        (DATA / "mac.csv", replay_csv(data)),
        (ROOT / "checks/RESULTS.md", summary(data)),
        (DATA / "allocation.csv", allocation_csv(data["allocation"])),
        (DATA / "attention.csv", attention_csv(data["allocation"])),
        (DATA / "allocation-pairs.csv", paired_csv(data["allocation"])),
        (ROOT / "checks/reuse/ALLOCATION.md", allocation_report(data["allocation"])),
        (DATA / "guides.csv", guide_csv(data["reuse"])),
        (ROOT / "checks/reuse/GUIDES.md", guide_report(data["reuse"])),
        (DATA / "reuse.csv", reuse_csv(data["reuse"])),
        (ROOT / "checks/reuse/RESULTS.md", reuse_report(data["reuse"])),
        (DATA / "visibility.csv", visibility_csv(data["visibility"])),
        (
            ROOT / "checks/visibility/RESULTS.md",
            visibility_report(data["visibility"], data["transfer"]),
        ),
        (DATA / "extended.csv", move_csv(data["extended"])),
        (DATA / "qa.csv", move_csv(data["qa"])),
        (DATA / "live.csv", live_csv(data["live"])),
        (DATA / "move.csv", move_csv(data["move"])),
        (DATA / "depth.csv", depth_csv(data["depth"])),
        (DATA / "depth-pairs.csv", depth_csv(data["depth"], pairs=True)),
        (ROOT / "checks/reuse/DEPTH-RESULTS.md", depth_report(data["depth"])),
        (DATA / "seeds.csv", seed_csv(data["seeds"], "rows")),
        (DATA / "seed-lookups.csv", seed_csv(data["seeds"], "lookups")),
        (DATA / "seed-pairs.csv", seed_pairs_csv(data["seeds"])),
        (ROOT / "checks/transfer/SEEDS-RESULTS.md", seed_report(data["seeds"])),
        (DATA / "task-runs.csv", observations(data["transfer"])),
        (ROOT / "checks/transfer/RESULTS.md", task_report(data["transfer"])),
        (DATA / "long-summary.csv", long_table),
        (DATA / "long-cases.csv", long_answers),
        (ROOT / "checks/long/RESULTS.md", markdown(data["long"])),
    ]:
        if args.check:
            if path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"Stale {path.name}. Run python3 scripts/build.py")
        else:
            path.write_text(text, encoding="utf-8")
    print(
        {
            key: len(value["pairs"])
            if key == "long"
            else len(value["rows"]) + len(value["retest"])
            if key == "transfer"
            else len(value["rows"])
            + sum(r["origin"] == "lookup" for r in value["lookups"])
            if key == "seeds"
            else len(value["rows"]) + len(value.get("subsets", []))
            if key in ("visibility", "reuse", "allocation", "depth")
            else len(value)
            for key, value in data.items()
            if isinstance(value, (list, dict))
        }
    )
