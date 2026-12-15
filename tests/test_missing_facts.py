"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Missing facts. On 300 generated decision functions, each built from a random rule table written by the test
(ruletables.py), the missing facts reported for a question equal the oracle's: every fact whose value can change the
outcome, and no other. each_value equals the oracle's for every value. No hole is reported for a question that is
already settled.

A fact can change the outcome when there is a state of knowledge (what is known, with values for any of the other
unknown facts) in which supplying a value of the fact changes the outcome. The oracle tries every such state.
"""
import unittest

import ruletables
import support  # noqa: F401  (puts the repository root on the path)
from holeform import find, form

FUNCTIONS = 300


class MissingFacts(unittest.TestCase):

    def check_table(self, t, s):
        self.assertEqual([], form.validate(s), t.seed)
        self.assertTrue(s["complete"], t.seed)
        facts, _ = ruletables.read_set(s)
        want = {}
        for q in t.questions:
            if t.settled_now(q):
                continue
            for name in t.relevant(q):
                want.setdefault(name, []).append(q)
        self.assertEqual([x for x in t.order if x in want],
                         [h["thing"] for h in s["holes"] if h["kind"] == "missing fact"], t.seed)
        # A question that stays open whatever is supplied has one missing rule, and nothing else blocks it.
        rules = [h for h in s["holes"] if h["kind"] == "missing rule"]
        stuck = [q for q in t.questions if not t.settled_now(q) and not t.relevant(q)]
        self.assertEqual(stuck, [h["target"] for h in rules], t.seed)
        for h in rules:
            self.assertEqual([{"thing": k, "value": v} for k, v in sorted(t.known.items(), key=lambda kv:
                                                                           t.order.index(kv[0]))],
                             h["unsettled"], t.seed)
            self.assertTrue(1 <= len(h["examples"]) <= 2, t.seed)
            for e in h["examples"]:
                self.assertEqual(t.order, sorted(e, key=t.order.index), t.seed)
                self.assertFalse(t.outcome(h["target"], e)[0], t.seed)
            self.seen_rules = getattr(self, "seen_rules", 0) + 1
        for name, qs in want.items():
            got = facts[name]
            self.assertEqual(qs, got["blocks"], (t.seed, name))
            for q in qs:
                rows = t.each_value(q, name)
                if got["takes"] == "an amount":
                    rows = [("exactly %s" % v, o, h) for v, o, h in rows]
                self.assertEqual(rows, got["rows"][q], (t.seed, name, q))
            decl = t.facts[t.order.index(name)]
            self.assertEqual(decl["takes"], got["takes"])
            if decl["takes"] == "an amount":
                self.assertEqual([], got["values"])
                self.assertEqual(decl.get("unit"), got["unit"])
            else:
                self.assertEqual(t.domains[name], got["values"])
                self.assertIsNone(got["unit"])
        return want

    def test_the_missing_facts_are_the_oracle_s(self):
        seen = {"settled": 0, "holes": 0, "an amount": 0, "one of": 0, "completions": 0, "in order": 0,
                "known only": 0, "known": 0}
        for i in range(FUNCTIONS):
            t = ruletables.Table(15000 + i)
            s = find.facts(t.decide(), t.facts, t.questions[0], t.known, piece="parcel-dispatch")
            want = self.check_table(t, s)
            q = t.questions[0]
            if t.settled_now(q):
                seen["settled"] += 1
                self.assertEqual([], s["holes"], t.seed)
                self.assertEqual([], s["ways"], t.seed)
            seen["holes"] += len(want)
            seen[t.manner[q]] += 1
            seen["known"] += bool(t.known)
            for f in t.facts:
                if f["takes"] in ("an amount", "one of") and f["name"] in want:
                    seen[f["takes"]] += 1
        self.assertTrue(all(v > 5 for v in seen.values()), seen)
        self.assertGreater(getattr(self, "seen_rules", 0), 3)

    def test_a_fact_missing_for_two_questions_is_one_hole(self):
        shared = 0
        for i in range(60):
            t = ruletables.Table(15500 + i, questions=2)
            s = find.facts(t.decide(), t.facts, t.questions, t.known, piece="parcel-dispatch")
            want = self.check_table(t, s)
            shared += sum(1 for qs in want.values() if len(qs) == 2)
        self.assertGreater(shared, 10)

    def test_an_amount_needs_its_thresholds_or_samples(self):
        decl = [{"name": "the weight of the parcel", "takes": "an amount", "unit": "kilogram"}]
        with self.assertRaises(find.FindError) as e:
            find.facts(lambda m: None, decl, "Is the parcel to be sent today?")
        self.assertIn("the weight of the parcel", str(e.exception))
        self.assertIn("thresholds or sample", str(e.exception))
        decl[0]["samples"] = ["1.5", "2", "12"]
        s = find.facts(lambda m: "yes" if "the weight of the parcel" in m else None, decl,
                       "Is the parcel to be sent today?")
        rows = [r["range"] for r in s["holes"][0]["each_value"]]
        self.assertEqual(["exactly 1.5", "exactly 2", "exactly 12"], rows)

    def test_the_plain_forms_of_an_outcome_are_read(self):
        read = find.read_outcome
        self.assertEqual(find.Outcome(False, None, None), read(None))
        self.assertEqual(find.Outcome(False, None, None), read("cannot tell"))
        self.assertEqual(find.Outcome(False, None, None), read({"cannot tell": ["a fact"]}))
        self.assertEqual(find.Outcome(False, None, None), read({"settled": False}))
        self.assertEqual(find.Outcome(True, "yes", "firmly"), read(True))
        self.assertEqual(find.Outcome(True, "no", "firmly"), read(False))
        self.assertEqual(find.Outcome(True, "refund", "firmly"), read("refund"))
        self.assertEqual(find.Outcome(True, "no", "normally"),
                         read({"settled": True, "answer": "no", "holds": "normally"}))
        self.assertEqual(find.Outcome(True, "no", "normally"), read(find.Outcome(True, "no", "normally")))
        for bad in (3, 2.5, [], {"settled": True}, {"answer": "yes"}, "", {"settled": "yes", "answer": "x"}):
            with self.subTest(bad=bad):
                with self.assertRaises(find.FindError):
                    read(bad)

    def test_a_declaration_or_a_known_value_out_of_form_is_refused(self):
        q = "Is the parcel to be sent today?"
        for decl, known in (([{"name": "a", "takes": "one of", "values": ["x"]}], None),
                            ([{"name": "a", "takes": "so or not so"}, {"name": "a", "takes": "so or not so"}], None),
                            ([{"name": "a", "takes": "a colour"}], None),
                            ([{"name": "a", "takes": "so or not so"}], {"b": "so"}),
                            ([{"name": "a", "takes": "so or not so"}], {"a": "perhaps"}),
                            ([{"name": "a", "takes": "an amount", "samples": ["1"]}], {"a": "one"})):
            with self.subTest(decl=decl, known=known):
                with self.assertRaises(find.FindError):
                    find.facts(lambda m: None, decl, q, known)


if __name__ == "__main__":
    unittest.main()
