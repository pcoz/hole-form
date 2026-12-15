"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The wrapper. An engine made by wrap() passes conform(). A proposal for a hole it reports goes through the gates,
and after the filling the hole is absent from the next hole set.

The decision function here decides whether part of a tenancy deposit may be kept. The wrapper is also given the
piece's statements and a consistency function, so that it reports clashes and can check a repair.
"""
import unittest

import support  # noqa: F401
from holeform import conform, engine, fill, find, form, record, wrap

KEEP = "May the landlord keep part of the deposit?"
FACTS = [
    {"name": "the kitchen was damaged", "takes": "so or not so"},
    {"name": "the rent was paid in full", "takes": "so or not so"},
    {"name": "the length of the tenancy", "takes": "an amount", "unit": "day",
     "thresholds": [{"comparison": "at least", "amount": "730"}]},
]
STATEMENTS = [
    {"what": "statement", "piece": "tenancy-deposit", "number": 1, "text": "Damage may be met from the deposit."},
    {"what": "statement", "piece": "tenancy-deposit", "number": 2, "text": "The deposit is never touched."},
    {"what": "statement", "piece": "tenancy-deposit", "number": 3, "text": "Unpaid rent may be met from it."},
]


def keep(m):
    damaged, paid = m.get("the kitchen was damaged"), m.get("the rent was paid in full")
    if damaged == "so" or paid == "not so":
        return "yes"
    if damaged == "not so" and paid == "so":
        return "no"
    return None


def consistent(subset):
    texts = {s["text"] for s in subset}
    return not ({STATEMENTS[0]["text"], STATEMENTS[1]["text"]} <= texts
                or {STATEMENTS[1]["text"], STATEMENTS[2]["text"]} <= texts)


def made():
    return wrap.wrap(keep, FACTS, name="tenancy-deposit", version="3", question=KEEP, owner="Dana Levi",
                     statements=STATEMENTS, consistent=consistent)


class Wrap(unittest.TestCase):

    def test_a_wrapped_function_passes_conform(self):
        e = made()
        self.assertIsInstance(e, engine.Engine)
        fixtures = [{"piece": "tenancy-deposit", "questions": [KEEP], "case": None},
                    {"piece": "tenancy-deposit", "questions": e.questions, "case": None},
                    {"piece": "tenancy-deposit", "questions": [KEEP],
                     "case": {"name": "Flat 4", "facts": {"the kitchen was damaged": "not so"}}},
                    {"answer": e.ask(KEEP, {"name": "Flat 4", "facts": {"the rent was paid in full": "so"}})},
                    {"answer": e.ask(KEEP, {"name": "Flat 5", "facts": {"the kitchen was damaged": "so"}})}]
        r = conform(e, fixtures)
        self.assertTrue(r["passed"], r["faults"])
        self.assertEqual(5, r["sets"])

    def test_a_proposal_goes_through_the_gates_and_its_hole_is_absent_after(self):
        e = made()
        case = {"name": "Flat 4", "facts": {"the rent was paid in full": "so"}}
        before = e.holes_over("tenancy-deposit", [KEEP], case)
        hole = next(h for h in before["holes"] if h.get("thing") == "the kitchen was damaged")
        ledger = record.Ledger()
        desk = fill.Desk(e, ledger)
        after_case = {"name": "Flat 4", "facts": {"the rent was paid in full": "so",
                                                  "the kitchen was damaged": "not so"}}
        after = e.holes_over("tenancy-deposit", [KEEP], after_case)
        life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "value",
                           "content": {"value": "not so", "source": "the check-out sheet"},
                           "by": {"role": "holder of the case", "what": "person", "name": "Noa Levi",
                                  "version": None}, "cost": None},
                          hole, open_keys={h["key"] for h in before["holes"]}, when="2026-12-14T10:00:00Z",
                          before=before, after=after)
        self.assertEqual("accepted", life.state, life.reason)
        self.assertTrue(life.in_force)
        self.assertNotIn(hole["key"], [h["key"] for h in after["holes"]])
        self.assertNotIn("the kitchen was damaged", [h.get("thing") for h in after["holes"]])
        self.assertIn(hole["key"], ledger.entries[-1]["closes"])
        self.assertEqual([], after["holes"])

    def test_a_value_that_is_not_one_of_the_fact_s_values_does_not_close(self):
        e = made()
        hole = e.holes_over("tenancy-deposit", [KEEP])["holes"][-1]
        self.assertEqual({"closes": False, "clash": None}, e.check_value(hole, "perhaps"))

    def test_the_calls_a_decision_function_cannot_answer_say_cannot_tell(self):
        e = made()
        s = e.holes_over("tenancy-deposit", [KEEP])
        hole = s["holes"][0]
        said = e.check_statement(hole, "Damage is always met from the deposit.")
        self.assertFalse(said["closes"])
        self.assertEqual([], said["clashes"])
        self.assertIn("cannot tell", said["why"])
        self.assertIsNone(e.clashes(hole, {}, "so"))
        self.assertEqual(wrap.CANNOT_TELL_STATEMENT, said["why"])

    def test_a_listed_repair_is_checked_by_calling_the_consistency_function(self):
        e = made()
        s = e.holes_over("tenancy-deposit", [find.CLASH_QUESTION])
        self.assertEqual(2, len(s["holes"]))
        for h in s["holes"]:
            for r in h["repairs"]:
                verdict = e.check_repair(h, r)
                self.assertTrue(verdict["resolved"])
                self.assertEqual([], verdict["clashes"])
                self.assertEqual(r["changes"], verdict["changes"])
        # Withdrawing statement 2 settles both clashes, so it changes the answer; withdrawing statement 1 does not.
        h = s["holes"][0]
        by_number = {r["member"]["number"]: r["changes"] for r in h["repairs"]}
        self.assertEqual([{"question": find.CLASH_QUESTION, "from": "no", "to": "yes"}], by_number[2])
        self.assertEqual([], by_number[1])
        verdict = e.check_repair(h, {"statement": "Damage is met from the deposit only after notice."})
        self.assertFalse(verdict["resolved"])
        self.assertIn("cannot tell", verdict["why"])

    def test_describe_names_the_engine(self):
        d = made().describe()
        self.assertEqual({"name", "version", "internal_patterns", "statement_form"}, set(d))
        self.assertEqual(("tenancy-deposit", "3", []), (d["name"], d["version"], d["internal_patterns"]))

    def test_a_set_for_another_piece_is_refused(self):
        with self.assertRaises(find.FindError):
            made().holes_over("another-piece", [KEEP])

    def test_every_set_validates(self):
        e = made()
        for qs in ([KEEP], e.questions, [find.CLASH_QUESTION]):
            self.assertEqual([], form.validate(e.holes_over("tenancy-deposit", qs)))


if __name__ == "__main__":
    unittest.main()
