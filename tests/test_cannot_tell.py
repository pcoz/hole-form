"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Cannot tell: every form of going outside the contract listed in 2.3 (raise, time out, no return, wrong kind, value not
listed, float, closed key) is recorded as "cannot tell" and reaches the engine as no value: a counting stand-in
engine receives no call to check_value for any of them.
"""
import unittest

import standin
import support
from holeform import fill, form, record

WHEN = "2026-12-14T10:00:00Z"


def _fact():
    return form.finish(support.raw_hole("fact-kitchen-condition.json"))


def _proposal(hole, **kw):
    p = {"form": "proposal/1", "for": hole["key"], "returns": "value",
         "content": {"value": "damaged", "source": "the check-out sheet"},
         "by": {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None},
         "cost": None}
    p.update(kw)
    return p


class CannotTell(unittest.TestCase):

    def plants(self, hole):
        other = form.finish(support.raw_hole("fact-written-notice.json"))
        return [
            ("raise", standin.proposer_raises),
            ("time out", standin.proposer_sleeps),
            ("no return", standin.proposer_returns_nothing),
            ("a returns not in the table", _proposal(hole, returns="verdict")),
            ("wrong kind", _proposal(hole, returns="statement", content="The kitchen was damaged.")),
            ("wrong kind, a function for a fact", _proposal(hole, returns="function", content={"name": "f"})),
            ("value not listed", _proposal(hole, content={"value": "spotless", "source": "the sheet"})),
            ("float", _proposal(hole, content={"value": 0.5, "source": "the sheet"})),
            ("float inside the content", _proposal(hole, content={"value": "damaged", "source": "the sheet",
                                                                  "firmness": 0.9})),
            ("closed key", _proposal(hole, **{"for": other["key"]})),
            ("a key not open", "not open"),
        ]

    def test_every_way_outside_the_contract_is_cannot_tell_and_reaches_the_engine_as_no_value(self):
        hole = _fact()
        done = 0
        for label, plant in self.plants(hole):
            with self.subTest(plant=label):
                engine = standin.CountingEngine()
                ledger = record.Ledger()
                desk = fill.Desk(engine, ledger, time_limit=1.0)
                open_keys = [] if plant == "not open" else [hole["key"]]
                source = _proposal(hole) if plant == "not open" else plant
                life = desk.offer(source, hole, open_keys=open_keys, when=WHEN)
                self.assertEqual("refused", life.state)
                self.assertTrue(life.cannot_tell, label)
                self.assertEqual(0, engine.calls.get("check_value", 0))
                self.assertEqual(0, sum(engine.calls.get(c, 0) for c in ("check_statement", "check_repair",
                                                                          "clashes")))
                kinds = [e["entry"] for e in ledger.entries]
                self.assertEqual(["proposed", "cannot tell"], kinds)
                last = ledger.entries[-1]
                self.assertEqual([], last["closes"])
                self.assertTrue(last["reason"])
                self.assertNotIn("in force", [life.state])
                self.assertFalse(life.in_force)
                self.assertEqual([], ledger.standing())
                done += 1
        self.assertEqual(11, done)

    def test_an_admissible_value_does_reach_the_engine(self):
        hole = _fact()
        engine = standin.CountingEngine()
        ledger = record.Ledger()
        life = fill.Desk(engine, ledger).offer(_proposal(hole), hole, open_keys=[hole["key"]], when=WHEN)
        self.assertEqual(1, engine.calls.get("check_value", 0))
        self.assertEqual("accepted", life.state)

    def test_fields_outside_the_contract_are_ignored_and_listed(self):
        hole = _fact()
        engine = standin.CountingEngine()
        ledger = record.Ledger()
        p = _proposal(hole, verdict="the deposit is returned", answer="yes")
        fill.Desk(engine, ledger).offer(p, hole, open_keys=[hole["key"]], when=WHEN)
        self.assertEqual(["answer", "verdict"], ledger.entries[0]["ignored"])

    def test_refusals_are_offered_to_the_next_proposer(self):
        hole = _fact()
        ledger = record.Ledger()
        desk = fill.Desk(standin.CountingEngine(), ledger)
        desk.offer(_proposal(hole, content={"value": "spotless", "source": "x"}), hole, [hole["key"]], WHEN)
        offered = desk.offered(hole)
        self.assertEqual(1, len(offered["refused"]))
        self.assertIn("reason", offered["refused"][0])
        self.assertEqual(fill.CONTRACT_WORDS, offered["contract"])


if __name__ == "__main__":
    unittest.main()
