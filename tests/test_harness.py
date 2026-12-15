"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The harness on planted functions: wrong at a threshold; wrong off a threshold; raises on one case; returns a value
with an input withheld; returns differently on a second call; reads an undeclared input. Each is refused at the named
case or check on every plant. A right function passes.

The plants run against the hand fixture of a grade 2 computation and against generated grade 2 holes. Three further
plants (a time limit passed, a float in the return, a clash reported by the engine) are run beside them.
"""
import unittest
from decimal import Decimal

import builder
import planted
import standin
import support
from holeform import fill, form, harness, record

WHEN = "2026-12-14T10:00:00Z"


def _holes():
    out = [form.finish(support.raw_hole("computation-two-years.json"))]
    b = builder.Builder(808)
    while len(out) < 4:
        h = b.computation(builder.QUESTIONS[:3], case=None)
        if h["grade"] == 2:
            out.append(form.finish(h))
    return out


def _named(hole):
    thing = hole["inputs"][0]["thing"]
    amount = Decimal(hole["thresholds"][0]["amount"].replace(",", ""))
    by_amount = sorted(hole["cases"], key=lambda c: Decimal(c["inputs"][thing].replace(",", "")))
    at = [c for c in hole["cases"] if Decimal(c["inputs"][thing].replace(",", "")) == amount][0]
    over = [c for c in by_amount if Decimal(c["inputs"][thing].replace(",", "")) > amount][0]
    return thing, hole["thresholds"][0]["amount"], by_amount[0], at, over


def _content(fn, name="planted"):
    return {"callable": fn, "name": name, "version": "1"}


class Harness(unittest.TestCase):

    def run_plant(self, hole, fn, engine=None, time_limit=5.0):
        return harness.run(hole, _content(fn), engine or standin.CountingEngine(), time_limit=time_limit)

    def check_result(self, report, name):
        return [c for c in report["checks"] if c["check"] == name][0]

    def test_each_plant_is_refused_at_the_named_case_or_check(self):
        plants = 0
        for hole in _holes():
            thing, amount, far_under, at, over = _named(hole)
            far_amount = far_under["inputs"][thing]
            over_amount = over["inputs"][thing]
            expectations = [
                ("wrong at a threshold", planted.WrongAtThreshold(thing, amount), ("case", at["name"])),
                ("wrong off a threshold", planted.WrongOffThreshold(thing, amount, far_amount),
                 ("case", far_under["name"])),
                ("raises on one case", planted.RaisesOn(thing, amount, over_amount), ("case", over["name"])),
                ("a value with an input withheld", planted.ValueWhenWithheld(thing, amount),
                 ("check", "missing input")),
                ("differs on a second call", planted.DiffersOnSecondCall(thing, amount), ("check", "same again")),
                ("reads an undeclared input", planted.ReadsUndeclared(thing, amount), ("check", "inputs only")),
            ]
            for label, fn, (where, name) in expectations:
                with self.subTest(hole=hole["thing"], plant=label):
                    r = self.run_plant(hole, fn)
                    self.assertFalse(r["passed"])
                    self.assertIsNotNone(r["first_failure"])
                    if where == "case":
                        self.assertEqual(name, r["first_failure"]["case"])
                        failed = [c for c in r["cases"] if c["result"] != "passed"
                                  and not c["result"].startswith("no expected")]
                        self.assertEqual(name, failed[0]["name"])
                    else:
                        self.assertEqual("failed", self.check_result(r, name)["result"])
                        self.assertIn(name, r["first_failure"]["said"])
                        self.assertTrue(all(c["result"] == "passed" for c in r["cases"]), r["cases"])
                    self.assertTrue(r["first_failure"]["said"].endswith("."))
                    plants += 1
            if hole["thing"] == "the tenancy ran two years or more":
                r = self.run_plant(hole, planted.WrongAtThreshold(thing, amount))
                self.assertEqual("failed", self.check_result(r, "threshold side")["result"])
                r = self.run_plant(hole, planted.WrongOffThreshold(thing, amount, far_amount))
                self.assertEqual("failed", self.check_result(r, "one change")["result"])
        self.assertEqual(24, plants)

    def test_a_right_function_passes(self):
        for hole in _holes():
            thing, amount = hole["inputs"][0]["thing"], hole["thresholds"][0]["amount"]
            with self.subTest(hole=hole["thing"]):
                r = self.run_plant(hole, planted.Right(thing, amount))
                self.assertTrue(r["passed"], r)
                self.assertIsNone(r["first_failure"])
                self.assertEqual(["passed"] * 6, [c["result"] for c in r["checks"]])
                self.assertEqual(form.canonical(r), form.canonical(form.parse(form.canonical(r))))

    def test_a_time_limit_a_float_and_a_clash_are_refused(self):
        hole = _holes()[0]
        thing, amount, far_under, at, over = _named(hole)
        r = self.run_plant(hole, planted.SleepsOn(thing, amount, over["inputs"][thing]), time_limit=1.0)
        self.assertFalse(r["passed"])
        self.assertEqual(over["name"], r["first_failure"]["case"])
        r = self.run_plant(hole, planted.ReturnsFloat(thing, amount))
        self.assertFalse(r["passed"])
        self.assertEqual(far_under["name"], r["first_failure"]["case"])
        clash = form.finish(support.raw_hole("clash-within-piece.json"))
        r = self.run_plant(hole, planted.Right(thing, amount), engine=standin.CountingEngine(clash=clash,
                                                                                              clash_on="so"))
        self.assertFalse(r["passed"])
        self.assertEqual(at["name"], r["first_failure"]["case"])
        self.assertEqual("failed", self.check_result(r, "no clash")["result"])
        self.assertEqual(clash["key"], r["clashes"][0]["key"])

    def test_a_function_that_runs_where_it_cannot_be_sent_is_watched_by_a_thread(self):
        hole = _holes()[0]
        fn = planted.Right("the length of the tenancy", "730")
        r = harness.run(hole, _content(lambda inputs: fn(inputs)), standin.CountingEngine(), time_limit=5.0)
        self.assertTrue(r["passed"], r)

    def test_a_refused_function_is_refused_through_the_desk_naming_the_case(self):
        hole = _holes()[0]
        thing, amount, far_under, at, over = _named(hole)
        ledger = record.Ledger()
        p = {"form": "proposal/1", "for": hole["key"], "returns": "function",
             "content": _content(planted.WrongAtThreshold(thing, amount)),
             "by": {"role": "developer", "what": "person", "name": "Omer Tal", "version": None}, "cost": None}
        life = fill.Desk(standin.CountingEngine(), ledger).offer(p, hole, open_keys=[hole["key"]], when=WHEN)
        self.assertEqual("refused", life.state)
        self.assertIn(at["name"], life.reason)
        self.assertTrue(ledger.entries[-1]["harness"].startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
