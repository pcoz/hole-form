"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Cases shown. Every missing fact and missing rule that find.facts reports on the generated functions of
stabletables.py, with and without the option settle="stable" and by both methods, carries the cases that show it in
its field shown_by, and every result of find.stable carries its cases. Calling the decision function directly with
each case returns the outcome the case records. A missing fact's cases come in pairs, one pair for each question it
blocks: the two cases differ only in that fact, and their outcomes differ.
"""
import unittest

import stabletables
import support  # noqa: F401
from holeform import find, form


def words(t, q, facts):
    o = find.read_outcome(t.decide_for(q)(facts))
    return (o.answer, o.holds) if o.settled else ("not settled", "still open")


class ShownBy(unittest.TestCase):

    def check_set(self, t, s, where):
        self.assertEqual([], form.validate(s), where)
        counted = 0
        for h in s["holes"]:
            if h["kind"] not in ("missing fact", "missing rule"):
                continue
            self.assertIn("shown_by", h, where)
            cases = h["shown_by"]
            for c in cases:
                self.assertEqual((c["outcome"], c["holds"]), words(t, c["question"], c["facts"]), where)
            if h["kind"] == "missing fact":
                qs = [b["question"] for b in h["blocks"]]
                self.assertEqual(2 * len(qs), len(cases), where)
                for n, q in enumerate(qs):
                    a, b = cases[2 * n], cases[2 * n + 1]
                    self.assertEqual((q, q), (a["question"], b["question"]), where)
                    rest_a = {k: v for k, v in a["facts"].items() if k != h["thing"]}
                    rest_b = {k: v for k, v in b["facts"].items() if k != h["thing"]}
                    self.assertEqual(rest_a, rest_b, where)
                    self.assertNotEqual(a["facts"].get(h["thing"]), b["facts"].get(h["thing"]), where)
                    self.assertNotEqual((a["outcome"], a["holds"]), (b["outcome"], b["holds"]), where)
                    for k, v in t.known.items():
                        self.assertEqual(v, a["facts"][k], where)
            else:
                self.assertEqual(len(h["examples"]), len(cases), where)
                for c in cases:
                    self.assertEqual(("not settled", "still open"), (c["outcome"], c["holds"]), where)
            counted += 1
        return counted

    def test_every_missing_fact_and_missing_rule_carries_cases(self):
        counted = 0
        for i in range(stabletables.FUNCTIONS):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            for settle in ("answered", "stable"):
                for method in ("size", "proofs"):
                    s = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch", method=method,
                                   settle=settle)
                    counted += self.check_set(t, s, (t.seed, settle, method))
        self.assertGreater(counted, 500)

    def test_two_questions_give_a_pair_for_each(self):
        pairs = 0
        for i in range(60):
            t = stabletables.Early(26500 + i, questions=2)
            s = find.facts(t.decide(), t.facts, t.questions, t.known, piece="parcel-dispatch")
            self.check_set(t, s, t.seed)
            pairs += sum(1 for h in s["holes"] if h["kind"] == "missing fact" and len(h["blocks"]) == 2)
        self.assertGreater(pairs, 5)

    def test_holes_under_a_limit_carry_cases_too(self):
        for i in range(0, stabletables.FUNCTIONS, 2):
            t = stabletables.Early(26000 + i)
            for limit in (3, 20):
                s = find.facts(t.decide(), t.facts, t.questions[0], t.known, limit=limit, piece="parcel-dispatch")
                self.check_set(t, s, (t.seed, limit))

    def test_every_result_of_the_stability_check_carries_cases(self):
        changed = 0
        for i in range(stabletables.FUNCTIONS):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            r = find.stable(t.decide(), t.facts, q, t.known)
            base = r["case"]
            self.assertEqual(t.known, base["facts"])
            self.assertEqual((base["outcome"], base["holds"]), words(t, q, base["facts"]))
            for c in r["changes"]:
                case = c["case"]
                self.assertEqual((case["outcome"], case["holds"]), words(t, q, case["facts"]), t.seed)
                self.assertNotEqual((case["outcome"], case["holds"]), (base["outcome"], base["holds"]), t.seed)
                changed += 1
        self.assertGreater(changed, 100)

    def test_a_hole_without_cases_still_validates(self):
        for name in support.HOLE_FILES:
            hole = form.finish(support.raw_hole(name))
            self.assertNotIn("shown_by", hole)
            self.assertEqual([], form.validate(hole), name)

    def test_cases_that_do_not_differ_in_the_fact_are_refused(self):
        hole = support.raw_hole("fact-written-notice.json")
        q = hole["blocks"][0]["question"]
        good = [{"question": q, "facts": {}, "outcome": "not settled", "holds": "still open"},
                {"question": q, "facts": {hole["thing"]: "so"}, "outcome": "yes", "holds": "firmly"}]
        self.assertNotIn("shown_by", form.finish(dict(hole)))
        finished = form.finish(dict(hole, shown_by=good))
        self.assertEqual(good, finished["shown_by"])
        self.assertEqual(form.finish(dict(hole))["key"], finished["key"])
        for bad in ([good[0], dict(good[1], facts={hole["thing"]: "so", "another fact": "so"})],
                    [good[0], dict(good[1], outcome="not settled", holds="still open")],
                    [good[0]],
                    [good[0], dict(good[1], question="Another question?")]):
            with self.assertRaises(form.FormError):
                form.finish(dict(hole, shown_by=bad))


if __name__ == "__main__":
    unittest.main()
