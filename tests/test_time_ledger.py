"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The ledger in time. The accepted entry of a hole with time carries the time its filling is true of and its
good_until. expire() one instant before good_until, at it and one after appends nothing, nothing, and an expired entry,
and returns the keys that a withdrawal of the same filling returns. An expired filling is not in force. lapse() writes
one entry, and a second call writes none. A ledger file written by release 1.6.1 reads, and entries added to it leave
its earlier lines byte for byte. The same calls with the same instants give the same bytes twice.
"""
import os
import shutil
import tempfile
import unittest

import builder
import emit_earlier
import standin
import timeholes as T
from holeform import fill, form, record, times

WHEN = "2027-01-04T10:00:00Z"
LATER = "2027-02-04T10:00:00Z"
HOLDER = {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}
OWNER = {"role": "owner", "name": "Dana Levi"}
GOOD = "2027-02-03"


def timed_fact():
    return form.finish(T.fact(T.time(T.wanted("2027-01-04", "2027-01-08", "lapses", [T.lapse_row()]),
                                     {"within": {"from": "2027-01-01", "until": "2027-01-08"}},
                                     {"amount": "30", "unit": "day"})))


def proposal(hole, at="2027-01-04"):
    return {"form": "proposal/1", "for": hole["key"], "returns": "value",
            "content": {"value": "so", "source": "the tenant's letter", "firmness": "firm", "at": at},
            "by": HOLDER, "cost": None}


def sets():
    """A timed fact and another hole; the set before the filling holds both and a third, the set after only the
    third. The other hole is also closed by a second filling with no time."""
    qs = [T.Q1]
    h = timed_fact()
    others = []
    for thing, place in (("the flat was left clean", 4), ("the keys were handed back", 5)):
        raw = T.fact()
        raw["thing"], raw["about"], raw["position"] = thing, [thing], [place]
        others.append(form.finish(raw))

    def make(holes):
        return form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                             not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
    return h, others, make([h] + others), make([others[1]])


def scenario(path=None, use=True):
    """The timed filling (taken into use where use is true) and a second filling that also closes the other hole."""
    ledger = record.Ledger(path)
    desk = fill.Desk(standin.CountingEngine(), ledger, isolate=False)
    h, others, before, after = sets()
    life = desk.offer(proposal(h), h, [h["key"]], WHEN, before=before, after=after, on="2027-01-04")
    if use:
        life.use(WHEN)
    n = ledger.append(entry="proposed", hole=others[0], content={"returns": "statement", "content": "s"},
                      proposed_by={"role": "owner", "what": "person", "name": "Dana Levi", "version": None}, when=WHEN)
    ledger.append(entry="accepted", filling=n, hole=others[0], when=WHEN, closes=[others[0]["key"]], accepted_by={
        "engine": "stand-in", "version": "1", "check": "closes", "confirmation": "not required"})
    return ledger, life, h, others


class Accepted(unittest.TestCase):

    def test_the_accepted_entry_carries_the_time_and_good_until(self):
        ledger, life, h, _ = scenario()
        acc = ledger.entries[1]
        self.assertEqual("accepted", acc["entry"])
        self.assertEqual({"standing": "wanted", "true_of": {"at": "2027-01-04"}, "good_until": GOOD}, acc["time"])
        self.assertEqual(GOOD, ledger.good_until(1))
        self.assertEqual(GOOD, times.good_until(h, "2027-01-04"))
        for e in ledger.entries[2:]:
            self.assertNotIn("time", e)


class Expire(unittest.TestCase):

    def test_before_at_and_after_good_until(self):
        for use in (True, False):
            ledger, life, h, others = scenario(use=use)
            n = len(ledger.entries)
            self.assertEqual([], ledger.expire("2027-02-02", when=LATER))
            self.assertEqual([], ledger.expire(GOOD, when=LATER))
            self.assertEqual(n, len(ledger.entries))
            self.assertIn(1, ledger.standing())
            got = ledger.expire("2027-02-04", when=LATER)
            self.assertEqual(n + 1, len(ledger.entries))
            e = ledger.entries[-1]
            self.assertEqual(("expired", 1, LATER), (e["entry"], e["filling"], e["when"]))
            self.assertIn("good until %s" % GOOD, e["reason"])
            # A withdrawal of the same filling, in a ledger made the same way, states the same keys.
            twin, twin_life, _, _ = scenario(use=True)
            self.assertEqual(twin.withdraw(1, OWNER, LATER), got)
            self.assertEqual([h["key"]], got)
            self.assertEqual([h["key"], others[0]["key"]], ledger.closes_of(1))
            self.assertNotIn(1, ledger.standing())
            self.assertFalse(ledger.in_force(1))
            self.assertEqual([], ledger.in_force_for([h["key"]]))
            second = [e["filling"] for e in ledger.entries if e["entry"] == "proposed"][1]
            self.assertEqual([second], ledger.in_force_for([others[0]["key"]]))
            self.assertEqual([], ledger.expire("2027-03-01", when=LATER))

    def test_expired_follows_accepted_confirmed_and_in_use_and_nothing_follows_it(self):
        ledger, _, h, _ = scenario()
        ledger.expire("2027-02-04", when=LATER)
        for entry in ("in use", "confirmed", "withdrawn", "expired"):
            with self.assertRaises(record.LedgerError):
                ledger.append(entry=entry, filling=1, hole=None, when=LATER,
                              confirmed_by=OWNER if entry == "confirmed" else None,
                              withdrawn_by=OWNER if entry == "withdrawn" else None)
        ledger = record.Ledger()
        n = ledger.append(entry="proposed", hole=h, when=WHEN, content={}, proposed_by=HOLDER)
        ledger.append(entry="accepted", filling=n, hole=None, when=WHEN, accepted_by={"confirmation": "required"})
        ledger.append(entry="confirmed", filling=n, hole=None, when=WHEN, confirmed_by=HOLDER)
        ledger.append(entry="expired", filling=n, hole=None, when=WHEN)
        self.assertEqual("expired", ledger.state(n))

    def test_a_filling_in_the_other_notation_is_not_compared(self):
        ledger, _, _, _ = scenario()
        self.assertEqual([], ledger.expire("2027-06-01T00:00:00Z"))
        self.assertIn(1, ledger.standing())
        with self.assertRaises(record.LedgerError):
            ledger.expire("2027-06-01")


class Lapse(unittest.TestCase):

    def test_lapse_writes_one_entry_and_a_second_call_none(self):
        h = timed_fact()
        ledger = record.Ledger()
        self.assertIsNone(ledger.lapse(h, "2027-01-08", when=LATER))
        self.assertEqual(1, ledger.lapse(h, "2027-01-09", when=LATER))
        self.assertIsNone(ledger.lapse(h, "2027-01-10", when=LATER))
        self.assertEqual(1, len(ledger.entries))
        e = ledger.entries[0]
        self.assertEqual(("lapsed", None, h["key"]), (e["entry"], e["filling"], e["hole"]["key"]))
        self.assertEqual({"at": "2027-01-09"}, e["time"])
        self.assertEqual([], ledger.standing())

    def test_no_lapse_while_a_filling_is_in_force_or_for_a_hole_that_stays_wanted(self):
        ledger, _, h, _ = scenario()
        self.assertIsNone(ledger.lapse(h, "2027-01-09", when=LATER))
        stays = form.finish(T.fact(T.time(T.wanted(until="2027-01-08"))))
        self.assertIsNone(record.Ledger().lapse(stays, "2027-01-09", when=LATER))

    def test_a_lapse_in_dates_and_times_is_written_at_its_moment_in_utc(self):
        h = form.finish(T.choice(t=T.time(T.wanted(until="2027-01-08T17:00:00+02:00", at_close="lapses",
                                                   if_unfilled=[T.lapse_row()]))))
        ledger = record.Ledger()
        ledger.lapse(h, "2027-01-08T18:30:00+02:00")
        self.assertEqual("2027-01-08T16:30:00Z", ledger.entries[0]["when"])


class Files(unittest.TestCase):

    def test_a_ledger_written_by_1_6_1_reads_and_is_extended_with_its_lines_kept(self):
        kept = emit_earlier.LEDGER.read_bytes()
        with tempfile.TemporaryDirectory(prefix="hole-form-ledger-") as tmp:
            path = os.path.join(tmp, "ledger.jsonl")
            shutil.copy(str(emit_earlier.LEDGER), path)
            ledger = record.Ledger(path)
            self.assertEqual(21, len(ledger.entries))
            standing = ledger.standing()
            desk = fill.Desk(standin.CountingEngine(), ledger, isolate=False)
            h = timed_fact()
            desk.offer(proposal(h), h, [h["key"]], WHEN, on="2027-01-04")
            ledger.expire("2027-03-01", when=LATER)
            ledger.lapse(form.finish(T.choice(t=T.time(T.wanted(until="2027-01-08", at_close="lapses",
                                                                if_unfilled=[])))), "2027-01-09", when=LATER)
            self.assertEqual(standing, [n for n in ledger.standing() if n <= 21])
            with open(path, "rb") as f:
                now = f.read()
            self.assertTrue(now.startswith(kept))
            self.assertEqual(21 + 4, len(record.Ledger(path).entries))

    def test_the_same_calls_with_the_same_instants_give_the_same_bytes_twice(self):
        out = []
        with tempfile.TemporaryDirectory(prefix="hole-form-ledger-") as tmp:
            for i in range(2):
                path = os.path.join(tmp, "ledger-%d.jsonl" % i)
                ledger, _, h, _ = scenario(path)
                ledger.expire("2027-02-04", when=LATER)
                ledger.lapse(timed_fact(), "2027-01-09", when=LATER)
                with open(path, "rb") as f:
                    out.append(f.read())
        self.assertEqual(out[0], out[1])
        self.assertIn(b'"entry":"expired"', out[0])


if __name__ == "__main__":
    unittest.main()
