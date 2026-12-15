"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The ways by a bound. For a decision function whose settled answers can change back, with a function `unsettled` that
returns true only where the question is open and is kept under removal of facts, the method "bound" returns the ways
that the method "size" returns and that an oracle finds by trying every set by the definition.

The functions are those of changetables.py. Further tests compare the hole sets of find.facts, check that every case
a hole set shows was called and that a wrong shortcut is named, cover the cases in which the method "size" is used
instead, and run the comparison under settle="stable".
"""
import unittest

import changetables
import support  # noqa: F401
from holeform import find, form

FUNCTIONS = 300
LIMIT = 10 ** 7


def _found(s):
    """The set without the record of its search and without the cases of each hole, which depend on the cases the
    search met on its way."""
    out = {k: v for k, v in s.items() if k != "search"}
    out["holes"] = [{k: v for k, v in h.items() if k != "shown_by"} for h in s["holes"]]
    return out


class Bound(unittest.TestCase):

    def test_the_same_ways_as_by_size_and_as_the_oracle(self):
        change, proofs_wrong, with_ways, loose = 0, 0, 0, 0
        for i in range(FUNCTIONS):
            t = changetables.Changing(46000 + i)
            by_size = find.ways(t.decide, t.facts, t.question, method="size", limit=LIMIT, unsettled=t.unsettled)
            by_bound = find.ways(t.decide, t.facts, t.question, method="bound", limit=LIMIT, unsettled=t.unsettled)
            self.assertTrue(by_size["complete"] and by_bound["complete"], i)
            self.assertEqual(t.ways(), by_size["ways"], i)
            self.assertEqual(t.ways(), by_bound["ways"], i)
            self.assertEqual("bound", by_bound["method"], i)
            self.assertGreater(by_bound["bound"]["calls"], 0, i)
            if t.ways():
                self.assertGreater(by_bound["bound"]["sets"], 0, i)
            self.assertNotIn("bound", by_size, i)
            by_proofs = find.ways(t.decide, t.facts, t.question, method="proofs", limit=LIMIT,
                                  unsettled=t.unsettled)
            proofs_wrong += by_proofs["complete"] and by_proofs["ways"] != t.ways()
            change += t.changes_back()
            with_ways += bool(t.ways())
            loose += t.loose
        print("\nbound: %d functions; a settled answer changes back in %d; the method \"proofs\" "
              "reports as complete a result that is not the oracle's on %d; %d with a looser function unsettled; "
              "%d with at least one way" % (FUNCTIONS, change, proofs_wrong, loose, with_ways))
        self.assertGreater(change, FUNCTIONS // 2)
        self.assertGreater(with_ways, FUNCTIONS // 2)

    def test_without_the_shortcut_in_the_second_stage_too(self):
        """The oracle's ways again, with the decision function counted: the method "bound" makes no call of the
        decision function for an assignment that `unsettled` shows open."""
        for i in range(60):
            t = changetables.Changing(46000 + i)
            asked = []

            def decide(m, t=t):
                asked.append(dict(m))
                return t.decide(m)
            r = find.ways(decide, t.facts, t.question, method="bound", limit=LIMIT, unsettled=t.unsettled)
            self.assertEqual(t.ways(), r["ways"], i)
            self.assertFalse([m for m in asked if m and t.unsettled(m)], i)


class HoleSets(unittest.TestCase):

    def test_the_hole_sets_of_the_two_methods(self):
        for i in range(100):
            t = changetables.Changing(46000 + i)
            a = find.facts(t.decide, t.facts, t.question, method="size", limit=LIMIT, unsettled=t.unsettled,
                           piece="parcel-dispatch")
            b = find.facts(t.decide, t.facts, t.question, method="bound", limit=LIMIT, unsettled=t.unsettled,
                           piece="parcel-dispatch")
            self.assertTrue(a["complete"] and b["complete"], i)
            self.assertEqual(form.canonical(_found(a)), form.canonical(_found(b)), i)
            self.assertEqual([{"question": t.question, "method": "bound"}], b["search"]["questions"], i)
            self.assertEqual([], form.validate(b), i)


class ShortcutsInHoleSets(unittest.TestCase):

    def test_every_case_shown_was_called(self):
        """Every hole set made with the shortcut `unsettled`, by the method "size" or "bound", validates, and every
        case it shows gives the outcome the case records when the decision function is called directly."""
        cases = 0
        for i in range(100):
            t = changetables.Changing(46000 + i)
            for method in ("size", "bound"):
                s = find.facts(t.decide, t.facts, t.question, method=method, limit=LIMIT, unsettled=t.unsettled,
                               piece="parcel-dispatch")
                self.assertEqual([], form.validate(s), (i, method))
                for h in s["holes"]:
                    for c in h.get("shown_by", ()):
                        got = find.read_outcome(t.decide(dict(c["facts"])))
                        self.assertEqual(c["outcome"] != find.NOT_SETTLED_OUTCOME, got.settled, (i, method))
                        if got.settled:
                            self.assertEqual((c["outcome"], c["holds"]), (got.answer, got.holds), (i, method))
                        cases += 1
        self.assertGreater(cases, 200)

    def test_a_wrong_shortcut_is_named(self):
        decl = [{"name": x, "takes": "so or not so"} for x in "abc"]

        def decide(m):
            return "yes" if len(m) == 3 else None
        # the shortcut says that a and b together settle the question, and they do not
        with self.assertRaises(find.FindError) as e:
            find.facts(decide, decl, "Is it so?", settled=lambda assignment: set(assignment) == {"a", "b"})
        self.assertIn("shortcut", str(e.exception))


class FallBacks(unittest.TestCase):

    def test_refused_without_the_function(self):
        t = changetables.Changing(46000)
        with self.assertRaises(find.FindError) as e:
            find.ways(t.decide, t.facts, t.question, method="bound")
        self.assertIn('"bound"', str(e.exception))
        self.assertIn("unsettled", str(e.exception))
        with self.assertRaises(find.FindError):
            find.facts(t.decide, t.facts, t.question, method="bound")

    def test_a_method_that_is_not_one_of_the_three(self):
        t = changetables.Changing(46000)
        with self.assertRaises(find.FindError) as e:
            find.ways(t.decide, t.facts, t.question, method="quickest", unsettled=t.unsettled)
        self.assertIn('"size", "proofs" or "bound"', str(e.exception))

    def test_the_question_is_not_shown_open_with_what_is_known(self):
        for i in range(40):
            t = changetables.Changing(46000 + i)
            never = lambda assignment: False        # noqa: E731
            a = find.ways(t.decide, t.facts, t.question, method="size", limit=LIMIT, unsettled=never)
            b = find.ways(t.decide, t.facts, t.question, method="bound", limit=LIMIT, unsettled=never)
            self.assertEqual(a, b, i)
            self.assertEqual("size", b["method"], i)

    def test_seen_not_to_be_kept_under_removal(self):
        decl = [{"name": "a", "takes": "so or not so"}, {"name": "b", "takes": "so or not so"}]

        def decide(m):
            return "yes" if len(m) == 1 else None

        def unsettled(assignment):
            # true where the question is open, and so correct; but true for both facts supplied and false for
            # either one alone, and so not kept under removal
            return len(assignment) != 1
        a = find.ways(decide, decl, "Is it so?", method="size", unsettled=unsettled)
        b = find.ways(decide, decl, "Is it so?", method="bound", unsettled=unsettled)
        self.assertEqual([["a"], ["b"]], a["ways"])
        self.assertEqual(a, b)
        self.assertEqual("size", b["method"])

    def test_the_limit_in_the_first_stage(self):
        t = changetables.Changing(46007, n=7)
        a = find.ways(t.decide, t.facts, t.question, method="size", limit=2, unsettled=t.unsettled)
        b = find.ways(t.decide, t.facts, t.question, method="bound", limit=2, unsettled=t.unsettled)
        self.assertEqual(a, b)
        self.assertEqual("size", b["method"])
        self.assertFalse(b["complete"])


class Stable(unittest.TestCase):

    def test_under_stable_answers(self):
        with_ways = 0
        for i in range(100):
            t = changetables.Changing(49000 + i, n=3 + i % 3)
            a = find.ways(t.decide, t.facts, t.question, method="size", limit=LIMIT, unsettled=t.unsettled,
                          settle="stable")
            b = find.ways(t.decide, t.facts, t.question, method="bound", limit=LIMIT, unsettled=t.unsettled,
                          settle="stable")
            self.assertTrue(a["complete"] and b["complete"], i)
            self.assertEqual(a["ways"], b["ways"], i)
            self.assertEqual(a["outcome"], b["outcome"], i)
            with_ways += bool(b["ways"])
        self.assertGreater(with_ways, 50)


if __name__ == "__main__":
    unittest.main()
