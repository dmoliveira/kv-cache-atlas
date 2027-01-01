"""Reconstruct comparisons of question visibility and routing from measured answers."""

from collections import Counter
from itertools import combinations

from reuse_data import CHECKPOINTS, DOCS, LETTERS, Q, reuse_csv


def mode(keys, divisor):
    if not keys:
        return f"tail-{divisor}"
    name = (
        "pool"
        if len(keys) == 4
        else f"q{keys[0]}"
        if len(keys) == 1
        else "".join(LETTERS[j] for j in sorted(keys))
    )
    return f"{name}-{divisor}"


def guide_csv(data):
    """Standalone export, including the original controls and extreme settings."""
    return reuse_csv({"rows": data["rows"] + data["subsets"]}, guides=True)


def by_count(table, divisor, n):
    visible, hidden = [], []
    for keys in combinations(Q, n):
        for i in DOCS:
            for j in Q:
                row = table[i, mode(keys, divisor), j]
                (visible if j in keys else hidden).append(row)
    return visible, hidden


def changes(table, divisor, n):
    """Change S to S + one question. Count the added and original questions separately."""
    added, existing = Counter(), Counter()
    for keys in combinations(Q, n):
        old = mode(keys, divisor)
        for k in Q:
            if k in keys:
                continue
            new = mode((*keys, k), divisor)
            for i in DOCS:
                for j in (*keys, k):
                    before, after = (
                        table[i, r, j]["numeric_score"] for r in (old, new)
                    )
                    (added if j == k else existing)[after - before] += 1
    return added, existing


def routes(table):
    full = sum(table[i, "full", 0]["cache_bytes"] for i in DOCS)
    shared = [table[i, "pool-4", j] for i in DOCS for j in Q]
    for title, code in (
        ("All four known", "pool-4"),
        ("Four dedicated caches", "routed"),
        ("TurboQuant 4-bit", "tq4"),
        ("Affine 4-bit", "a4"),
        ("Full", "full"),
    ):
        batch = [
            table[i, mode([j], 16) if code == "routed" else code, j]
            for i in DOCS
            for j in Q
        ]
        unique = {(r["index"], r["mode"]): r["cache_bytes"] for r in batch}
        delta = Counter(
            b["numeric_score"] - a["numeric_score"]
            for a, b in zip(shared, batch, strict=True)
        )
        yield title, len(unique) // len(DOCS), sum(unique.values()) / full, batch, delta


def guide_report(data):
    lines = [
        "# What if only some questions are known?",
        "",
        "[Explore the answers](https://dmoliveira.github.io/kv-cache-atlas/#guides) · [Protocol](README.md) · [840 rows](../../docs/data/guides.csv) · [Original study](RESULTS.md)",
        "",
        "Each model sees three documents and four independent questions per document. We keep the prefix budget fixed while varying which questions guide selection. Six pairs and four triples add 480 generations to the original 360. Every subset gets its own ranking. The zero-question row uses the last 32 document queries. A dash means no eligible answers. These are repeated observations of twelve prompts per model. Numeric grading accepts grouped commas.",
    ]

    def score(rows):
        return f"{sum(r['numeric_score'] for r in rows)}/{len(rows)}" if rows else "—"

    for key, name in CHECKPOINTS.items():
        table = {
            (r["index"], r["mode"], r["asked"]): r
            for r in data["rows"] + data["subsets"]
            if r["model"] == key
        }
        lines.extend(
            [
                "",
                "## " + name,
                "",
                "| Retained | Known at selection | In selection | Held out | Combined |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for d in (4, 16):
            for n in range(5):
                seen, held = by_count(table, d, n)
                lines.append(
                    f"| {100 / d:g}% | {n} | {score(seen)} | {score(held)} | {score(seen + held)} |"
                )
        lines.extend(
            [
                "",
                "### What changes when one more question guides selection?",
                "",
                "Every row compares two measured rankings for the same document. Each possible addition counts once per starting set and document. A gain flips a miss to a hit. A loss flips a hit to a miss. Unchanged answers stay in the denominator.",
                "",
                "| Retained | Known before → after | Added question, gains / losses / total | Earlier questions, gains / losses / total |",
                "| --- | --- | ---: | ---: |",
            ]
        )
        for d in (4, 16):
            for n in (1, 2, 3):
                cells = [
                    f"{t[1]} / {t[-1]} / {sum(t.values())}"
                    for t in changes(table, d, n)
                ]
                lines.append(f"| {100 / d:g}% | {n} → {n + 1} | {' | '.join(cells)} |")
        lines.extend(
            [
                "",
                "### One shared cache or four dedicated caches?",
                "",
                "The reference keeps one quarter of the positions per head. Routing gives each question its own sixteenth and uses only that cache. Both require advance knowledge of all four questions. Count each stored prefix once per document, including duplicated positions across separate caches. Rounding down causes a small byte difference. This is a storage calculation from independent branches. It excludes probes, construction, suffixes and peak memory. Each answer took one generation turn.",
                "",
                "| Layout | Caches per document | Prefix bytes vs full | Correct | Gains vs shared | Losses vs shared | Output tokens |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for title, count, ratio, batch, delta in routes(table):
            lines.append(
                f"| {title} | {count} | {ratio:.3%} | {score(batch)} | {delta[1]} | {delta[-1]} | {sum(len(r['tokens']) for r in batch)} |"
            )
    return "\n".join(lines) + "\n"
