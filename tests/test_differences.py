"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Two functions compared. On 100 pairs of generated functions that differ in one planted respect (a boundary
moved, a comparison changed from "at least" to "more than" or back, an input ignored), cases.differences returns at
least one case where the two differ, and every case it returns does differ when both are called directly. On pairs
that are the same function written two ways it returns none.

The pairs come from boundarytables.py, a quarter of each kind. The respect changed is one that the first function's
map shows: a boundary its map finds is moved by one to three steps or has its comparison changed, or an amount along
which its map finds a boundary is ignored. The comparison is made in five states: nothing known, and four drawn at
random.
"""
import random
import unittest

import boundarytables as bt
import support  # noqa: F401
from holeform import cases

PAIRS = 100


def direct(decide, facts):
    got = decide(dict(facts))
    return bt.words(None if got in (None, "cannot tell") else got)


class Differences(unittest.TestCase):

    def test_differences_are_found_and_each_is_real(self):
        seen = {"moved": 0, "flipped": 0, "ignored": 0, "same": 0, "cases returned": 0}
        made = 0
        seed = 40000
        while made < PAIRS:
            seed += 1
            t = bt.Lines(seed)
            rnd = random.Random(seed)
            first = t.decide()
            states = [{}] + t.states(rnd, 4)
            m = cases.boundary_map(first, t.facts(), bt.QUESTION, states)
            points = []
            for row in m["rows"]:
                a = t.by_name[row["amount"]]
                for b in row["boundaries"]:
                    points.append((t.amounts.index(a), a.cuts().index(a.position(b["above"]))))
            kind = ("moved", "flipped", "ignored", "same")[made % 4]
            if kind != "same" and not points:
                continue
            made += 1
            if kind == "moved":
                j, n = rnd.choice(points)
                second = t.decide(moved=(j, n, rnd.choice((-3, -2, -1, 1, 2, 3))))
            elif kind == "flipped":
                j, n = rnd.choice(points)
                second = t.decide(flipped=(j, n))
            elif kind == "ignored":
                j, _ = rnd.choice(points)
                second = t.decide(ignored=j)
            else:
                second = t.decide(written="another way")
            got = cases.differences(first, second, t.facts(), bt.QUESTION, states)
            seen[kind] += 1
            self.assertEqual(len(got["tried"]), got["cases tried"], seed)
            if kind == "same":
                self.assertEqual([], got["cases"], seed)
                continue
            self.assertTrue(got["cases"], (seed, kind))
            for c in got["cases"]:
                self.assertEqual(c["first"]["outcome"], direct(first, c["facts"]), seed)
                self.assertEqual(c["second"]["outcome"], direct(second, c["facts"]), seed)
                self.assertNotEqual(c["first"]["outcome"], c["second"]["outcome"], seed)
                seen["cases returned"] += 1
        print("\ndifferences:", seen)
        self.assertEqual(25, seen["same"])


if __name__ == "__main__":
    unittest.main()
