"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

What stands meanwhile is outside a hole's key. One hole with no field meanwhile and with every well-formed one has one
key, and the fingerprint of the whole hole differs in every pair. Beside time, the key moves as it moves without the
field.
"""
import unittest

import meanwhileholes as M
import timeholes as T
from holeform import form

FIELDS = [None] + [f for _, f in M.well_formed()] + [
    M.field(what_stands="the deposit scheme holds the deposit"), M.field(kept_by="the deposit scheme")]


class Key(unittest.TestCase):

    def test_one_key_throughout_and_a_fingerprint_for_each(self):
        for kind in form.KINDS:
            holes = [M.hole(kind, f) for f in FIELDS]
            self.assertEqual(1, len({h["key"] for h in holes}), kind)
            self.assertEqual(len(FIELDS), len({form.fingerprint(h) for h in holes}), kind)
            self.assertNotIn("meanwhile", form.identity_of(holes[1]))

    def test_beside_time_the_key_moves_as_it_does_without_the_field(self):
        times_ = [T.time(T.wanted(until="2027-01-08")), T.time(T.wanted(until="2027-01-09")),
                  T.time(T.wanted(until="2027-01-08", at_close="lapses", if_unfilled=[])),
                  T.time(None, {"at": "2027-01-04"}), T.time(None, None, {"amount": "3", "unit": "day"})]
        plain = [M.hole(t=t)["key"] for t in times_]
        self.assertEqual(len(times_), len(set(plain)))
        for f in FIELDS[1:]:
            self.assertEqual(plain, [M.hole(meanwhile=f, t=t)["key"] for t in times_])


if __name__ == "__main__":
    unittest.main()
