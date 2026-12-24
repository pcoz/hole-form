"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

What stands meanwhile is never taken for a filling. A hole that carries the field is open: a proposal for it goes
through the steps the same proposal goes through for the same hole without the field, the engine is asked the same
calls, and nothing is in force for the hole until a filling is accepted. The words of what_stands offered as a value
get no other treatment.
"""
import unittest

import meanwhileholes as M
import standin
import timeholes as T
from holeform import fill, form, record

WHEN = "2027-01-05T10:00:00Z"
HOLDER = {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}
OWNER = {"role": "owner", "what": "person", "name": "Dana Levi", "version": None}
DECIDER = {"role": "decider", "what": "person", "name": "Noa Levi", "version": None}
MODEL = {"role": "proposer", "what": "model", "name": "a language model", "version": "m-1"}


def value(v, by=HOLDER):
    return "value", {"value": v, "source": "the tenant's letter", "firmness": "firm"}, by


OFFERS = {
    "missing fact": [value("so"), value(M.STANDS), value("so", MODEL), ("cannot tell", "nobody saw it", HOLDER),
                     ("statement", M.STANDS, HOLDER)],
    "missing rule": [("statement", "The deposit is returned in full.", OWNER), ("statement", M.STANDS, OWNER),
                     ("statement", M.S3["text"], MODEL)],
    "clash": [("repair", 0, OWNER), ("repair", M.STANDS, OWNER)],
    "choice": [("choice", {"option": "cheque", "why": None}, DECIDER),
               ("choice", {"option": M.STANDS, "why": None}, DECIDER)],
    "missing computation": [("definition", {"words": M.STANDS}, OWNER), ("cannot tell", "no", MODEL)],
}


SHAPES = [("a stated rule, not so in fact", M.field(in_fact="not so", instead=M.INSTEAD)),
          ("a general rule", M.field(ground="general rule", stated_in=[M.S5])), ("bare fact", M.bare(bears_on=M.BEARS)),
          ("nothing held", M.nothing()), ("not worked out", M.NOT_WORKED_OUT)]


def carry(hole, returns, content, by, closes=True):
    engine, ledger = standin.CountingEngine(closes=closes), record.Ledger()
    desk = fill.Desk(engine, ledger, isolate=False)
    before = ledger.in_force_for([hole["key"]])
    life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": returns, "content": content, "by": by,
                       "cost": None}, hole, [hole["key"]], WHEN, on="2027-01-05")
    entries = [{k: v for k, v in e.items() if k not in ("hole", "meanwhile")} for e in ledger.entries]
    return {"before": before, "state": life.state, "reason": life.reason, "notice": life.notice,
            "confirm": life.needs_confirmation, "calls": engine.calls, "entries": entries,
            "in force": ledger.in_force_for([hole["key"]])}


class NeverAFilling(unittest.TestCase):

    def test_each_proposal_goes_as_it_goes_without_the_field(self):
        states = set()
        for kind, offers in OFFERS.items():
            for t in (None, T.time(T.wanted(until="2027-01-08"))):
                twin = M.hole(kind, t=t)
                for name, f in SHAPES:
                    h = M.hole(kind, f, t)
                    for returns, content, by in offers:
                        for closes in (True, False):
                            with self.subTest(kind=kind, example=name, returns=returns, closes=closes):
                                got = carry(h, returns, content, by, closes)
                                self.assertEqual(carry(twin, returns, content, by, closes), got)
                                self.assertEqual([], got["before"])
                                if got["state"] != "accepted":
                                    self.assertEqual([], got["in force"])
                                states.add((kind, got["state"]))
        for kind in ("missing fact", "missing rule", "clash", "choice"):
            self.assertIn((kind, "accepted"), states)
            self.assertIn((kind, "refused"), states)

    def test_the_hole_is_open_until_a_filling_is_accepted(self):
        h = M.hole(meanwhile=M.field())
        ledger = record.Ledger()
        desk = fill.Desk(standin.CountingEngine(), ledger, isolate=False)
        self.assertEqual([], ledger.in_force_for([h["key"]]))
        returns, content, by = value("so")
        life = desk.offer({"form": "proposal/1", "for": h["key"], "returns": returns, "content": content, "by": by,
                           "cost": None}, h, [h["key"]], WHEN)
        self.assertEqual("accepted", life.state)
        self.assertEqual([1], ledger.in_force_for([h["key"]]))
        self.assertEqual("hole/1", form.finish(h)["form"])


if __name__ == "__main__":
    unittest.main()
