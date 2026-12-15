"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Boundaries. On 300 generated functions of one to four amounts, each with planted boundaries at whole and
decimal amounts (boundarytables.py), cases.boundaries returns every planted boundary that lies between two starting
amounts with different answers, to the stated step, and no amount that is not a boundary. Each returned case gives
the recorded answer when the function is called directly.

A gap between two neighbouring starting amounts whose answers differ holds at least one boundary. Where it holds one,
that one must be returned. Where it holds two or more, halving keeps the half whose ends differ at each step and
cannot see boundaries inside a half whose ends agree. The test then asks for at least one of them and counts the
others, and the result must say of itself that such a gap may hold more boundaries than it returns. The test prints
the counts.

Each search is made along one amount of a function, with the other amounts held at stated values or left unstated.
The starting amounts are an even spread of a size the test chooses, or the two limits with amounts the test chooses.
"""
import random
import unittest
from decimal import Decimal

import boundarytables as bt
import support  # noqa: F401
from holeform import cases

SEARCHES = 3      # searches for each function


def direct(decide, facts):
    got = decide(dict(facts))
    return bt.words(None if got in (None, "cannot tell") else got)


def plan(t, rnd):
    """(amount, held, starts) for the searches of one function."""
    out = []
    for state in t.states(rnd, SEARCHES):
        a = rnd.choice(t.amounts)
        held = {k: v for k, v in state.items() if k != a.name}
        if rnd.random() < 0.5:
            starts = rnd.randint(2, 17)
        else:
            starts = sorted({a.at(rnd.randint(0, a.n)) for _ in range(rnd.randint(0, 6))}, key=Decimal)
        out.append((a, held, starts))
    return out


class Boundaries(unittest.TestCase):

    def test_every_boundary_between_starting_amounts_that_differ_is_returned(self):
        seen = {"searches": 0, "boundaries returned": 0, "gaps that differ": 0, "gaps with several": 0,
                "boundaries in gaps with several, not returned": 0, "cannot tell on one side": 0,
                "decimal amounts": 0}
        for i in range(bt.FUNCTIONS):
            t = bt.Lines(34000 + i)
            rnd = random.Random(i)
            decide = t.decide()
            for a, held, starts in plan(t, rnd):
                r = cases.boundaries(decide, t.facts(), bt.QUESTION, held, a.name, a.low, a.high, a.step,
                                     starts=starts)
                where = (t.seed, a.name, held, starts)
                seen["searches"] += 1
                # The starting amounts: the two limits and those asked for, ascending, on the grid.
                got_starts = [a.position(s) for s in r["starts"]]
                self.assertEqual(sorted(set(got_starts)), got_starts, where)
                self.assertEqual(0, got_starts[0], where)
                self.assertEqual(a.n, got_starts[-1], where)
                if isinstance(starts, int):
                    self.assertEqual(max(starts, 2), len(got_starts), where)
                else:
                    self.assertTrue({a.position(s) for s in starts} <= set(got_starts), where)
                tried = [a.position(s) for s in r["tried"]]
                self.assertEqual(sorted(set(tried)), tried, where)
                self.assertTrue(set(got_starts) <= set(tried), where)
                self.assertEqual(len(tried), r["calls"], where)
                truth = {(b[0], b[1]): b for b in t.boundaries(a.name, held)}
                returned = set()
                for b in r["boundaries"]:
                    lo, hi = a.position(b["below"]), a.position(b["above"])
                    self.assertEqual(lo + 1, hi, where)              # one step apart
                    self.assertEqual(Decimal(a.step), Decimal(b["above"]) - Decimal(b["below"]), where)
                    self.assertIn((lo, hi), truth, (where, b))        # no amount that is not a boundary
                    for case, amount, ans in zip(b["cases"], (b["below"], b["above"]), truth[(lo, hi)][2:]):
                        facts = dict(held)
                        facts[a.name] = amount
                        self.assertEqual(facts, case["facts"], where)
                        self.assertEqual(bt.words(ans), case["outcome"], where)
                        self.assertEqual(case["outcome"], direct(decide, case["facts"]), where)
                        if ans is None:
                            seen["cannot tell on one side"] += 1
                    if "." in b["below"] and Decimal(b["below"]) != Decimal(b["below"]).to_integral_value():
                        seen["decimal amounts"] += 1
                    returned.add((lo, hi))
                    seen["boundaries returned"] += 1
                # Every planted boundary in a gap of starting amounts whose answers differ.
                along = {k: t.answer(dict(held, **{a.name: a.at(k)})) for k in got_starts}
                for x, y in zip(got_starts, got_starts[1:]):
                    if along[x] == along[y]:
                        continue
                    seen["gaps that differ"] += 1
                    inside = [k for k in truth if x <= k[0] and k[1] <= y]
                    self.assertTrue(inside, where)
                    if len(inside) == 1:
                        self.assertIn(inside[0], returned, (where, inside))
                    else:
                        seen["gaps with several"] += 1
                        self.assertTrue(returned & set(inside), (where, inside))
                        seen["boundaries in gaps with several, not returned"] += len(set(inside) - returned)
                        self.assertIn("may hold more", r["said"])
                self.assertIn("calls", r["said"])
        print("\nboundaries:", seen)
        self.assertEqual(900, seen["searches"])
        self.assertGreater(seen["boundaries returned"], 500)
        self.assertGreater(seen["decimal amounts"], 50)
        self.assertGreater(seen["cannot tell on one side"], 50)

    def test_the_arguments_are_checked(self):
        t = bt.Lines(34000)
        a = t.amounts[0]
        for bad in (dict(low="10", high="5", step="1"), dict(low="0", high="10", step="0"),
                    dict(low="0", high="10", step="3"), dict(low="0", high="10.5", step="1"),
                    dict(low=0.0, high="10", step="1")):
            with self.subTest(bad=bad):
                with self.assertRaises(cases.CasesError):
                    cases.boundaries(t.decide(), t.facts(), bt.QUESTION, {}, a.name, starts=2, **bad)
        with self.assertRaises(cases.CasesError):
            cases.boundaries(t.decide(), t.facts(), bt.QUESTION, {}, a.name, "0", "10", "1", starts=["4.5"])
        with self.assertRaises(cases.CasesError):
            cases.boundaries(t.decide(), t.facts(), bt.QUESTION, {}, "an amount not declared", "0", "10", "1")
        with self.assertRaises(cases.CasesError):
            cases.boundaries(t.decide(), t.facts(), bt.QUESTION, {a.name: "1"}, a.name, "0", "10", "1")

    def test_a_declared_range_gives_the_limits_and_the_step(self):
        t = bt.Lines(34001)
        a = t.amounts[0]
        r1 = cases.boundaries(t.decide(), t.facts(), bt.QUESTION, {}, a.name, a.low, a.high, a.step, starts=9)
        r2 = cases.boundaries(t.decide(), t.facts(starts=9), bt.QUESTION, {}, a.name)
        self.assertEqual(r1, r2)


class NotClaimed(unittest.TestCase):

    def test_two_boundaries_between_starting_amounts_that_agree_are_not_claimed(self):
        made = 0
        seed = 35000
        while made < 40:
            seed += 1
            t = bt.Lines(seed, amounts=1, points=2)
            a = t.amounts[0]
            along = t.answers_along(a.name, {})
            cuts = a.cuts()
            if len(cuts) != 2 or along[0] != along[-1] or along[cuts[0]] == along[0]:
                continue
            made += 1
            decide = t.decide()
            r = cases.boundaries(decide, t.facts(), bt.QUESTION, {}, a.name, a.low, a.high, a.step, starts=2)
            self.assertEqual([], r["boundaries"], seed)
            self.assertEqual([a.low, a.high], r["starts"], seed)
            self.assertEqual([a.low, a.high], r["tried"], seed)
            self.assertEqual(2, r["calls"], seed)
            self.assertEqual([[a.low, a.high]], r["unexamined"], seed)
            self.assertIn("not examined", r["said"], seed)
            # A finer set: one starting amount between the two boundaries.
            middle = a.at((cuts[0] + cuts[1]) // 2)
            r = cases.boundaries(decide, t.facts(), bt.QUESTION, {}, a.name, a.low, a.high, a.step,
                                 starts=[middle])
            found = [(a.position(b["below"]), a.position(b["above"])) for b in r["boundaries"]]
            self.assertEqual([(cuts[0] - 1, cuts[0]), (cuts[1] - 1, cuts[1])], found, seed)
            # An even spread fine enough finds them too.
            spread = 2 + (a.n // (cuts[1] - cuts[0])) * 2
            r = cases.boundaries(decide, t.facts(), bt.QUESTION, {}, a.name, a.low, a.high, a.step, starts=spread)
            found = [(a.position(b["below"]), a.position(b["above"])) for b in r["boundaries"]]
            self.assertEqual([(cuts[0] - 1, cuts[0]), (cuts[1] - 1, cuts[1])], found, seed)


if __name__ == "__main__":
    unittest.main()
