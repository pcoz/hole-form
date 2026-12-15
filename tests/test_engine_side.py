"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

conform() on a stand-in engine (specification 6.1), and a registered function supplying facts through the guarded
call (specification 3.3).
"""
import unittest

import planted
import standin
import support
from holeform import conform, form, harness


class EngineSide(unittest.TestCase):

    def test_conform_passes_a_sound_engine_and_names_the_faults_of_an_unsound_one(self):
        good = support.build_set("set-flat-four.json", form)
        e = standin.CountingEngine(sets={"the answer": good})
        r = conform(e, [{"answer": "the answer"}])
        self.assertTrue(r["passed"], r)
        bad = dict(good, holes=list(reversed(good["holes"])))
        r = conform(standin.CountingEngine(sets={"the answer": bad}), [{"answer": "the answer"}])
        self.assertFalse(r["passed"])
        self.assertTrue(any("order" in f for f in r["faults"]))
        mixed = dict(good, limits=[])
        r = conform(standin.CountingEngine(sets={"the answer": mixed}), [{"answer": "the answer"}])
        self.assertTrue(any("limit notice" in f for f in r["faults"]), r["faults"])

    def test_conform_refuses_a_phrase_matching_the_engine_s_internal_pattern(self):
        s = support.build_set("set-over-questions.json", form)
        raw = support.raw_hole("fact-unpaid-rent.json")
        raw["thing"] = raw["about"][0] = "slot:ABC12"
        h = form.finish(raw)
        q = h["blocks"][0]["question"]
        bad = dict(s, holes=form.sort_holes(s["holes"] + [h]))
        for w in bad["ways"]:
            if w["question"] == q:
                w["ways"] = w["ways"] + [[h["key"]]]
        r = conform(standin.CountingEngine(sets={"a": bad}), [{"answer": "a"}])
        self.assertTrue(any("internal" in f for f in r["faults"]), r["faults"])

    def test_a_registered_function_supplies_facts_and_a_failing_one_leaves_a_missing_fact(self):
        hole = form.finish(support.raw_hole("computation-two-years.json"))
        content = {"callable": planted.right, "name": "two years", "version": "1"}
        with self.assertRaises(harness.HarnessError):
            harness.Registered(hole, content, {"role": "developer", "name": ""})
        reg = harness.Registered(hole, content, {"role": "developer", "name": "Omer Tal"}, isolate=False)
        got = reg.supply({"the length of the tenancy": "800"})
        self.assertEqual("so", got["value"])
        self.assertEqual({"name": "two years", "version": "1"}, got["grounds"][0]["computed by"])
        reg.close()
        bad = harness.Registered(hole, {"callable": planted.RaisesOn("the length of the tenancy", "730", "5"),
                                        "name": "f", "version": "1"},
                                 {"role": "developer", "name": "Omer Tal"}, isolate=False)
        got = bad.supply({"the length of the tenancy": "5"})
        self.assertIn("cannot tell", got)
        self.assertEqual([], form.validate(got["hole"]))
        self.assertEqual("missing fact", got["hole"]["kind"])
        self.assertEqual(1, len(bad.events))
        bad.close()


if __name__ == "__main__":
    unittest.main()
