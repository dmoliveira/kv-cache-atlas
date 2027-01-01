"""Publish repository-native pages from the same data as the interactive site."""

import argparse
import re
from collections import defaultdict

from build import ROOT, build

SITE = "https://dmoliveira.github.io/kv-cache-atlas/"
DEST = ROOT / "research"


def escape(text):
    return text.replace("|", r"\|").replace("<", "&lt;").replace(">", "&gt;")


def pages():
    data = build()
    entries = data["entries"]
    years = defaultdict(list)
    for entry in entries:
        years[entry["date"][:4]].append(entry)
    index = [
        "# 📚 Research archive",
        f"Browse {len(entries)} entries in chronological order. The dates refer to the named event. Results can come from a later revision. Follow a source to check the experiment, hardware and baseline.",
        f"[Interactive timeline]({SITE}#timeline) · [Inference matrix]({SITE}#engines) · [Compare]({SITE}#compare) · [Study models]({SITE}#sources) · [Reference files]({SITE}#checkpoints) · [Seed sensitivity]({SITE}#seeds) · [KV allocation]({SITE}#allocation) · [Question sets]({SITE}#guides) · [Cache reuse]({SITE}#reuse) · [Query visibility]({SITE}#visibility) · [M5 Pro tasks]({SITE}#tasks) · [Download the data](../docs/data/)",
        "| Year | Entries | Techniques | Other milestones |",
        "| --- | ---: | ---: | ---: |",
    ]
    for year, records in years.items():
        n = len(records)
        techniques = sum(e["kind"] == "Technique" for e in records)
        index.append(f"| [{year}]({year}.md) | {n} | {techniques} | {n - techniques} |")
        page = [
            f"# {year} · KV cache research",
            f"[All years](README.md) · [View on the site]({SITE}#timeline?year={year})",
            "## In this chapter",
        ]
        for e in records:
            page.append(f"- {e['date']} · [{escape(e['name'])}](#entry-{e['id']})")
        for e in records:
            page.extend(
                [
                    f'<a id="entry-{e["id"]}"></a>',
                    f"## {e['n']:03} · {escape(e['name'])}",
                    f"**{e['date']}** · {e['event']} · {e['family']} · {e['kind']}",
                    f"_{escape(e['who'])}_",
                    escape(e["how"]),
                ]
            )
            for field, title in [
                ("claim", "Reported result"),
                ("impact", "Impact and limits"),
                ("follow", "Follow-up"),
                ("engine", "Implementation"),
                ("seen", "Models in the sources"),
            ]:
                page.extend([f"**{title}**", escape(e[field])])
            for study in data["benchmarks"]:
                if study["entry"] == e["id"]:
                    page.append(
                        f"[Compare published results]({SITE}#results?study={study['id']}) · [{study['source'][0]}]({study['source'][1]})"
                    )
            if e["id"] in {
                "tq",
                "asymbits",
                "kvmix",
                "ratequant",
                "multialloc",
                "kvtuner",
            }:
                page.append(
                    f"[M5 Pro experiment · fixed layer placement]({SITE}#depth)"
                )
            if e["id"] in {"tq", "ruler", "longbench", "stream", "knorm"}:
                choice = {
                    "tq": "mode=tq4",
                    "stream": "mode=sink",
                    "knorm": "mode=norm",
                    "longbench": "task=passage_retrieval_en",
                    "ruler": "task=niah_single_1",
                }[e["id"]]
                page.append(
                    f"[Related M5 Pro task samples]({SITE}#tasks?{choice}) · [Protocol](../checks/transfer/README.md)"
                )
            if e["kind"] == "Technique":
                page.append(
                    f"[Test plan and models]({SITE}#test/{e['id']}) · [Compare techniques]({SITE}#compare?a={e['id']})"
                )
                if e["id"] == "tq":
                    page.append(
                        f"[Three quantizer seeds]({SITE}#seeds) · [Nine bit splits]({SITE}#allocation) · [Short lookups]({SITE}#mac) · [Reproduction guide](../checks/README.md)"
                    )
                for t in data["targets"].get(e["id"], []):
                    page.append(
                        f"- {t['role']} · [{escape(t['repo'])}]({t['files']}) · {t['access']} · {escape(t['note'])} [Source]({t['source']})"
                    )
            if e["engines"]:

                def project(name, status, entry_id=e["id"]):
                    citation = data["paths"].get(entry_id, {}).get(name)
                    ref = f"[{name}]({citation['source']})" if citation else name
                    return f"{ref} ({status})"

                page.append(" · ".join(project(a, b) for a, b in e["engines"]))
            if e["pick"] in data["models"]:
                m = data["models"][e["pick"]]
                page.extend(
                    [
                        f"**Mac experiment · {e['route']}**",
                        f"[{m['name']}]({m['files']}) · {e['role']} · {e['tool']}",
                        escape(e["test"]),
                    ]
                )
                if e["kind"] == "Technique" and e["alt"]:
                    other = data["models"][e["alt"]]
                    page.append(
                        f"Follow-up or contrast · [{escape(other['name'])}]({other['files']})"
                    )
                    if e["altNote"]:
                        page.append(escape(e["altNote"]))
            page.extend(
                [
                    f"[Full entry and links]({SITE}#entry/{e['id']}) · "
                    + " · ".join(f"[{escape(n)}]({u})" for n, u in e["links"]),
                    "---",
                ]
            )
        yield year + ".md", re.sub(r"\n\n- ", "\n- ", "\n\n".join(page)) + "\n"
    yield "README.md", "\n\n".join(index[:3]) + "\n\n" + "\n".join(index[3:]) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    DEST.mkdir(exist_ok=True)
    for filename, text in pages():
        p = DEST / filename
        if args.check:
            assert p.read_text(encoding="utf-8") == text, f"Rebuild {filename}"
        else:
            p.write_text(text, encoding="utf-8")
