"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Threshold cases. For a hand-written table of 40 thresholds (the comparisons at least, more than, at most, less
than and equal to; whole and decimal amounts; one and two inputs), the generated cases and their expected values equal
the hand's. A function that is wrong at any threshold fails the harness on those cases.

The table below was written by hand. Each case is one unit in the last declared decimal place under the threshold, the
threshold itself, and one unit over it. Where an input declares no places, the places are those written in the amount.
In a rule with two inputs, the input not being varied is held at a value that makes its own thresholds decisive: true
for a rule that needs every threshold, false for a rule that needs any one. A case already made is not made twice.
"""
import itertools
import unittest
from decimal import Decimal

import support  # noqa: F401
from holeform import cases, form, harness

S, N = "so", "not so"
X, Y = "the first amount", "the second amount"
STATEMENT = {"piece": "threshold-table", "number": 1, "text": "The rule compares amounts with thresholds."}
PIECE = {"piece": "threshold-table", "version": "1", "fingerprint": form.fingerprint([STATEMENT])}


def one(comparison, amount, places, *rows):
    inp = {"thing": X}
    if places is not None:
        inp["places"] = places
    return ({"inputs": [inp], "thresholds": [{"input": X, "comparison": comparison, "amount": amount}]},
            [({X: v}, e) for v, e in rows])


def double(combine, places, t1, t2, *rows):
    inp = {"thing": X}
    if places is not None:
        inp["places"] = places
    return ({"inputs": [inp], "combine": combine,
             "thresholds": [{"input": X, "comparison": t1[0], "amount": t1[1]},
                            {"input": X, "comparison": t2[0], "amount": t2[1]}]},
            [({X: v}, e) for v, e in rows])


def two(combine, tx, ty, *rows):
    inputs = [{"thing": X}, {"thing": Y}]
    if len(tx) > 2:
        inputs[0]["places"] = tx[2]
    if len(ty) > 2:
        inputs[1]["places"] = ty[2]
    return ({"inputs": inputs, "combine": combine,
             "thresholds": [{"input": X, "comparison": tx[0], "amount": tx[1]},
                            {"input": Y, "comparison": ty[0], "amount": ty[1]}]},
            [({X: x, Y: y}, e) for x, y, e in rows])


def relative(comparison, at, places, *rows):
    inputs = [{"thing": X}, {"thing": Y}]
    if places is not None:
        for i in inputs:
            i["places"] = places
    return ({"inputs": inputs, "thresholds": [{"input": X, "comparison": comparison, "other": Y, "at": at}]},
            [({X: x, Y: y}, e) for x, y, e in rows])


# The hand's table: 22 single thresholds, 3 inputs with two thresholds, 3 rules over two inputs with one threshold
# each, and 6 comparisons of one input with another. 22 + 6 + 6 + 6 = 40 thresholds.
TABLE = [
    one("at least", "730", None, ("729", N), ("730", S), ("731", S)),
    one("more than", "730", None, ("729", N), ("730", N), ("731", S)),
    one("at most", "730", None, ("729", S), ("730", S), ("731", N)),
    one("less than", "730", None, ("729", S), ("730", N), ("731", N)),
    one("equal to", "730", None, ("729", N), ("730", S), ("731", N)),
    one("at least", "12.50", None, ("12.49", N), ("12.50", S), ("12.51", S)),
    one("more than", "12.5", 2, ("12.49", N), ("12.50", N), ("12.51", S)),
    one("at most", "0.5", None, ("0.4", S), ("0.5", S), ("0.6", N)),
    one("less than", "1,000", None, ("999", S), ("1000", N), ("1001", N)),
    one("equal to", "3.25", None, ("3.24", N), ("3.25", S), ("3.26", N)),
    one("at least", "-5", None, ("-6", N), ("-5", S), ("-4", S)),
    one("at most", "0", None, ("-1", S), ("0", S), ("1", N)),
    one("more than", "99.9", 3, ("99.899", N), ("99.900", N), ("99.901", S)),
    one("less than", "1", 0, ("0", S), ("1", N), ("2", N)),
    one("equal to", "0.01", None, ("0.00", N), ("0.01", S), ("0.02", N)),
    one("at least", "2,500.00", None, ("2499.99", N), ("2500.00", S), ("2500.01", S)),
    one("more than", "0", 1, ("-0.1", N), ("0.0", N), ("0.1", S)),
    one("at most", "7", 2, ("6.99", S), ("7.00", S), ("7.01", N)),
    one("less than", "0.125", None, ("0.124", S), ("0.125", N), ("0.126", N)),
    one("equal to", "100", 1, ("99.9", N), ("100.0", S), ("100.1", N)),
    one("at least", "18", None, ("17", N), ("18", S), ("19", S)),
    one("at most", "65.5", None, ("65.4", S), ("65.5", S), ("65.6", N)),
    double("all", 0, ("at least", "10"), ("at most", "20"),
           ("9", N), ("10", S), ("11", S), ("19", S), ("20", S), ("21", N)),
    double("any", None, ("less than", "0"), ("more than", "100"),
           ("-1", S), ("0", N), ("1", N), ("99", N), ("100", N), ("101", S)),
    double("all", 1, ("more than", "1.5"), ("less than", "2"),
           ("1.4", N), ("1.5", N), ("1.6", S), ("1.9", S), ("2.0", N), ("2.1", N)),
    two("all", ("at least", "18"), ("at least", "2"),
        ("17", "2", N), ("18", "2", S), ("19", "2", S), ("18", "1", N), ("18", "3", S)),
    two("any", ("more than", "30"), ("more than", "1.5"),
        ("29", "1.5", N), ("30", "1.5", N), ("31", "1.5", S), ("30", "1.4", N), ("30", "1.6", S)),
    two("all", ("at least", "50.00"), ("at most", "10", 0),
        ("49.99", "10", N), ("50.00", "10", S), ("50.01", "10", S), ("50.00", "9", S), ("50.00", "11", N)),
    relative("more than", ["1000"], 0,
             ("999", "1000", N), ("1000", "1000", N), ("1001", "1000", S), ("1000", "999", S),
             ("1000", "1001", N)),
    relative("at least", ["2.5"], 1,
             ("2.4", "2.5", N), ("2.5", "2.5", S), ("2.6", "2.5", S), ("2.5", "2.4", S), ("2.5", "2.6", N)),
    relative("equal to", ["7"], None,
             ("6", "7", N), ("7", "7", S), ("8", "7", N), ("7", "6", N), ("7", "8", N)),
    relative("at most", ["0"], 0,
             ("-1", "0", S), ("0", "0", S), ("1", "0", N), ("0", "-1", N), ("0", "1", S)),
    relative("less than", ["12.50"], None,
             ("12.49", "12.50", S), ("12.50", "12.50", N), ("12.51", "12.50", N), ("12.50", "12.49", N),
             ("12.50", "12.51", S)),
    relative("more than", ["10", "20"], 0,
             ("9", "10", N), ("10", "10", N), ("11", "10", S), ("10", "9", S), ("10", "11", N),
             ("19", "20", N), ("20", "20", N), ("21", "20", S), ("20", "19", S), ("20", "21", N)),
]

SWAPS = {"at least": ["more than"], "more than": ["at least"], "at most": ["less than"], "less than": ["at most"],
         "equal to": ["at least", "at most"]}
TEST = {"at least": lambda v, a: v >= a, "more than": lambda v, a: v > a, "at most": lambda v, a: v <= a,
        "less than": lambda v, a: v < a, "equal to": lambda v, a: v == a}


def function_for(rule, wrong=None):
    """A function written apart from cases.py from the rule. wrong = (threshold index, comparison, amount shift)
    makes it wrong at that one threshold."""
    things = [x["thing"] for x in rule["inputs"]]

    def fn(inputs):
        missing = [t for t in things if t not in inputs]
        if missing:
            return {"cannot tell": missing}
        v = {t: Decimal(inputs[t].replace(",", "")) for t in things}
        results = []
        for i, t in enumerate(rule["thresholds"]):
            cmp = t["comparison"]
            shift = Decimal(0)
            if wrong is not None and wrong[0] == i:
                cmp, shift = wrong[1], wrong[2]
            other = v[t["other"]] if "other" in t else Decimal(t["amount"].replace(",", ""))
            results.append(TEST[cmp](v[t["input"]], other + shift))
        ok = all(results) if rule.get("combine", "all") == "all" else any(results)
        return {"value": S if ok else N, "grounds": list(things)}
    return fn


def hole_for(rule):
    return form.finish({
        "form": "hole/1", "kind": "missing computation", "about": ["the rule holds"], "in": [PIECE], "case": None,
        "blocks": [{"question": "Does the rule hold?", "stands": "open"}], "for_whom": "developer",
        "owner": "the owner", "position": [1], "thing": "the rule holds", "grade": 2, "returns": [S, N],
        "inputs": [{"thing": x["thing"], "takes": "an amount", "values": [], "unit": None} for x in rule["inputs"]],
        "definition": {"words": "The rule holds when its amounts meet its thresholds.", "source": STATEMENT},
        "contract": dict(form.CONTRACT), "thresholds": cases.hole_thresholds(rule, used_by=[STATEMENT]),
        "cases": cases.threshold_cases(rule), "checks": [{"check": c} for c in form.CHECKS],
        "needed_by": [STATEMENT]})


class Engine:
    def clashes(self, hole, inputs, value):
        return None  # the test's engine holds nothing that a value could clash with


class Cases(unittest.TestCase):

    def test_the_table_holds_40_thresholds_of_every_kind(self):
        thresholds = [t for rule, _ in TABLE for t in rule["thresholds"]]
        self.assertEqual(40, len(thresholds))
        self.assertEqual(set(TEST), {t["comparison"] for t in thresholds})
        self.assertTrue(any(len(rule["inputs"]) == 1 for rule, _ in TABLE))
        self.assertTrue(any(len(rule["inputs"]) == 2 for rule, _ in TABLE))

    def test_the_cases_and_their_expected_values_are_the_hand_s(self):
        for i, (rule, want) in enumerate(TABLE):
            with self.subTest(rule=i + 1):
                got = cases.threshold_cases(rule)
                self.assertEqual(want, [(c["inputs"], c["expected"]) for c in got])
                names = [c["name"] for c in got]
                self.assertEqual(len(names), len(set(names)))
                for c in got:
                    self.assertTrue(c["why"].strip())
                    self.assertEqual([], c["follows"])

    def test_every_hole_made_from_the_cases_validates(self):
        for rule, _ in TABLE:
            self.assertEqual([], form.validate(hole_for(rule)))

    def test_a_right_function_passes_and_a_function_wrong_at_any_threshold_fails(self):
        refused = 0
        for i, (rule, _) in enumerate(TABLE):
            hole = hole_for(rule)
            report = harness.run(hole, {"callable": function_for(rule), "name": "right", "version": "1"}, Engine(),
                                 isolate=False)
            self.assertTrue(report["passed"], (i + 1, report["first_failure"]))
            for j, t in enumerate(rule["thresholds"]):
                places = [x.get("places") for x in rule["inputs"] if x["thing"] == t["input"]][0]
                if places is None:
                    places = cases.places_of(t["amount"] if "amount" in t else t["at"][0])
                unit = Decimal(1).scaleb(-places)
                wrongs = [(j, c, Decimal(0)) for c in SWAPS[t["comparison"]]]
                if "other" not in t:
                    wrongs += [(j, t["comparison"], unit), (j, t["comparison"], -unit)]
                for w in wrongs:
                    with self.subTest(rule=i + 1, threshold=j, wrong=str(w)):
                        r = harness.run(hole, {"callable": function_for(rule, w), "name": "wrong", "version": "1"},
                                        Engine(), isolate=False)
                        self.assertFalse(r["passed"])
                        self.assertTrue(any(c["result"].startswith("failed") for c in r["cases"]))
                        refused += 1
        # 34 fixed thresholds: 4 of them "equal to" with two swaps and two shifts, 30 with one swap and two shifts.
        # 6 comparisons of two inputs: one "equal to" with two swaps, five with one swap. 16 + 90 + 2 + 5 = 113.
        self.assertEqual(113, refused)

    def test_the_threshold_sides_of_the_hole_name_equal_to_as_two(self):
        rule = TABLE[4][0]
        self.assertEqual([("at least", "730"), ("at most", "730")],
                         [(t["comparison"], t["amount"]) for t in cases.hole_thresholds(rule)])

    def test_samples_follow_the_same_rule(self):
        self.assertEqual(["729", "730", "731"], cases.samples(["730"]))
        self.assertEqual(["12.49", "12.50", "12.51", "19.99", "20.00", "20.01"], cases.samples(["20", "12.5"], 2))
        self.assertEqual(["9", "10", "11"], cases.samples(["10", "10"]))

    def test_a_rule_out_of_form_is_refused(self):
        bad = [
            {"inputs": [{"thing": X}], "thresholds": [{"input": X, "comparison": "about", "amount": "3"}]},
            {"inputs": [{"thing": X}], "thresholds": [{"input": X, "comparison": "at least", "amount": "three"}]},
            {"inputs": [{"thing": X}], "thresholds": [{"input": Y, "comparison": "at least", "amount": "3"}]},
            {"inputs": [{"thing": X}], "thresholds": [{"input": X, "comparison": "at least", "amount": 3}]},
            {"inputs": [{"thing": X, "places": -1}], "thresholds": [{"input": X, "comparison": "at least",
                                                                       "amount": "3"}]},
            {"inputs": [{"thing": X}, {"thing": Y}], "thresholds": [
                {"input": X, "comparison": "more than", "other": Y, "at": ["1"]},
                {"input": X, "comparison": "at least", "amount": "3"}]},
            {"inputs": [{"thing": X}, {"thing": Y}], "thresholds": [
                {"input": X, "comparison": "more than", "other": Y, "at": []}]},
            {"inputs": [{"thing": X}], "combine": "some", "thresholds": [
                {"input": X, "comparison": "at least", "amount": "3"}]},
        ]
        for rule in bad:
            with self.subTest(rule=rule):
                with self.assertRaises(cases.CasesError):
                    cases.threshold_cases(rule)

    def test_no_float_is_used(self):
        for rule, _ in TABLE:
            for c in cases.threshold_cases(rule):
                form.canonical(c)
                for v in c["inputs"].values():
                    self.assertIsInstance(v, str)
        self.assertTrue(all(isinstance(x, str) for x in itertools.chain(cases.samples(["1.5"]))))


if __name__ == "__main__":
    unittest.main()
