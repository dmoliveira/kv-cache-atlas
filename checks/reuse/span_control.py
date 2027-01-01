"""Exact probability of retaining a whole target under a uniformly shuffled ranking."""

from fractions import Fraction
from functools import lru_cache
from math import comb


@lru_cache
def intact(size, slots, start, end, block):
    """Probability in the unprotected interval, with zero-based [start, end).

    Order groups uniformly without replacement, then truncate to exactly slots
    positions. All tested answers are outside the short group at the far end.
    """
    assert 0 < slots < size and 0 <= start < end <= size
    if block == 1:
        width = end - start
        return Fraction(comb(slots, width), comb(size, width))
    full, short = divmod(size, block)
    assert end <= full * block
    first, last = start // block, (end - 1) // block
    required = last - first + 1
    final_depth = end - last * block

    def favorable(budget):
        complete, partial = divmod(budget, block)
        # All target groups except the rightmost one must be complete. The
        # rightmost can also land in the clipped group if enough digits fit.
        n = 1
        for offset in range(required - 1):
            n *= max(0, complete - offset)
        return n * max(0, complete - (required - 1) + int(partial >= final_depth))

    denominator = 1
    for offset in range(required):
        denominator *= full - offset
    if not short:
        return Fraction(favorable(slots), denominator)
    # Given the rank of the short group, the full groups stay uniformly ordered.
    total = 0
    for ahead in range(full + 1):
        consumed = min(short, max(0, slots - ahead * block))
        total += favorable(slots - consumed)
    return Fraction(total, (full + 1) * denominator)
