"""Fixed policies and selection rule for 36-layer TurboQuant placement."""

from panels import rotate

INPUT = "b6e941f053ff8d9a616ead94f9e133e352fa742a07bdb3621f585b1171c3b5f7"
LAYERS = 36
DOCS = {"original": (0, 1, 2), "new": (3, 4, 5)}
BANDS = {
    "first": ("First half", tuple(range(18))),
    "last": ("Last half", tuple(range(18, 36))),
    "middle": ("Middle", tuple(range(9, 27))),
    "ends": ("Both ends", (*range(9), *range(27, 36))),
    "even": ("Even layers", tuple(range(0, 36, 2))),
    "odd": ("Odd layers", tuple(range(1, 36, 2))),
}
UNIFORM = {"full": 16, "tq2": 2, "tq32": 3, "tq42": 4}
SCHEDULES = {k: [b] * LAYERS for k, b in UNIFORM.items()}
GROUPS = {84: [], 92: []}
for size, low in ((84, 2), (92, 3)):
    for label, (_, indices) in BANDS.items():
        mode = f"{label}-{size}"
        SCHEDULES[mode] = [4 if n in indices else low for n in range(LAYERS)]
        GROUPS[size].append(mode)


def head_bytes(keys):
    return 512 if keys == 16 else 16 * (keys + 2) + 4


def size_per_head(mode):
    size = sum(map(head_bytes, SCHEDULES[mode]))
    assert size % LAYERS == 0
    return size // LAYERS


def order(index):
    return rotate(list(SCHEDULES), 5 * index)


def questions(index, position):
    return rotate(list(range(8)), index + position)


def select_layout(rows, size):
    """Use only the original 24 lookups. Ties prefer fewer tokens, then band order."""
    scores = {}
    for mode in GROUPS[size]:
        cases = [
            r for r in rows if r["index"] in DOCS["original"] and r["mode"] == mode
        ]
        assert len(cases) == len({(r["index"], r["asked"]) for r in cases}) == 24
        scores[mode] = (
            sum(r["numeric_score"] for r in cases),
            -sum(len(r["tokens"]) for r in cases),
        )
    return max(scores, key=scores.get)
