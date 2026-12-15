"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Interviews to a stable answer. For each generated function of stabletables.py and five generated applicants, an
interview runs with the option settle="stable". After each answer find.facts is run again with the facts known so
far. The next fact asked for is one from the smallest way of settling the question, in the readiness ranking's order,
or the ranking's first missing fact where no way is listed. The interview ends when the hole set holds no hole, or a
missing rule.

Each interview ends with the outcome the function gives when every fact of the applicant is supplied. Each fact asked
for can change the outcome in the state where it is asked, by the oracle of stabletables.py. Without the option, the
hole sets are byte for byte those made with settle="answered".
"""
import unittest

import stabletables
import support  # noqa: F401
from holeform import find, form, views, wrap

APPLICANTS = 5


def next_fact(hs):
    ranked, _, _ = views.rank(hs)
    order = {h["key"]: i for i, h in enumerate(ranked)}
    facts = [h for h in ranked if h["kind"] == "missing fact"]
    ways = [w for entry in hs["ways"] for w in entry["ways"] if all(k in order for k in w)]
    if ways:
        way = min(ways, key=lambda w: (len(w), sorted(order[k] for k in w)))
        return min((h for h in facts if h["key"] in way), key=lambda h: order[h["key"]])["thing"]
    return facts[0]["thing"]


def without_search(s):
    return {k: v for k, v in s.items() if k != "search"}


class Interview(unittest.TestCase):

    def interview(self, t, applicant, run):
        q = t.questions[0]
        known = dict(t.known)
        asked = []
        while True:
            hs = run(known)
            self.assertTrue(hs["complete"], (t.seed, known))
            kinds = [h["kind"] for h in hs["holes"]]
            if not kinds or "missing rule" in kinds:
                return known, asked, kinds
            fact = next_fact(hs)
            self.assertTrue(t.can_change(q, known, fact), (t.seed, known, fact))
            asked.append(fact)
            known[fact] = applicant[fact]

    def test_an_interview_ends_with_the_answer_for_every_fact_the_applicant_holds(self):
        seen = {"interviews": 0, "asked past an early answer": 0, "missing rule": 0, "early": 0}
        for i in range(stabletables.FUNCTIONS):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            for n, applicant in enumerate(t.applicants(APPLICANTS, t.seed)):
                applicant.update(t.known)
                known, asked, kinds = self.interview(
                    t, applicant, lambda k: find.facts(t.decide(), t.facts, q, k, piece="parcel-dispatch",
                                                       settle="stable"))
                full = t.outcome(q, applicant)
                self.assertEqual(full, t.outcome(q, known), (t.seed, n, known))
                if kinds:
                    self.assertFalse(full[0], (t.seed, n))
                    seen["missing rule"] += 1
                else:
                    self.assertTrue(full[0], (t.seed, n))
                seen["interviews"] += 1
                seen["early"] += t.early
                at = dict(t.known)
                for fact in asked:
                    if t.outcome(q, at)[0]:
                        seen["asked past an early answer"] += 1
                        break
                    at[fact] = applicant[fact]
        self.assertTrue(all(v > 20 for v in seen.values()), seen)

    def test_a_wrapped_engine_takes_the_option(self):
        for i in range(0, stabletables.FUNCTIONS, 5):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            e = wrap.wrap(t.decide(), t.facts, name="parcel-dispatch", version="1", question=q, settle="stable")
            for n, applicant in enumerate(t.applicants(2, t.seed)):
                applicant.update(t.known)
                known, _, _ = self.interview(
                    t, applicant, lambda k: e.holes_over("parcel-dispatch", [q], {"name": "applicant", "facts": k}))
                self.assertEqual(t.outcome(q, applicant), t.outcome(q, known), (t.seed, n))

    def test_without_the_option_the_sets_are_those_of_settle_answered(self):
        for i in range(stabletables.FUNCTIONS):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            for method in ("size", "proofs"):
                plain = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch", method=method)
                answered = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch", method=method,
                                      settle="answered")
                self.assertEqual(form.canonical(plain), form.canonical(answered), t.seed)
                self.assertEqual("answered", plain["search"]["settle"])
        with self.assertRaises(find.FindError):
            find.facts(lambda m: None, [{"name": "a"}], "Is it so?", settle="firmly")

    def test_the_stable_outcome_is_the_oracle_s(self):
        """With the option, the outcome counts as settled only when it is stable: the set has no hole exactly where
        the oracle's stable outcome is settled."""
        for i in range(stabletables.FUNCTIONS):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            s = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch", settle="stable")
            self.assertEqual(t.stable_outcome(q, t.known)[0], not s["holes"], t.seed)
            self.assertEqual([], form.validate(s), t.seed)


if __name__ == "__main__":
    unittest.main()
