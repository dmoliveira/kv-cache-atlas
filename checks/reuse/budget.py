"""Fixed cache policies and question sets. No model runtime needed for scoring."""

from panels import FACT, questions, rotate

LABELS = "ABCDEFGH"
BLIND = (0.06, 0.24, 0.59, 0.94)
GUIDES = 4
TILE = 16
BITS = {"tq4": (4, 4), "tq42": (4, 2), "tq3": (3, 3), "tq24": (2, 4), "tq2": (2, 2)}
FORMATS = ["full", "a4", *BITS]
RULES = ["pool", "reserve", "tile"]
DIVISORS = (4, 16)
CONDITIONS = FORMATS + [f"{s}-{d}" for d in DIVISORS for s in RULES]
# The follow-up session fills the remaining cells of the 3 × 3 grid.
EXTRA = {"tq43": (4, 3), "tq34": (3, 4), "tq32": (3, 2), "tq23": (2, 3)}
CODECS = {**BITS, **EXTRA}
LAYER_SAMPLE = (0, 11, 23, 35)
PROBE_ASKS = (0, 4)
PER_HEAD = {
    "full": 512,
    "a4": 144,
    **{k: 16 * (key + value) + 4 for k, (key, value) in CODECS.items()},
}


def sequence(i):
    return rotate(CONDITIONS, i * 5)


def requests(case):
    """A–D are the published guides. E–H are disjoint facts at fixed depths."""
    known = list(questions(case))
    original = known[0][0]
    doc = case["prefix"]
    facts = [
        (m[1], m[2], m.start(2)) for m in FACT.finditer(doc) if doc.count(m[2]) == 1
    ]
    out = list(known)
    for depth in BLIND:
        key, number, _ = min(
            (p for p in facts if all(k != p[0] for k, _, _ in out)),
            key=lambda p: abs(p[2] / len(doc) - depth),
        )
        out.append((key, number, case["suffix"].replace(original, key)))
    assert len({k for k, _, _ in out}) == len({t for _, t, _ in out}) == 8
    return out


def merge_orders(orders, start, tile=1):
    """Rank by best individual rank, then summed ranks, then document order.

    Input shape is (guides, layer-head pairs, candidate positions). Tiling first
    ranks fixed groups within each guide by their best token. Expand the selected
    groups in order. The last group may contribute only a prefix to fill the budget.
    """
    import numpy as np

    guides, heads, size = orders.shape
    assert guides == GUIDES and tile in (1, TILE)
    ranks = np.empty_like(orders, dtype=np.int32)
    np.put_along_axis(ranks, orders - start, np.arange(size, dtype=np.int32), axis=-1)
    groups = (size + tile - 1) // tile
    if tile > 1:
        padded = np.pad(
            ranks, ((0, 0), (0, 0), (0, groups * tile - size)), constant_values=size
        )
        priority = padded.reshape(guides, heads, groups, tile).min(-1)
        # Ordinal group ranks, so each question has equal weight.
        ranks = priority.argsort(axis=-1).argsort(axis=-1)
    priority = np.lexsort((ranks.sum(0), ranks.min(0)), axis=-1)
    if tile > 1:
        flat = (priority[:, :, None] * tile + np.arange(tile)).reshape(heads, -1)
        priority = flat[flat < size].reshape(heads, size)
    return (priority + start).astype(np.uint32)
