"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Cost of the boundary searches. The number of calls for each boundary is at most the number of starting amounts plus
the number of halvings the range and step imply, and the result reports the calls made.

The halvings the range and step imply are the halvings that take a gap of the whole range down to one step: the
smallest h with 2 ** h at least the number of steps in the range. A search that returns b boundaries makes at most
the starting amounts plus b times h calls, and one that returns none makes exactly the starting amounts. Each call is
counted once: the result's calls equal the amounts it lists as tried. The same holds for the searches the map makes
and for derived_cases, whose bound is two halvings for each threshold (one for each side of it).
"""
import math
import random
import unittest
from decimal import Decimal

import boundarytables as bt
import support  # noqa: F401
from holeform import cases


def halvings(a):
    return max(1, math.ceil(math.log2(a.n)))


class Cost(unittest.TestCase):

    def test_calls_are_bounded_and_reported(self):
        worst = 0.0
        for i in range(bt.FUNCTIONS):
            t = bt.Lines(34000 + i)
            rnd = random.Random(4200 + i)
            decide = t.decide()
            counted = {"calls": 0}

            def counting(facts):
                counted["calls"] += 1
                return decide(facts)
            for state in t.states(rnd, 2):
                a = rnd.choice(t.amounts)
                held = {k: v for k, v in state.items() if k != a.name}
                spread = rnd.randint(2, 33)
                counted["calls"] = 0
                r = cases.boundaries(counting, t.facts(), bt.QUESTION, held, a.name, a.low, a.high, a.step,
                                     starts=spread)
                self.assertEqual(counted["calls"], r["calls"], t.seed)
                self.assertEqual(len(r["tried"]), r["calls"], t.seed)
                bound = len(r["starts"]) + len(r["boundaries"]) * halvings(a)
                self.assertLessEqual(r["calls"], bound, t.seed)
                if not r["boundaries"]:
                    self.assertEqual(len(r["starts"]), r["calls"], t.seed)
                worst = max(worst, r["calls"] / bound)
            counted["calls"] = 0
            m = cases.boundary_map(counting, t.facts(), bt.QUESTION, [{}])
            self.assertEqual(counted["calls"], m["calls"], t.seed)
        print("\nboundary cost: the most calls of a search as a share of its bound: %.2f" % worst)

    def test_derived_cases_report_their_calls(self):
        for i in range(50):
            rnd = random.Random(42000 + i)
            n = rnd.randint(10, 5000)
            rate = Decimal(rnd.choice(("0.2", "1", "2.5")))
            counted = {"calls": 0}

            def work_out(inputs):
                counted["calls"] += 1
                return Decimal(inputs["the income"]) * rate - Decimal(inputs["the rent"])
            thresholds = [{"comparison": "at most", "amount": str(rnd.randint(0, n))} for _ in range(3)]
            r = cases.derived_cases(work_out, ["the income", "the rent"], thresholds, "the income",
                                    {"the rent": "100"}, "0", str(n), "1", starts=5)
            self.assertEqual(counted["calls"], r["calls"])
            self.assertEqual(len(r["tried"]), r["calls"])
            self.assertLessEqual(r["calls"], 5 + 2 * len(thresholds) * max(1, math.ceil(math.log2(n))))


if __name__ == "__main__":
    unittest.main()
