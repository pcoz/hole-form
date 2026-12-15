"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The record: closes and opens equal the difference of the two sets on generated pairs. After withdraw, the stated keys
to reopen equal closes less what another standing filling closes; a planted engine that reopens one key too many, or
one too few, is reported with the keys.
"""
import os
import random
import tempfile
import unittest

import builder
from holeform import form, record

ENGINE = {"name": "stand-in", "version": "1"}
WHEN = "2026-12-14T10:00:00Z"
PAIRS = 300


def _set(holes, qs):
    return form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                         not_mapped=[], complete=True, engine=ENGINE)


def _fill(ledger, hole, closes, rnd, confirm):
    """One filling taken through the ledger by its steps: proposed, accepted, confirmed (where wanted), used."""
    by = {"role": "owner", "what": "person", "name": "Dana Levi", "version": None}
    n = ledger.append(entry="proposed", hole=hole, content={"statement": "s"}, proposed_by=by, when=WHEN)
    ledger.append(entry="accepted", filling=n, hole=hole, accepted_by={
        "engine": "stand-in", "version": "1", "check": "closes; no clash",
        "confirmation": "required" if confirm else "not required"}, closes=closes, opens=[], when=WHEN)
    if confirm:
        ledger.append(entry="confirmed", filling=n, hole=hole, confirmed_by={"role": "owner", "name": "Dana Levi"},
                      when=WHEN)
    ledger.append(entry="in use", filling=n, hole=hole, when=WHEN)
    return n


class Record(unittest.TestCase):

    def setUp(self):
        self.qs = builder.QUESTIONS[:4]
        self.pool = [form.finish(h) for h in builder.Builder(909).holes(60, self.qs)]

    def test_closes_and_opens_are_the_difference_of_the_two_sets(self):
        rnd = random.Random(9090)
        for i in range(PAIRS):
            before = rnd.sample(self.pool, rnd.randint(0, 20))
            after = rnd.sample(self.pool, rnd.randint(0, 20))
            sb, sa = _set(before, self.qs), _set(after, self.qs)
            closes, opens = record.closes_opens(sb, sa)
            kb = [h["key"] for h in sb["holes"]]
            ka = [h["key"] for h in sa["holes"]]
            self.assertEqual([k for k in kb if k not in ka], closes, "pair %d" % i)
            self.assertEqual([k for k in ka if k not in kb], opens, "pair %d" % i)
            self.assertEqual(set(kb) - set(ka), set(closes))
            self.assertEqual(set(ka) - set(kb), set(opens))

    def test_withdraw_states_the_keys_to_reopen(self):
        rnd = random.Random(9091)
        keys = [h["key"] for h in self.pool]
        for trial in range(100):
            ledger = record.Ledger()
            fillings = []
            for j in range(rnd.randint(1, 6)):
                hole = rnd.choice(self.pool)
                closes = rnd.sample(keys, rnd.randint(1, 6))
                fillings.append((_fill(ledger, hole, closes, rnd, confirm=rnd.random() < 0.5), closes, hole))
            # Withdraw one filling, possibly after another has already been withdrawn.
            if len(fillings) > 2 and rnd.random() < 0.5:
                gone = fillings.pop(0)
                ledger.withdraw(gone[0], {"role": "owner", "name": "Dana Levi"}, WHEN)
            n, closes, hole = rnd.choice(fillings)
            others = set(k for m, c, _ in fillings if m != n for k in c)
            want = [k for k in closes if k not in others]
            stated = ledger.withdraw(n, {"role": "owner", "name": "Dana Levi"}, WHEN)
            self.assertEqual(want, stated, "trial %d" % trial)
            self.assertEqual("withdrawn", ledger.entries[-1]["entry"])
            self.assertNotIn(n, ledger.standing())

    def test_a_planted_engine_that_reopens_one_too_many_or_one_too_few_is_reported_with_the_keys(self):
        rnd = random.Random(9092)
        reported = 0
        for trial in range(100):
            present = rnd.sample(self.pool, 20)
            rest = [h for h in self.pool if h not in present]
            stated_holes = rnd.sample(rest, rnd.randint(1, 5))
            stated = [h["key"] for h in form.sort_holes(stated_holes)]
            before = _set(present, self.qs)
            right = _set(present + stated_holes, self.qs)
            ok = record.check_reopening(stated, before, right)
            self.assertTrue(ok["agrees"], ok)
            extra = rnd.choice([h for h in rest if h not in stated_holes])
            too_many = record.check_reopening(stated, before, _set(present + stated_holes + [extra], self.qs))
            self.assertFalse(too_many["agrees"])
            self.assertEqual([extra["key"]], too_many["too many"])
            self.assertEqual([], too_many["too few"])
            self.assertIn(extra["key"], too_many["said"])
            missing = rnd.choice(stated_holes)
            too_few = record.check_reopening(stated, before,
                                             _set(present + [h for h in stated_holes if h is not missing], self.qs))
            self.assertFalse(too_few["agrees"])
            self.assertEqual([missing["key"]], too_few["too few"])
            self.assertEqual([], too_few["too many"])
            self.assertIn(missing["key"], too_few["said"])
            closed = rnd.choice(present)
            changed = record.check_reopening(stated, before,
                                             _set([h for h in present if h is not closed] + stated_holes, self.qs))
            self.assertFalse(changed["agrees"])
            self.assertEqual([closed["key"]], changed["closed"])
            reported += 3
        self.assertEqual(300, reported)

    def test_the_ledger_is_append_only_json_lines_and_reads_back(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            ledger = record.Ledger(path)
            hole = self.pool[0]
            n = _fill(ledger, hole, [hole["key"]], random.Random(1), confirm=True)
            ledger.withdraw(n, {"role": "owner", "name": "Dana Levi"}, WHEN)
            again = record.Ledger(path)
            self.assertEqual(ledger.entries, again.entries)
            with open(path, "rb") as f:
                lines = f.read().split(b"\n")
            self.assertEqual(b"", lines[-1])
            self.assertEqual(len(ledger.entries), len(lines) - 1)
            for line, e in zip(lines, ledger.entries):
                self.assertEqual(form.canonical(e), line)

    def test_steps_out_of_order_and_clock_values_are_refused(self):
        ledger = record.Ledger()
        hole = self.pool[0]
        by = {"role": "owner", "what": "person", "name": "Dana Levi", "version": None}
        n = ledger.append(entry="proposed", hole=hole, content={"statement": "s"}, proposed_by=by, when=WHEN)
        with self.assertRaises(record.LedgerError):
            ledger.append(entry="in use", filling=n, hole=hole, when=WHEN)
        with self.assertRaises(record.LedgerError):
            ledger.append(entry="accepted", filling=n, hole=hole, when="today")
        with self.assertRaises(record.LedgerError):
            ledger.withdraw(n, {"role": "owner", "name": "Dana Levi"}, WHEN)

    def test_the_withdrawal_names_who_withdrew_in_its_own_field(self):
        ledger = record.Ledger()
        hole = self.pool[0]
        n = _fill(ledger, hole, [hole["key"]], random.Random(3), confirm=True)
        self.assertEqual("in use", ledger.state(n))
        self.assertEqual(["proposed", "accepted", "confirmed", "in use"], [e["entry"] for e in ledger.entries])
        ledger.withdraw(n, {"role": "owner", "name": "Dana Levi"}, WHEN)
        last = ledger.entries[-1]
        self.assertEqual("withdrawn", last["entry"])
        self.assertEqual({"role": "owner", "name": "Dana Levi"}, last["withdrawn_by"])
        self.assertIsNone(last["confirmed_by"])
        self.assertEqual(list(record.FIELDS), sorted(last, key=list(record.FIELDS).index))
        self.assertTrue(all(e["withdrawn_by"] is None for e in ledger.entries[:-1]))
        with self.assertRaises(record.LedgerError):
            ledger.append(entry="used", filling=n, hole=hole, when=WHEN)

    def test_fillings_of_an_old_fingerprint_are_to_be_carried_over(self):
        ledger = record.Ledger()
        hole = self.pool[0]
        n = _fill(ledger, hole, [hole["key"]], random.Random(2), confirm=False)
        new_in = [dict(p, fingerprint="sha256:" + "f" * 64) for p in hole["in"]]
        self.assertEqual([n], ledger.to_be_carried_over(new_in))
        self.assertEqual([], ledger.to_be_carried_over(hole["in"]))


if __name__ == "__main__":
    unittest.main()
