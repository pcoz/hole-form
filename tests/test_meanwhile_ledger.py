"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The ledger keeps what stood. The accepted and the lapsed entry of a hole with the field meanwhile carry a copy of it as
it stood, and no other entry does. An entry of a hole without it has the fields it had. A ledger written by release 1.7
reads, and entries added to it leave its earlier lines byte for byte. The same calls give the same bytes twice.
"""
import os
import shutil
import tempfile
import unittest

import emit_time
import meanwhileholes as M
import standin
import timeholes as T
from holeform import fill, form, record

WHEN, LATER = "2027-01-05T10:00:00Z", "2027-02-04T10:00:00Z"
HOLDER = {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}
OWNER = {"role": "owner", "name": "Dana Levi"}
LAPSES = T.time(T.wanted(until="2027-01-08", at_close="lapses", if_unfilled=[]))


def write(ledger, meanwhile):
    """A filling accepted, used and withdrawn, one refused, and a lapse, each of a hole with the field given."""
    desk = fill.Desk(standin.CountingEngine(), ledger, isolate=False)
    h = M.hole(meanwhile=meanwhile)
    for content in ({"value": "so", "source": "a letter", "firmness": "firm"}, {"value": "so"}):
        life = desk.offer({"form": "proposal/1", "for": h["key"], "returns": "value", "content": content, "by": HOLDER,
                           "cost": None}, h, [h["key"]], WHEN)
        if life.state == "accepted":
            life.use(WHEN)
            life.withdraw(OWNER, LATER)
    ledger.lapse(M.hole("choice", meanwhile, LAPSES), "2027-01-09", when=LATER)


class Copies(unittest.TestCase):

    def test_the_accepted_and_the_lapsed_entries_carry_a_copy_and_no_other_does(self):
        for name, f in M.well_formed():
            ledger = record.Ledger()
            write(ledger, f)
            self.assertEqual(["proposed", "accepted", "in use", "withdrawn", "proposed", "refused", "lapsed"],
                             [e["entry"] for e in ledger.entries])
            for e in ledger.entries:
                with self.subTest(example=name, entry=e["entry"]):
                    if e["entry"] in ("accepted", "lapsed"):
                        self.assertEqual(f, e["meanwhile"])
                    else:
                        self.assertNotIn("meanwhile", e)

    def test_the_copy_is_of_the_field_as_it_stood(self):
        h = M.hole(meanwhile=M.field())
        ledger = record.Ledger()
        n = ledger.append(entry="proposed", hole=h, when=WHEN, content={}, proposed_by=HOLDER)
        ledger.append(entry="accepted", filling=n, hole=h, when=WHEN, accepted_by={"confirmation": "not required"})
        h["meanwhile"]["stated_in"].clear()
        self.assertEqual(M.field(), ledger.entries[1]["meanwhile"])

    def test_an_entry_of_a_hole_without_the_field_has_the_fields_it_had(self):
        ledger = record.Ledger()
        write(ledger, None)
        for e in ledger.entries:
            self.assertEqual(set(record.FIELDS) | ({"time"} if e["entry"] == "lapsed" else set()), set(e))


class Files(unittest.TestCase):

    def test_a_ledger_written_by_1_7_reads_and_is_extended_with_its_lines_kept(self):
        kept = emit_time.LEDGER.read_bytes()
        with tempfile.TemporaryDirectory(prefix="hole-form-meanwhile-") as tmp:
            path = os.path.join(tmp, "ledger.jsonl")
            shutil.copy(str(emit_time.LEDGER), path)
            ledger = record.Ledger(path)
            n, standing = len(ledger.entries), ledger.standing()
            self.assertEqual({"accepted", "expired", "lapsed"},
                             {"accepted", "expired", "lapsed"} & {e["entry"] for e in ledger.entries})
            write(ledger, M.bare())
            self.assertEqual(standing, ledger.standing())
            with open(path, "rb") as f:
                now = f.read()
            self.assertTrue(now.startswith(kept))
            again = record.Ledger(path).entries
            self.assertEqual(n + 7, len(again))
            self.assertEqual([M.bare()] * 2, [e["meanwhile"] for e in again if "meanwhile" in e])

    def test_the_same_calls_give_the_same_bytes_twice(self):
        out = []
        with tempfile.TemporaryDirectory(prefix="hole-form-meanwhile-") as tmp:
            for i in range(2):
                path = os.path.join(tmp, "ledger-%d.jsonl" % i)
                write(record.Ledger(path), M.field(in_fact="not so", instead=M.INSTEAD))
                with open(path, "rb") as f:
                    out.append(f.read())
        self.assertEqual(out[0], out[1])
        self.assertEqual(2, out[0].count(b'"meanwhile":'))
        for line in out[0].splitlines():
            self.assertEqual(line, form.canonical(form.parse(line)))


if __name__ == "__main__":
    unittest.main()
