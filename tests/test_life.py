"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The life of a proposal. Every step not in 2.1 is refused; confirmed without a named person is refused; for each row
of 2.4 marked "always", an accepted proposal without confirmation is never in force.
"""
import itertools
import unittest

import planted
import standin
import support
from holeform import fill, form, record

WHEN = "2026-12-14T10:00:00Z"
LATER = "2026-12-14T10:05:00Z"
STATES = ["proposed", "checked", "refused", "accepted", "confirmed", "in use", "withdrawn"]
LEGAL = {("proposed", "checked"), ("checked", "refused"), ("checked", "accepted"), ("accepted", "confirmed"),
         ("accepted", "in use"), ("confirmed", "in use"), ("in use", "withdrawn")}
OWNER = {"role": "owner", "name": "Dana Levi"}
HOLDER = {"role": "holder of the case", "name": "Noa Levi"}
DEVELOPER = {"role": "developer", "name": "Omer Tal"}


def _hole(name):
    return form.finish(support.raw_hole(name))


def _p(hole, returns, content, by):
    return {"form": "proposal/1", "for": hole["key"], "returns": returns, "content": content, "by": by,
            "cost": None}


MODEL = {"role": "proposer", "what": "model", "name": "a language model", "version": "m-1 2026-12-01"}
PERSON_OWNER = {"role": "owner", "what": "person", "name": "Dana Levi", "version": None}
PERSON_DEV = {"role": "developer", "what": "person", "name": "Omer Tal", "version": None}
PERSON_HOLDER = {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}


def _always_rows():
    """One accepted proposal for each row of 2.4 whose confirmation is "always", with the confirmer it wants."""
    rule = _hole("rule-early-departure.json")
    choice = _hole("rule-choice-fair-wear.json")
    grade3 = _hole("computation-reasonable-deduction.json")
    grade2 = _hole("computation-two-years.json")
    clash = _hole("clash-within-piece.json")
    return [
        ("missing rule", rule, _p(rule, "statement", "When the tenant left early and a new tenant took the flat at "
                                                    "once, the deposit is returned in full.", PERSON_OWNER), OWNER),
        ("missing rule, by a model", rule, _p(rule, "statement", "When so, it is returned.", MODEL), OWNER),
        ("a choice between readings", choice, _p(choice, "choice", "worn carpet is fair wear", PERSON_OWNER), OWNER),
        ("grade 3 definition", grade3, _p(grade3, "definition", {"words": "A deduction is reasonable when it is no "
                                                                         "more than the cost of the repair."},
                                          PERSON_OWNER), OWNER),
        ("grade 2 function", grade2, _p(grade2, "function", {"callable": planted.right, "name": "two years",
                                                             "version": "1"}, PERSON_DEV), DEVELOPER),
        ("grade 2 function, by a model", grade2, _p(grade2, "function", {"callable": planted.right,
                                                                         "name": "two years", "version": "1"},
                                                    MODEL), DEVELOPER),
        ("clash, a listed repair", clash, _p(clash, "repair", 2, PERSON_OWNER), OWNER),
        ("clash, a model points to a repair", clash, _p(clash, "repair", 0, MODEL), OWNER),
        ("missing fact proposed by a model", _hole("fact-kitchen-condition.json"),
         _p(_hole("fact-kitchen-condition.json"), "value", {"value": "damaged", "source": "a photograph"}, MODEL),
         HOLDER),
        ("missing fact from an unnamed source", _hole("fact-kitchen-condition.json"),
         _p(_hole("fact-kitchen-condition.json"), "value", {"value": "damaged", "source": "a photograph"},
            {"role": "proposer", "what": "source", "name": "", "version": None}), HOLDER),
    ]


class Life(unittest.TestCase):

    def drive(self, to, needs=False):
        """A life driven by legal steps to the given state. Accepted to in use is a step of 2.1 only for a filling
        that needs no confirmation, so the table of steps is walked with such a life."""
        life = fill.Life(_hole("rule-early-departure.json"), "statement", needs_confirmation=needs)
        path = {"proposed": [], "checked": ["checked"], "refused": ["checked", "refused"],
                "accepted": ["checked", "accepted"], "confirmed": ["checked", "accepted", "confirmed"],
                "in use": ["checked", "accepted", "confirmed", "in use"],
                "withdrawn": ["checked", "accepted", "confirmed", "in use", "withdrawn"]}[to]
        for s in path:
            life.step(s, by=OWNER if s in ("confirmed", "withdrawn") else None)
        self.assertEqual(to, life.state)
        return life

    def test_every_step_not_in_2_1_is_refused(self):
        refused = allowed = 0
        for a, b in itertools.product(STATES, STATES):
            with self.subTest(step="%s to %s" % (a, b)):
                life = self.drive(a)
                if (a, b) in LEGAL:
                    life.step(b, by=OWNER if b in ("confirmed", "withdrawn") else None)
                    self.assertEqual(b, life.state)
                    allowed += 1
                else:
                    with self.assertRaises(fill.StepError):
                        life.step(b, by=OWNER)
                    self.assertEqual(a, life.state)
                    refused += 1
        self.assertEqual(7, allowed)
        self.assertEqual(49 - 7, refused)

    def test_confirmed_without_a_named_person_is_refused(self):
        for by in (None, {}, {"role": "owner"}, {"role": "owner", "name": ""}, {"role": "owner", "name": "   "},
                   {"role": "owner", "name": None}, {"name": "Dana Levi"}, {"role": "a model", "name": "m-1"},
                   {"role": "developer", "name": "Omer Tal"}, "Dana Levi"):
            with self.subTest(by=by):
                life = self.drive("accepted", needs=True)
                with self.assertRaises(fill.StepError):
                    life.step("confirmed", by=by)
                self.assertEqual("accepted", life.state)
                self.assertFalse(life.in_force)

    def test_an_accepted_proposal_that_needs_confirmation_is_never_in_force_without_it(self):
        for label, hole, proposal, confirmer in _always_rows():
            with self.subTest(row=label):
                ledger = record.Ledger()
                desk = fill.Desk(standin.CountingEngine(), ledger, time_limit=5.0)
                life = desk.offer(proposal, hole, open_keys=[hole["key"]], when=WHEN)
                self.assertEqual("accepted", life.state, life.reason)
                self.assertTrue(life.needs_confirmation)
                self.assertFalse(life.in_force)
                self.assertEqual([], ledger.standing())
                with self.assertRaises(fill.StepError):
                    life.use(LATER)
                self.assertFalse(life.in_force)
                wrong = OWNER if confirmer != OWNER else HOLDER
                with self.assertRaises(fill.StepError):
                    life.confirm(wrong, LATER)
                self.assertFalse(life.in_force)
                life.confirm(confirmer, LATER)
                self.assertTrue(life.in_force)
                self.assertEqual([life.filling], ledger.standing())
                self.assertEqual(confirmer, ledger.entries[-1]["confirmed_by"])
                self.assertIn(fill.LIMITS[1], life.notice)

    def test_a_fact_from_the_holder_needs_no_confirmation(self):
        hole = _hole("fact-kitchen-condition.json")
        ledger = record.Ledger()
        life = fill.Desk(standin.CountingEngine(), ledger).offer(
            _p(hole, "value", {"value": "damaged", "source": "the check-out sheet"}, PERSON_HOLDER), hole,
            open_keys=[hole["key"]], when=WHEN)
        self.assertEqual("accepted", life.state)
        self.assertFalse(life.needs_confirmation)
        self.assertTrue(life.in_force)
        life.use(LATER)
        self.assertEqual("in use", life.state)
        self.assertEqual("in use", ledger.entries[-1]["entry"])
        self.assertEqual(life.state, ledger.state(life.filling))
        life.withdraw({"role": "holder of the case", "name": "Noa Levi"}, LATER)
        self.assertEqual("withdrawn", ledger.entries[-1]["entry"])
        self.assertEqual({"role": "holder of the case", "name": "Noa Levi"}, ledger.entries[-1]["withdrawn_by"])

    def test_who_may_propose(self):
        g1 = _hole("computation-arrears-exceed-rent.json")
        g3 = _hole("computation-reasonable-deduction.json")
        clash = _hole("clash-within-piece.json")
        fact = _hole("fact-kitchen-condition.json")
        cases = [
            ("nobody proposes for grade 1", g1, _p(g1, "cannot tell", "nothing", PERSON_DEV)),
            ("a function for grade 3 is refused unread", g3,
             _p(g3, "function", {"callable": planted.right, "name": "f", "version": "1"}, PERSON_DEV)),
            ("a model may only point to a listed repair", clash,
             _p(clash, "repair", {"statement": "A new statement."}, MODEL)),
            ("a developer does not propose a fact", fact,
             _p(fact, "value", {"value": "damaged", "source": "x"}, PERSON_DEV)),
        ]
        for label, hole, p in cases:
            with self.subTest(case=label):
                engine = standin.CountingEngine()
                life = fill.Desk(engine, record.Ledger()).offer(p, hole, open_keys=[hole["key"]], when=WHEN)
                self.assertEqual("refused", life.state)
                decisions = {k: v for k, v in engine.calls.items() if k != "describe"}
                self.assertEqual({}, decisions)


if __name__ == "__main__":
    unittest.main()
