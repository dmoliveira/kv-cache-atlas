"""Fixed panel for the seed-sensitivity test. Safe to import without MLX."""

from protocol import EXTENDED, LIMIT, RETEST

# MLX-VLM uses seed + 1 for values. Keep the three key/value pairs disjoint.
SEEDS = (0, 17, 42)
CODECS = {"tq4": (4, 4), "tq42": (4, 2), "tq3": (3, 3), "tq24": (2, 4)}
HEAD_BYTES = {"full": 512, **{m: 16 * (k + v) + 4 for m, (k, v) in CODECS.items()}}
PANEL = [("full", None), *((m, s) for s in SEEDS for m in CODECS)]


def order(ix):
    shift = ix * 5 % len(PANEL)
    return PANEL[shift:] + PANEL[:shift]


def limit(task):
    return EXTENDED if task == RETEST else LIMIT
