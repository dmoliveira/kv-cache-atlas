"""Frozen conditions for the question visibility experiment, with no GPU imports."""

PROBES = {
    "tail": "Document only",
    "other": "Other question",
    "asked": "Actual question",
}
FRACTIONS = (4, 16)
MODES = ["full"] + [f"{probe}{d}" for d in FRACTIONS for probe in PROBES]
WINDOW = 32
SINKS = 4
BINS = 32
BLOCKS = 6
HEADS = 8
LAYERS = 36
WIDTH = 128
SAMPLES = 3
FAMILIES = (
    "niah_single_1",
    "niah_multikey_2",
    "niah_multivalue",
    "vt",
    "passage_retrieval_en",
)


def condition(mode):
    if mode == "full":
        return "full", 1
    probe = next(key for key in PROBES if mode.startswith(key))
    return probe, int(mode[len(probe) :])


def sequence(index):
    shift = index % len(MODES)
    return MODES[shift:] + MODES[:shift]


def bin_edges(length):
    return [i * length // BINS for i in range(BINS + 1)]
