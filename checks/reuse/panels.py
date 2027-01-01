"""Offline, deterministic construction and grading of four independent questions."""

import re
from itertools import combinations

TASK = "niah_multikey_2"
BASE = ["full", "a4", "tq4"]
SOURCES = ["q0", "q1", "q2", "q3", "tail", "pool"]
MODES = BASE + [f"{s}-{d}" for d in (4, 16) for s in SOURCES]
LETTERS = "abcd"
SUBSETS = ["".join(keys) for size in (2, 3) for keys in combinations(LETTERS, size)]
SUBSET_MODES = [f"{name}-{d}" for d in (4, 16) for name in SUBSETS]
FACT = re.compile(r"One of the special magic numbers for (\S+) is: (\d{7})\.")


def questions(case):
    doc, suffix = case["prefix"], case["suffix"]
    pairs = [(m[1], m[2], m.start(2)) for m in FACT.finditer(doc)]
    assert len(pairs) >= 300 and len({key for key, *_ in pairs}) == len(pairs)
    valid = [p for p in pairs if doc.count(p[1]) == 1]
    (original,) = (p for p in valid if p[1] in case["targets"])
    assert suffix.count(original[0]) == 2
    chosen = [original]
    for fraction in (0.15, 0.5, 0.85):
        chosen.append(
            min(
                (p for p in valid if p not in chosen),
                key=lambda p: abs(p[2] / len(doc) - fraction),
            )
        )
    for key, number, _ in chosen:
        yield key, number, suffix.replace(original[0], key)


def first_number(text):
    match = re.search(r"\d+", text)
    return match[0] if match else ""


def rotate(items, index):
    k = index % len(items)
    return items[k:] + items[:k]


def numeric_answer(text):
    """Allow comma groups in the first number. Never scan on to a later correction."""
    match = re.search(r"\d+(?:,\d+)*", text)
    if not match:
        return ""
    value = match[0]
    if "," in value and not re.fullmatch(r"\d{1,3}(?:,\d{3})+", value):
        return ""
    return value.replace(",", "")
