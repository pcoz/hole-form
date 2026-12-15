"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Reports. The method and the number of calls are in every hole set the search makes. A fact with 51 values of
which 49 decide nothing is said in under 600 characters. "1 dollar" and "2 dollars" are worded so. A readiness report
over a set with a limit notice does not say which filling would settle most.
"""
import unittest

import ruletables
import support  # noqa: F401
import test_clashes
import test_wrap
from holeform import find, form, views, words

STATES = ["S%02d" % i for i in range(51)]


class Counted:
    def __init__(self, fn):
        self.fn = fn
        self.calls = 0

    def __call__(self, mapping):
        self.calls += 1
        return self.fn(mapping)


class Reports(unittest.TestCase):

    def test_every_set_of_the_search_records_its_method_and_calls(self):
        for i in range(120):
            t = ruletables.Table(31000 + i, questions=1 + i % 2)
            for method in ("size", "proofs"):
                for settle in ("answered", "stable"):
                    for limit in (5, find.DEFAULT_LIMIT):
                        fns = {q: Counted(t.decide_for(q)) for q in t.questions}
                        s = find.facts(fns if len(t.questions) > 1 else fns[t.questions[0]], t.facts,
                                       t.questions, t.known, limit=limit, method=method, settle=settle,
                                       piece="parcel-dispatch")
                        where = (t.seed, method, settle, limit)
                        self.assertEqual([], form.validate(s), where)
                        got = s["search"]
                        self.assertEqual(sum(f.calls for f in fns.values()), got["calls"], where)
                        self.assertEqual(settle, got["settle"], where)
                        self.assertEqual(t.questions, [x["question"] for x in got["questions"]], where)
                        for x in got["questions"]:
                            # The method asked for, or "size" where "proofs" saw the function change a settled
                            # answer. A function that keeps its answers, and every function read with
                            # settle="stable", is left to "proofs".
                            q = x["question"]
                            if t.settled_now(q) or x["method"] is None:
                                continue
                            want = {method} if method == "size" or settle == "stable" or t.manner[q] != "known only" \
                                else {"size", "proofs"}
                            self.assertIn(x["method"], want, where)
        g = test_clashes.Generated(31500)
        s = find.clashes(g.consistent, g.statements, piece="leave-rules")
        self.assertIn("calls", s["search"])
        e = test_wrap.made()
        for qs in ([test_wrap.KEEP], e.questions):
            s = e.holes_over("tenancy-deposit", qs)
            self.assertEqual(qs, [x["question"] for x in s["search"]["questions"]])
            self.assertEqual([], form.validate(s))

    def test_a_set_without_the_record_of_its_search_still_validates(self):
        hs = support.build_set("set-flat-four.json", form)
        self.assertNotIn("search", hs)
        self.assertEqual([], form.validate(hs))

    def test_values_that_decide_nothing_are_said_once_as_a_count(self):
        decl = [{"name": "the state", "takes": "one of", "values": STATES},
                {"name": "the income", "takes": "an amount", "unit": "dollar", "samples": ["0", "5000"]}]

        def screen(m):
            if m.get("the state") == "S03":
                return "not covered"
            if m.get("the state") == "S07":
                return "covered"
            if "the state" in m and "the income" in m:
                return "covered" if m["the income"] == "0" else "not covered"
            return None
        s = find.facts(screen, decl, "Is the household covered?", piece="cover")
        hole = next(h for h in s["holes"] if h["thing"] == "the state")
        said = hole["said"]["holder of the case"]
        self.assertLess(len(said), 600, said)
        self.assertIn("49", said)
        self.assertIn('"S03"', said)
        self.assertIn('"S07"', said)
        self.assertEqual(51, len(hole["each_value"]))

    def test_units_in_the_singular_and_the_plural(self):
        self.assertEqual("1 dollar", words.amount("1", "dollar"))
        self.assertEqual("2 dollars", words.amount("2", "dollar"))
        self.assertEqual("1.50 dollars", words.amount("1.50", "dollar"))
        self.assertEqual("0 days", words.amount("0", "day"))
        self.assertEqual("1 day", words.amount("1", "day"))
        self.assertEqual("730", words.amount("730", None))
        self.assertEqual("dollars", words.plural("dollar"))
        decl = [{"name": "the income", "takes": "an amount", "unit": "dollar",
                 "thresholds": [{"comparison": "at least", "amount": "2"}]}]
        s = find.facts(lambda m: None if "the income" not in m else m["the income"] >= "2", decl, "Is it owed?",
                       piece="owed")
        said = s["holes"][0]["said"]["holder of the case"]
        self.assertIn("in dollars?", said)
        self.assertIn("exactly 1 dollar,", said)
        self.assertIn("exactly 2 dollars", said)
        self.assertIn("an amount in dollars", views.interface_text(s))

    def test_no_best_filling_is_named_over_a_set_with_a_limit_notice(self):
        found = 0
        for i in range(300):
            t = ruletables.Table(31000 + i)
            s = find.facts(t.decide(), t.facts, t.questions[0], t.known, limit=12, piece="parcel-dispatch")
            if not (s["limits"] and s["holes"]):
                continue
            found += 1
            text = views.readiness_text(s)
            self.assertNotIn("would settle more", text, t.seed)
            self.assertNotIn("would settle most", text, t.seed)
            self.assertIn("limit notice", views.readiness(s)["next"]["said"], t.seed)
            full = find.facts(t.decide(), t.facts, t.questions[0], t.known, piece="parcel-dispatch")
            if full["holes"]:
                self.assertIn("No other single filling would settle more questions.", views.readiness_text(full))
        self.assertGreater(found, 10)

if __name__ == "__main__":
    unittest.main()
