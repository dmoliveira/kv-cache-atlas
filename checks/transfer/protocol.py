"""Model-independent constants and scoring for the published-task subset."""

import re

INPUT_HASH = "f1c21878316afc024e0b8766f0a6333f3c431cc44f28845ac92edef080016227"
POLICIES = {
    "full": "Full KV",
    "a4": "Affine 4-bit",
    "tq4": "TurboQuant 4-bit",
    "recent": "Recent only",
    "sink": "Sinks + recent",
    "norm": "Key norm",
}
TASKS = {
    "niah_single_1": (
        "RULER",
        "One hidden number",
        "Find one number in repetitive background text.",
    ),
    "niah_multikey_2": (
        "RULER",
        "Competing keys",
        "Select the number for a requested key among other keys.",
    ),
    "niah_multivalue": (
        "RULER",
        "Four values",
        "Retrieve all four numbers associated with one key.",
    ),
    "vt": (
        "RULER",
        "Variable tracking",
        "Follow a chain of assignments to recover five variable names.",
    ),
    "passage_retrieval_en": (
        "LongBench",
        "Paragraph retrieval",
        "Identify the paragraph that matches a supplied abstract.",
    ),
    "passage_count": (
        "LongBench",
        "Distinct paragraphs",
        "Count unique paragraphs after removing duplicates.",
    ),
}
LIMIT = 32
EXTENDED = 128
RETEST = "niah_multivalue"
REPEATS = 3
STEPS = 8
STOP = {151645, 151643}


def score(task, target, text):
    """RULER reference coverage or LongBench numeric precision, on a 0–1 scale."""
    if TASKS[task][0] == "RULER":
        return sum(t.lower() in text.lower() for t in target) / len(target)
    numbers = re.findall(r"\d+", text)
    if not numbers:
        return 0.0
    return max(numbers.count(t.split()[-1]) / len(numbers) for t in target)


def budget(policy, size):
    return size // 4 if policy in ("recent", "sink", "norm") else size
