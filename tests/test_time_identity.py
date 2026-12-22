"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Identity of a hole with time. wanted (apart from if_unfilled) and true_of are identity fields: the same hole with and
without wanted, with two different until, with the two values of at_close, and with two different true_of, has two
keys. good_for and if_unfilled are outside identity: the same hole with two different good_for, or two different
if_unfilled, has one key. A hole with good_for alone has the key of the hole with no time.
"""
import unittest

import support
import timeholes as T
from holeform import form

D1, D2, D3 = "2027-01-04", "2027-01-08", "2027-01-11"


def key(raw):
    return form.finish(raw)["key"]


class Identity(unittest.TestCase):

    def assertDifferent(self, a, b):
        self.assertNotEqual(key(a), key(b))

    def assertSame(self, a, b):
        self.assertEqual(key(a), key(b))

    def test_with_and_without_wanted(self):
        self.assertDifferent(T.fact(), T.fact(T.time(T.wanted(until=D2))))
        self.assertDifferent(T.choice(), T.choice(t=T.time(T.wanted(until=D2))))
        for name in ("computation-two-years.json", "rule-early-departure.json", "clash-within-piece.json"):
            raw = support.raw_hole(name)
            self.assertDifferent(raw, T.with_time(raw, T.time(T.wanted(until=D2))))

    def test_two_different_until(self):
        self.assertDifferent(T.fact(T.time(T.wanted(D1, D2))), T.fact(T.time(T.wanted(D1, D3))))
        self.assertDifferent(T.fact(T.time(T.wanted(until=D2))), T.fact(T.time(T.wanted(D1, D2))))

    def test_the_two_values_of_at_close(self):
        self.assertDifferent(T.fact(T.time(T.wanted(D1, D2, "stays wanted"))),
                             T.fact(T.time(T.wanted(D1, D2, "lapses", [T.lapse_row()]))))

    def test_two_different_true_of(self):
        pairs = [({"at": D1}, {"at": D2}),
                 ({"at": D1}, {"within": {"from": D1, "until": D1}}),
                 ({"within": {"from": D1, "until": D2}}, {"throughout": {"from": D1, "until": D2}}),
                 ({"throughout": {"from": D1, "until": D2}}, {"throughout": {"from": D1, "until": D3}})]
        for a, b in pairs:
            with self.subTest(a=a, b=b):
                self.assertDifferent(T.fact(T.time(true_of=a)), T.fact(T.time(true_of=b)))
        self.assertDifferent(T.fact(), T.fact(T.time(true_of={"at": D1})))

    def test_two_different_good_for(self):
        self.assertSame(T.fact(T.time(T.wanted(until=D2), {"at": D1}, {"amount": "30", "unit": "day"})),
                        T.fact(T.time(T.wanted(until=D2), {"at": D1}, {"amount": "1", "unit": "month"})))
        self.assertSame(T.fact(T.time(T.wanted(until=D2), {"at": D1}, None)),
                        T.fact(T.time(T.wanted(until=D2), {"at": D1}, {"amount": "1", "unit": "year"})))
        self.assertSame(T.fact(), T.fact(T.time(good_for={"amount": "30", "unit": "day"})))

    def test_two_different_if_unfilled(self):
        a = T.fact(T.time(T.wanted(D1, D2, "lapses", [T.lapse_row(outcome="no")])))
        b = T.fact(T.time(T.wanted(D1, D2, "lapses", [T.lapse_row(outcome="yes", holds="for now")])))
        c = T.fact(T.time(T.wanted(D1, D2, "lapses", {"not worked out": "the piece does not say"})))
        self.assertSame(a, b)
        self.assertSame(a, c)

    def test_a_hole_with_no_time_keeps_its_key(self):
        for name in support.HOLE_FILES:
            raw = support.raw_hole(name)
            self.assertEqual(key(raw), form.key_of(raw))
            self.assertNotIn("time", form.identity_of(raw))

    def test_a_choice_is_one_hole_whatever_the_order_of_its_courses(self):
        self.assertSame(T.choice(("bank transfer", "cheque")), T.choice(("cheque", "bank transfer")))
        self.assertDifferent(T.choice(("bank transfer", "cheque")), T.choice(("bank transfer", "cash")))
        self.assertDifferent(T.choice(matter="the way the deposit is paid"), T.choice())


if __name__ == "__main__":
    unittest.main()
