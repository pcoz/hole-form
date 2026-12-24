"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Nothing earlier changes. Every hand fixture, the hand-written sets, generated holes and sets of the four earlier kinds,
their readiness reports and host interfaces, a ledger written through the desk, and the results of find.py have the
bytes and the keys that release 1.6.1 gave them, apart from the name of the release that a ledger entry and a result of
find.py record. The digests release 1.6.1 gave are kept in
fixtures/earlier/bytes-1.6.1.json, and the ledger it wrote in fixtures/earlier/ledger-1.6.1.jsonl (see
emit_earlier.py).
"""
import os
import tempfile
import unittest

import emit_earlier
import support
from holeform import form


class EarlierBytes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.kept = form.parse(emit_earlier.BYTES.read_bytes())
        cls.now = emit_earlier.emit()

    def test_the_same_items_are_made(self):
        self.assertEqual(sorted(self.kept), sorted(self.now))
        self.assertEqual(150, len(self.kept))

    def test_every_hole_and_key_of_the_fixtures_is_as_it_was(self):
        names = [n for n in self.kept if n.startswith(("hole ", "key "))]
        self.assertEqual(2 * len(support.HOLE_FILES), len(names))
        for n in names:
            with self.subTest(item=n):
                self.assertEqual(self.kept[n], self.now[n])

    def test_every_set_and_view_is_as_it_was(self):
        names = [n for n in self.kept if not n.startswith(("hole ", "key ")) and n not in ("ledger", "find")]
        self.assertEqual(3 * len(support.SET_FILES) + 6 * 20, len(names))
        for n in names:
            with self.subTest(item=n):
                self.assertEqual(self.kept[n], self.now[n])

    def test_the_results_of_find_are_as_they_were(self):
        self.assertEqual(self.kept["find"], self.now["find"])

    def test_a_ledger_written_through_the_desk_has_the_bytes_it_had(self):
        with tempfile.TemporaryDirectory(prefix="hole-form-earlier-") as tmp:
            path = os.path.join(tmp, "ledger.jsonl")
            emit_earlier.write_ledger(path)
            with open(path, "rb") as f:
                got = f.read()
        self.assertEqual(emit_earlier.LEDGER.read_bytes(), emit_earlier.as_earlier(got))
        self.assertEqual(self.kept["ledger"], self.now["ledger"])


if __name__ == "__main__":
    unittest.main()
