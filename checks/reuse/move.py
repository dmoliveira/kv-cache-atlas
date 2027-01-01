"""Cycle B, C and D in the last three RULER prefixes, preserving each question."""

from collections import Counter

from panels import FACT, questions

MODES = ("full", "tq42", "first-92")


def variants(case, tok):
    qs = list(questions(case))[1:]
    text = case["prefix"]
    facts = {m[1]: m for m in FACT.finditer(text)}
    slots = [facts[k] for k, _, _ in qs]
    assert len(slots) == 3 and slots == sorted(slots, key=lambda m: m.start())
    orig = tok.encode(text, add_special_tokens=False).ids
    for shift in range(3):
        changed = text
        for j in reversed(range(3)):
            m = slots[j]
            changed = (
                changed[: m.start()] + slots[(j - shift) % 3][0] + changed[m.end() :]
            )
        enc = tok.encode(changed, add_special_tokens=False)
        assert Counter(enc.ids) == Counter(orig)
        offsets = []
        for j, (_, number, _) in enumerate(qs):
            assert changed.count(number) == 1
            start = enc.char_to_token(changed.index(number))
            assert 3 * start // len(orig) == (j + shift) % 3
            offsets.append(start)
        r = (case["index"] + shift) % 3
        yield shift, dict(case, prefix=changed), qs, offsets, MODES[r:] + MODES[:r]


def measure(model, tok, key, case, warm=False, *, paired=False):
    from measure_depth import trial

    if not warm and case["index"] < 3:
        return
    for shift, c, qs, offsets, modes in variants(case, tok):
        for row in trial(
            model,
            tok,
            key,
            c,
            warm,
            prompts=qs,
            policies=modes,
            paired_shift=shift if paired else None,
        ):
            yield dict(row, shift=shift, target_token=offsets[row["asked"]])
        if warm:
            return


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from depth import INPUT
    from measure_reuse import run

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("prompts", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--key", choices=("vl4", "vl8"), default="vl8")
    p.add_argument(
        "--paired",
        action="store_true",
        help="alternate natural decoding and live numeric stops",
    )
    args = p.parse_args()
    from functools import partial

    run(args, partial(measure, paired=args.paired), input_hash=INPUT, documents=6)
