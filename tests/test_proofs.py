"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Ways from proofs. A second method finds the ways from the cases that show a question is not settled. Wherever both
methods finish, it returns the same ways as the method "size".

The comparison runs on the 300 generated functions of ruletables.py, in all three manners of reading a rule table,
and on larger functions in which a few facts decide and the rest change nothing. A further test gives find.py the two
shortcuts an engine may supply (an assignment known to be settled, and a demonstration that an assignment is not
settled), taken here from the oracle, and checks that the result is unchanged and that fewer calls are made.

The times of the two methods at 10, 20, 40 and 80 unknown facts are measured by running proofs_timing.py as a
program.
"""
import unittest

import proofs_timing
import ruletables
import support  # noqa: F401
from holeform import find, form

FUNCTIONS = 300


def _found(s):
    """The set without the record of its search and without the cases of each hole. The two methods see different
    cases on the way, so the cases that show a hole may differ."""
    out = {k: v for k, v in s.items() if k != "search"}
    out["holes"] = [{k: v for k, v in h.items() if k != "shown_by"} for h in s["holes"]]
    return out


class Counted:
    def __init__(self, fn):
        self.fn = fn
        self.calls = 0

    def __call__(self, mapping):
        self.calls += 1
        return self.fn(mapping)


class Proofs(unittest.TestCase):

    def test_both_methods_give_the_same_ways_on_the_rule_tables(self):
        compared = {"completions": 0, "in order": 0, "known only": 0}
        for i in range(FUNCTIONS):
            t = ruletables.Table(15000 + i)
            q = t.questions[0]
            by_size = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch")
            by_proofs = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch", method="proofs")
            self.assertTrue(by_size["complete"] and by_proofs["complete"], t.seed)
            self.assertEqual(form.canonical(_found(by_size)), form.canonical(_found(by_proofs)), (t.seed, t.manner[q]))
            compared[t.manner[q]] += 1
        self.assertTrue(all(v > 50 for v in compared.values()), compared)

    def test_both_methods_agree_on_larger_functions(self):
        for n in (6, 8, 10, 12):
            for seed in range(6):
                g = proofs_timing.Generated(n, 1700 + seed)
                a = find.ways(g.decide, g.facts, g.question, method="size", limit=10 ** 7)
                b = find.ways(g.decide, g.facts, g.question, method="proofs", limit=10 ** 7)
                self.assertTrue(a["complete"] and b["complete"], (n, seed))
                self.assertEqual(a["ways"], b["ways"], (n, seed))
                self.assertEqual(g.ways(), b["ways"], (n, seed))

    def test_the_two_shortcuts_change_nothing_but_the_calls(self):
        fewer = 0
        for i in range(120):
            t = ruletables.Table(15000 + i)
            q = t.questions[0]
            if t.manner[q] == "known only":
                continue

            def settled(assignment, t=t, q=q):
                m = dict(t.known)
                m.update(assignment)
                return t.outcome(q, m)[0]

            def unsettled(assignment, t=t, q=q):
                return not settled(assignment)
            for method in ("size", "proofs"):
                plain, quick = Counted(t.decide()), Counted(t.decide())
                a = find.ways(plain, t.facts, q, t.known, method=method)
                b = find.ways(quick, t.facts, q, t.known, method=method, settled=settled, unsettled=unsettled)
                self.assertEqual(a["ways"], b["ways"], (t.seed, method))
                self.assertLessEqual(quick.calls, plain.calls, (t.seed, method))
                fewer += quick.calls < plain.calls
        self.assertGreater(fewer, 20)

    def test_a_function_that_changes_a_settled_answer_is_found_by_size(self):
        """The method from proofs rests on the decision function keeping its answers. When find.py sees a
        function change a settled answer, it finds the ways by size instead, and says so in the result."""
        decl = [{"name": "a", "takes": "so or not so"}, {"name": "b", "takes": "so or not so"}]

        def changes(m):
            if m.get("a") == "so" and m.get("b") == "so":
                return "no"
            if m.get("a") == "so":
                return "yes"
            if "b" in m and "a" in m:
                return "yes"
            return None
        a = find.ways(changes, decl, "Is it so?", method="size")
        b = find.ways(changes, decl, "Is it so?", method="proofs")
        self.assertEqual(a["ways"], b["ways"])
        self.assertEqual("size", b["method"])
        self.assertEqual("proofs", find.ways(lambda m: m.get("a") == "so" if "a" in m else None, decl,
                                             "Is it so?", method="proofs")["method"])


if __name__ == "__main__":
    unittest.main()
