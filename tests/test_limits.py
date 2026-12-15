"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Limits. With the step limit set to 1, 3, 20 and 200, every result is either equal to the full result or
carries a limit notice and is marked incomplete. No way is reported that the oracle does not confirm, at any limit.

A step is one call of the decision function. The test counts the calls and checks that none passes the limit. It
also checks that every hole reported under a limit is one the oracle confirms, with the oracle's each_value rows.
"""
import unittest

import ruletables
import support  # noqa: F401
import test_ways
from holeform import find, form

LIMITS = (1, 3, 20, 200)
FUNCTIONS = 150


class Counted:
    """A decision function that counts its calls. The full run and the limited runs use the same class, so that the
    piece's fingerprint, which reads the function's source, is the same in both."""

    def __init__(self, fn):
        self.fn = fn
        self.calls = 0

    def __call__(self, mapping):
        self.calls += 1
        return self.fn(mapping)


class Limits(unittest.TestCase):

    def test_a_result_under_a_limit_is_whole_or_says_it_is_not(self):
        seen = {"equal": 0, "notice": 0, "partial ways": 0, "partial holes": 0}
        for i in range(FUNCTIONS):
            t = ruletables.Table(15000 + i)
            q = t.questions[0]
            for method in ("size", "proofs"):
                full = find.facts(Counted(t.decide()), t.facts, q, t.known, piece="parcel-dispatch", method=method)
                relevant = [] if t.settled_now(q) else t.relevant(q)
                oracle_ways = [] if t.settled_now(q) else t.ways(q) if relevant else [[ruletables.RULE]]
                for limit in LIMITS:
                    counted = Counted(t.decide())
                    s = find.facts(counted, t.facts, q, t.known, limit=limit, piece="parcel-dispatch",
                                   method=method)
                    where = (t.seed, method, limit)
                    self.assertEqual([], form.validate(s), where)
                    self.assertLessEqual(counted.calls, limit, where)
                    if form.canonical(s) == form.canonical(full):
                        seen["equal"] += 1
                    else:
                        self.assertFalse(s["complete"], where)
                        self.assertEqual(1, len(s["limits"]), where)
                        self.assertIn("%s" % format(limit, ","), s["limits"][0]["limit"], where)
                        seen["notice"] += 1
                    facts, ways = ruletables.read_set(s)
                    for name, got in facts.items():
                        self.assertIn(name, relevant, where)
                        rows = t.each_value(q, name)
                        if got["takes"] == "an amount":
                            rows = [("exactly %s" % v, o, h) for v, o, h in rows]
                        self.assertEqual(rows, got["rows"][q], where)
                    if facts and len(facts) < len(relevant):
                        seen["partial holes"] += 1
                    if q in ways:
                        for way in ways[q][0]:
                            self.assertIn(way, oracle_ways, where)
                        if not ways[q][1] and ways[q][0]:
                            seen["partial ways"] += 1
        self.assertTrue(all(v > 0 for v in seen.values()), seen)
        self.assertTrue(seen["equal"] > 100 and seen["notice"] > 100 and seen["partial holes"] > 5, seen)

    def test_ways_confirmed_before_the_limit_are_kept(self):
        """The hand-built function of test_ways.py has the ways [c], [a, b] and [a, d]. At every limit from 1 to 80,
        each way reported is one of these, and a result that is not whole says so."""
        decl = [{"name": x, "takes": "so or not so"} for x in "abcd"]
        full = [["c"], ["a", "b"], ["a", "d"]]
        partial = 0
        for method in ("size", "proofs"):
            for limit in range(1, 81):
                r = find.ways(test_ways.SEVERAL, decl, "Is it so?", limit=limit, method=method)
                for w in r["ways"]:
                    self.assertIn(w, full, (method, limit))
                self.assertLessEqual(r["calls"], limit)
                if r["complete"]:
                    self.assertEqual(full, r["ways"], (method, limit))
                elif r["ways"]:
                    partial += 1
        self.assertGreater(partial, 5)

    def test_the_limit_notice_names_what_remains(self):
        t = next(ruletables.Table(15000 + i) for i in range(300)
                 if len(ruletables.Table(15000 + i).unknown) >= 3
                 and not ruletables.Table(15000 + i).settled_now(ruletables.QUESTIONS[0]))
        s = find.facts(t.decide(), t.facts, t.questions[0], t.known, limit=3, piece="parcel-dispatch")
        notice = s["limits"][0]
        self.assertEqual("limit/1", notice["form"])
        self.assertEqual([{"question": t.questions[0], "stands": "open"}], notice["blocks"])
        self.assertEqual(3, notice["how_far"]["calls"])
        self.assertTrue(notice["next_steps"])
        self.assertIn("30", notice["next_steps"][0]["step"])


if __name__ == "__main__":
    unittest.main()
