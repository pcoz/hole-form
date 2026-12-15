"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A map and its tests. On 100 generated functions (boundarytables.py), the boundary map's cases, stored and run
again against the same function, all agree. Against a copy of the function with one boundary moved by one step, the
comparison names cases either side of that boundary and no others. Against a copy with a boundary removed, it names the
cases of that boundary.

Each map is made over the amounts declared by range and step, in five states: nothing known, and four states drawn at
random. The boundary that is moved or removed is one the map found, chosen at random; it is traced back to its planted
point by the oracle. A case lies on a side of the boundary when its amount is one of the two amounts either side of
the boundary's cut. Every case named as changed is checked by calling the copy directly.
"""
import json
import random
import unittest

import boundarytables as bt
import support  # noqa: F401
from holeform import cases

FUNCTIONS = 100


def direct(decide, facts):
    got = decide(dict(facts))
    return bt.words(None if got in (None, "cannot tell") else got)


def found_points(t, m):
    """[(amount index, point index, cut)] for each boundary of the map, with no repeats."""
    out = []
    for row in m["rows"]:
        a = t.by_name[row["amount"]]
        j = t.amounts.index(a)
        for b in row["boundaries"]:
            c = a.position(b["above"])
            n = a.cuts().index(c)
            if (j, n, c) not in out:
                out.append((j, n, c))
    return out


def beside(t, j, c, facts):
    a = t.amounts[j]
    return a.name in facts and a.position(facts[a.name]) in (c - 1, c)


class MapAndTests(unittest.TestCase):

    def test_stored_cases_catch_a_moved_and_a_removed_boundary(self):
        seen = {"maps": 0, "cases": 0, "moved": 0, "removed": 0, "named when moved": 0, "named when removed": 0}
        for i in range(FUNCTIONS):
            t = bt.Lines(39000 + i)
            rnd = random.Random(3900 + i)
            decide = t.decide()
            states = [{}] + t.states(rnd, 4)
            m = cases.boundary_map(decide, t.facts(), bt.QUESTION, states)
            seen["maps"] += 1
            stored = cases.regression_cases(m)
            text = cases.stored_bytes(stored)
            self.assertEqual(text, cases.stored_bytes(json.loads(text.decode("utf-8"))), t.seed)
            again = cases.regression_cases(cases.boundary_map(t.decide(), t.facts(), bt.QUESTION, states))
            self.assertEqual(text, cases.stored_bytes(again), t.seed)
            seen["cases"] += len(stored["cases"])
            for c in stored["cases"]:
                self.assertEqual(c["outcome"], direct(decide, c["facts"]), t.seed)
            same = cases.rerun_cases(stored, decide)
            self.assertEqual([], same["changed"], t.seed)
            self.assertEqual(len(stored["cases"]), same["cases"], t.seed)
            points = found_points(t, m)
            if not points:
                continue
            j, n, c = rnd.choice(points)
            # One step moved.
            moved = t.decide(moved=(j, n, rnd.choice((-1, 1))))
            got = cases.rerun_cases(json.loads(text.decode("utf-8")), moved)
            seen["moved"] += 1
            self.assertTrue(got["changed"], (t.seed, j, n))
            for ch in got["changed"]:
                self.assertTrue(beside(t, j, c, ch["facts"]), (t.seed, ch))
                self.assertEqual(ch["now"]["outcome"], direct(moved, ch["facts"]), t.seed)
                self.assertNotEqual(ch["was"]["outcome"], ch["now"]["outcome"], t.seed)
                seen["named when moved"] += 1
            # Removed.
            removed = t.decide(removed=(j, n))
            got = cases.rerun_cases(stored, removed)
            seen["removed"] += 1
            of_it = [ch for ch in got["changed"] if beside(t, j, c, ch["facts"])]
            self.assertTrue(of_it, (t.seed, j, n))
            for ch in got["changed"]:
                self.assertEqual(ch["now"]["outcome"], direct(removed, ch["facts"]), t.seed)
                self.assertNotEqual(ch["was"]["outcome"], ch["now"]["outcome"], t.seed)
                seen["named when removed"] += 1
        print("\nboundary map:", seen)
        self.assertGreater(seen["moved"], 80)
        self.assertGreater(seen["removed"], 80)

    def test_the_map_s_table_and_cases(self):
        t = bt.Lines(39000)
        m = cases.boundary_map(t.decide(), t.facts(), bt.QUESTION, [{}])
        self.assertEqual(sum(len(r["boundaries"]) for r in m["rows"]), len(m["table"]))
        self.assertEqual(sum(2 * len(r["boundaries"]) for r in m["rows"]) >= len(m["cases"]), True)
        self.assertEqual(sum(r["calls"] for r in m["rows"]), m["calls"])
        for line in m["table"]:
            self.assertEqual({"state", "amount", "below", "above", "answer below", "answer above"}, set(line))
        self.assertIsInstance(cases.map_text(m), str)


if __name__ == "__main__":
    unittest.main()
