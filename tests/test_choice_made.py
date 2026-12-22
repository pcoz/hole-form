"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A choice is made. The decider as a named person proposes a listed option: it is accepted and taken into use, and no
confirmation is asked. A model, a program and another person propose one: it is accepted, and in force only after the
decider confirms it by name; a confirmation by another role is refused. A model that offers words in place of a listed
name, and anyone naming a course that is not listed, is recorded as "cannot tell". The engine's check_statement
receives {"choice": option}. With a span that lapses, a proposal after the close is refused, and the sentences state
the rows of if_unfilled.
"""
import unittest

import standin
import timeholes as T
from holeform import fill, form, record

WHEN = "2027-01-05T10:00:00Z"
DECIDER = {"role": "decider", "what": "person", "name": "Noa Levi", "version": None}
DECIDER_CONFIRMS = {"role": "decider", "name": "Noa Levi"}
MODEL = {"role": "proposer", "what": "model", "name": "a language model", "version": "m-1 2026-12-01"}
PROGRAM = {"role": "proposer", "what": "function", "name": "cheapest course", "version": "2"}
OWNER = {"role": "owner", "what": "person", "name": "Dana Levi", "version": None}
OTHER_DECIDER = {"role": "decider", "what": "person", "name": "Omer Tal", "version": None}


class Recording(standin.CountingEngine):
    def __init__(self):
        super().__init__()
        self.statements = []

    def check_statement(self, hole, statement):
        self.statements.append(statement)
        return super().check_statement(hole, statement)


def proposal(hole, option, by, why=None, returns="choice"):
    content = {"option": option, "why": why} if returns == "choice" else option
    return {"form": "proposal/1", "for": hole["key"], "returns": returns, "content": content, "by": by,
            "cost": None}


def offer(hole, prop, on=None):
    engine = Recording()
    ledger = record.Ledger()
    life = fill.Desk(engine, ledger, isolate=False).offer(prop, hole, [hole["key"]], WHEN, on=on)
    return life, ledger, engine


class ByTheDecider(unittest.TestCase):

    def test_the_decider_in_person_needs_no_confirmation(self):
        h = form.finish(T.choice())
        life, ledger, engine = offer(h, proposal(h, "cheque", DECIDER, "the bank details are not to hand"))
        self.assertEqual("accepted", life.state, life.reason)
        self.assertFalse(life.needs_confirmation)
        self.assertTrue(life.in_force)
        self.assertEqual("not required", ledger.entries[1]["accepted_by"]["confirmation"])
        self.assertNotIn("waits for", life.notice)
        life.use(WHEN)
        self.assertEqual(["proposed", "accepted", "in use"], [e["entry"] for e in ledger.entries])
        self.assertEqual([1], ledger.standing())
        self.assertEqual([{"choice": "cheque"}], engine.statements)

    def test_a_decider_where_the_hole_names_no_one(self):
        h = form.finish(T.choice(decider=None))
        life, _, _ = offer(h, proposal(h, "cheque", OTHER_DECIDER))
        self.assertFalse(life.needs_confirmation)

    def test_another_decider_than_the_one_the_hole_names_needs_confirmation(self):
        h = form.finish(T.choice())
        life, _, _ = offer(h, proposal(h, "cheque", OTHER_DECIDER))
        self.assertEqual("accepted", life.state)
        self.assertTrue(life.needs_confirmation)


class ByOthers(unittest.TestCase):

    def test_a_model_a_program_and_another_person_wait_for_the_decider(self):
        h = form.finish(T.choice())
        for by in (MODEL, PROGRAM, OWNER):
            with self.subTest(by=by["name"]):
                life, ledger, engine = offer(h, proposal(h, "bank transfer", by))
                self.assertEqual("accepted", life.state, life.reason)
                self.assertTrue(life.needs_confirmation)
                self.assertFalse(life.in_force)
                self.assertEqual([], ledger.standing())
                self.assertIn("It waits for the confirmation of a named decider.", life.notice)
                self.assertEqual([{"choice": "bank transfer"}], engine.statements)
                for wrong in ({"role": "owner", "name": "Dana Levi"}, {"role": "holder of the case", "name": "Noa Levi"},
                              {"role": "decider", "name": "Omer Tal"}, {"role": "decider", "name": ""},
                              {"role": "the manager", "name": "Noa Levi"}):
                    with self.assertRaises(fill.StepError):
                        life.confirm(wrong, WHEN)
                with self.assertRaises(fill.StepError):
                    life.use(WHEN)
                life.confirm(DECIDER_CONFIRMS, WHEN)
                self.assertTrue(life.in_force)
                life.use(WHEN)
                self.assertEqual(["proposed", "accepted", "confirmed", "in use"],
                                 [e["entry"] for e in ledger.entries])
                self.assertEqual({"role": "decider", "name": "Noa Levi"}, ledger.entries[2]["confirmed_by"])
                self.assertEqual([1], ledger.standing())


class CannotTell(unittest.TestCase):

    def test_words_in_place_of_a_name_and_a_course_not_listed(self):
        h = form.finish(T.choice())
        cases = [
            (MODEL, proposal(h, "whichever is cheaper", MODEL)),
            (MODEL, proposal(h, "Cheque", MODEL)),
            (MODEL, proposal(h, "cheque", MODEL, returns="statement")),
            (MODEL, dict(proposal(h, "cheque", MODEL), content="cheque")),
            (DECIDER, proposal(h, "cash", DECIDER)),
            (OWNER, proposal(h, "a bank draft", OWNER)),
            (PROGRAM, proposal(h, "", PROGRAM)),
        ]
        for by, prop in cases:
            with self.subTest(content=prop["content"], by=by["name"]):
                life, ledger, engine = offer(h, prop)
                self.assertTrue(life.cannot_tell, life.state)
                self.assertEqual("cannot tell", ledger.entries[-1]["entry"])
                self.assertEqual([], engine.statements)

    def test_cannot_tell_is_allowed(self):
        h = form.finish(T.choice())
        self.assertEqual(["choice", "cannot tell"], fill.admissible(h))
        life, ledger, _ = offer(h, proposal(h, "nobody has made the choice yet", DECIDER, returns="cannot tell"))
        self.assertTrue(life.cannot_tell)
        self.assertIn("nobody has made the choice yet", life.reason)


class Lapsing(unittest.TestCase):

    def test_after_the_close_a_proposal_is_refused_and_the_sentences_state_the_rows(self):
        rows = [{"question": T.Q1, "outcome": "yes, by cheque", "holds": "by default"}]
        h = form.finish(T.choice(t=T.time(T.wanted("2027-01-04", "2027-01-08", "lapses", rows))))
        life, _, engine = offer(h, proposal(h, "bank transfer", DECIDER), on="2027-01-09")
        self.assertEqual("refused", life.state)
        self.assertIn("lapsed", life.reason)
        self.assertEqual([], engine.statements)
        self.assertEqual("accepted", offer(h, proposal(h, "bank transfer", DECIDER), on="2027-01-08")[0].state)
        said = h["said"]["decider"]
        self.assertIn("If none has come by 2027-01-08, the hole lapses and is no longer to be filled.", said)
        self.assertIn('Then the answer to "%s" is "yes, by cheque" (by default).' % T.Q1, said)
        for who in ("owner", "holder of the case", "developer"):
            self.assertIn("An answer is wanted from 2027-01-04 until 2027-01-08, both included.", h["said"][who])
            self.assertNotIn("lapses", h["said"][who])


if __name__ == "__main__":
    unittest.main()
