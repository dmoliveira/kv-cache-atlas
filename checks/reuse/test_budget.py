"""Test the selectors without loading a model. Requires NumPy."""

import unittest
from fractions import Fraction
from itertools import permutations

import numpy as np
from budget import GUIDES, TILE, merge_orders, requests
from span_control import intact


class BudgetTests(unittest.TestCase):
    def test_disjoint_keys(self):
        # Include a duplicate number. Neither occurrence can be chosen.
        pairs = [(f"item-{i}", str(1000000 + i)) for i in range(351)]
        pairs[80] = (pairs[80][0], pairs[81][1])
        case = {
            "prefix": "".join(
                f"One of the special magic numbers for {k} is: {v}.\n" for k, v in pairs
            ),
            "suffix": "Retrieve item-118. The number for item-118 is",
            "targets": [pairs[118][1]],
        }
        panel = requests(case)
        self.assertEqual(panel[0][2], case["suffix"])
        self.assertEqual(len(panel), 8)
        self.assertEqual(len({v for _, v, _ in panel}), 8)
        for k, v, s in panel:
            self.assertEqual(s.count(k), 2)
            self.assertEqual(case["prefix"].count(v), 1)
            self.assertNotIn(v, s)

    def test_rank_policies(self):
        rng = np.random.default_rng(83)
        for n in (1, 15, 16, 17, 32, 67, 231, 7670):
            candidates = np.arange(4, n + 4, dtype=np.int32)
            orders = np.array(
                [[rng.permutation(candidates) for _ in range(2)] for _ in range(GUIDES)]
            )
            for tile in (1, TILE):
                actual = merge_orders(orders, 4, tile)
                # A scalar reference assigns ordinal ranks to positions or blocks.
                for h in range(2):
                    ranks = {}
                    for order in orders[:, h]:
                        ordered = dict.fromkeys((int(p) - 4) // tile for p in order)
                        for rank, g in enumerate(ordered):
                            ranks.setdefault(g, []).append(rank)
                    groups = sorted(
                        ranks, key=lambda g: (min(ranks[g]), sum(ranks[g]), g)
                    )
                    expected = [
                        p
                        for g in groups
                        for p in range(4 + g * tile, min(4 + (g + 1) * tile, 4 + n))
                    ]
                    np.testing.assert_array_equal(actual[h], expected)
                    # The first floor(budget/(guides*tile)) groups for each guide
                    # must fit, including shared groups and a short final block.
                    for budget in (0, min(64, n), n // 16, n // 4, n):
                        kept = set(actual[h, :budget])
                        self.assertEqual(len(kept), budget)
                        for order in orders[:, h]:
                            wanted = list(
                                dict.fromkeys((int(p) - 4) // tile for p in order)
                            )
                            for g in wanted[: budget // (GUIDES * tile)]:
                                self.assertTrue(
                                    set(candidates[g * tile : (g + 1) * tile]) <= kept
                                )
                np.testing.assert_array_equal(
                    merge_orders(orders[::-1], 4, tile), actual
                )

    def test_random_control(self):
        # Exhaust every group ordering, including cases with a partial group at the end.
        for n, width in [(6, 1), (8, 2), (10, 3), (11, 3), (12, 3)]:
            positions = list(range(n))
            blocks = [positions[i : i + width] for i in range(0, n, width)]
            ordered = [
                [v for block in order for v in block] for order in permutations(blocks)
            ]
            for slots in range(1, n):
                truncated = [set(order[:slots]) for order in ordered]
                for lo in range(n - n % width):
                    for hi in range(lo + 1, n - n % width + 1):
                        target = set(range(lo, hi))
                        exact = Fraction(
                            sum(target <= s for s in truncated), len(truncated)
                        )
                        self.assertEqual(intact(n, slots, lo, hi, width), exact)

    def test_shared_ranks(self):
        orders = np.tile(np.arange(4, 105, dtype=np.int32), (GUIDES, 3, 1))
        for tile in (1, TILE):
            np.testing.assert_array_equal(merge_orders(orders, 4, tile), orders[0])


if __name__ == "__main__":
    unittest.main()
