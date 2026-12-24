"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Nothing of release 1.7 changes. Every hole, set, view, result of find.py and ledger that emit_time.py makes, with and
without time and with no field meanwhile, has the bytes and the key that release 1.7 gave it, apart from the name of
the release. A hole that release 1.7 wrote is read, is sound, and is written back byte for byte.
"""
import os
import tempfile
import unittest

import emit_time
from holeform import form


class TimeBytes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.kept = form.parse(emit_time.BYTES.read_bytes())
        cls.now = emit_time.emit()

    def test_every_item_is_as_it_was(self):
        self.assertEqual(sorted(self.kept), sorted(self.now))
        self.assertGreater(len(self.kept), 300)
        for n in self.kept:
            with self.subTest(item=n):
                self.assertEqual(self.kept[n], self.now[n])

    def test_a_hole_written_by_1_7_is_read_and_written_back_byte_for_byte(self):
        lines = emit_time.HOLES.read_bytes().split(b"\n")
        self.assertEqual(b"", lines.pop())
        kinds = set()
        for line in lines:
            h = form.parse(line)
            self.assertEqual([], form.validate(h))
            self.assertEqual(line, form.canonical(h))
            self.assertEqual(line, form.canonical(form.finish(h)))
            kinds.add((h["kind"], "time" in h))
        self.assertEqual({(k, t) for k in form.KINDS for t in (True, False)}, kinds)
        self.assertEqual(lines, [form.canonical(h) for _, h in emit_time.holes()])

    def test_a_ledger_has_the_bytes_it_had(self):
        with tempfile.TemporaryDirectory(prefix="hole-form-time-") as tmp:
            path = os.path.join(tmp, "ledger.jsonl")
            emit_time.write_ledger(path)
            with open(path, "rb") as f:
                got = f.read()
        self.assertEqual(emit_time.LEDGER.read_bytes(), emit_time.as_kept(got))


if __name__ == "__main__":
    unittest.main()
