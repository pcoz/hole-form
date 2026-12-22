"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Proposals in time. Before from a proposal is refused with the reason; within the span it is taken; after until it is
refused where the hole lapses, and taken where it stays wanted, with the record saying it came late. For each form of
true_of a value true of the right time is taken, and one true of another time, or carrying none, is recorded as
"cannot tell". A value already past its good_until is refused. A hole in dates offered without on is refused in a
sentence.
"""
import unittest

import standin
import timeholes as T
from holeform import fill, form, record, times

WHEN = "2027-01-05T10:00:00Z"
D0, D1, D2, D3 = "2027-01-03", "2027-01-04", "2027-01-08", "2027-01-09"
HOLDER = {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}


def value(hole, **extra):
    content = {"value": "so", "source": "the tenant's letter", "firmness": "firm"}
    content.update(extra)
    return {"form": "proposal/1", "for": hole["key"], "returns": "value", "content": content, "by": HOLDER,
            "cost": None}


def offer(hole, proposal, on=None, when=WHEN):
    ledger = record.Ledger()
    desk = fill.Desk(standin.CountingEngine(), ledger, isolate=False)
    life = desk.offer(proposal, hole, [hole["key"]], when, on=on)
    return life, ledger


class Span(unittest.TestCase):

    def setUp(self):
        self.stays = form.finish(T.fact(T.time(T.wanted(D1, D2))))
        self.lapses = form.finish(T.fact(T.time(T.wanted(D1, D2, "lapses", [T.lapse_row()]))))

    def test_before_from_is_refused_with_the_reason(self):
        for h in (self.stays, self.lapses):
            life, ledger = offer(h, value(h), on=D0)
            self.assertEqual("refused", life.state)
            self.assertIn("not yet wanted", life.reason)
            self.assertIn(D1, life.reason)
            self.assertEqual(["proposed", "refused"], [e["entry"] for e in ledger.entries])

    def test_within_the_span_is_taken(self):
        for h in (self.stays, self.lapses):
            for on in (D1, "2027-01-06", D2):
                life, ledger = offer(h, value(h), on=on)
                self.assertEqual("accepted", life.state, life.reason)
                self.assertEqual({"standing": "wanted", "true_of": None, "good_until": None},
                                 ledger.entries[1]["time"])
                self.assertNotIn("late", life.notice)

    def test_after_until_where_the_hole_lapses_is_refused_with_the_reason(self):
        life, _ = offer(self.lapses, value(self.lapses), on=D3)
        self.assertEqual("refused", life.state)
        self.assertIn("lapsed", life.reason)
        self.assertIn(D2, life.reason)

    def test_after_until_where_the_hole_stays_wanted_is_taken_and_the_record_says_late(self):
        life, ledger = offer(self.stays, value(self.stays), on=D3)
        self.assertEqual("accepted", life.state, life.reason)
        self.assertEqual("late", ledger.entries[1]["time"]["standing"])
        self.assertIn("It came late", life.notice)

    def test_a_hole_in_dates_offered_without_on_is_refused_in_a_sentence(self):
        ledger = record.Ledger()
        desk = fill.Desk(standin.CountingEngine(), ledger, isolate=False)
        with self.assertRaises(times.TimeError) as e:
            desk.offer(value(self.stays), self.stays, [self.stays["key"]], WHEN)
        self.assertIn("present date was not given (on)", str(e.exception))
        with self.assertRaises(times.TimeError):
            desk.offer(value(self.stays), self.stays, [self.stays["key"]], WHEN, on="2027-01-05T10:00:00Z")
        self.assertEqual([], ledger.entries)

    def test_a_hole_in_dates_and_times_takes_when(self):
        h = form.finish(T.fact(T.time(T.wanted("2027-01-05T12:00:00+02:00", "2027-01-05T18:00:00+02:00",
                                               "lapses", [T.lapse_row()]))))
        self.assertIn("not yet wanted", offer(h, value(h), when="2027-01-05T09:59:59Z")[0].reason)
        self.assertEqual("accepted", offer(h, value(h), when="2027-01-05T10:00:00Z")[0].state)
        self.assertEqual("accepted", offer(h, value(h), when="2027-01-05T16:00:00Z")[0].state)
        self.assertIn("lapsed", offer(h, value(h), when="2027-01-05T16:00:01Z")[0].reason)

    def test_a_hole_without_time_has_the_entries_it_had(self):
        h = form.finish(T.fact())
        life, ledger = offer(h, value(h))
        self.assertEqual("accepted", life.state)
        self.assertNotIn("time", ledger.entries[1])
        self.assertEqual(sorted(record.FIELDS), sorted(ledger.entries[1]))


class TrueOf(unittest.TestCase):

    def check(self, true_of, right, wrong):
        h = form.finish(T.fact(T.time(true_of=true_of)))
        for extra in right:
            with self.subTest(value=extra):
                life, ledger = offer(h, value(h, **extra), on="2027-02-01")
                self.assertEqual("accepted", life.state, life.reason)
                self.assertEqual(extra, ledger.entries[1]["time"]["true_of"])
        for extra in wrong:
            with self.subTest(value=extra):
                life, ledger = offer(h, value(h, **extra), on="2027-02-01")
                self.assertTrue(life.cannot_tell)
                self.assertEqual("cannot tell", ledger.entries[-1]["entry"])
                self.assertTrue(life.reason)

    def test_at(self):
        self.check({"at": D1}, [{"at": D1}], [{"at": D2}, {}, {"at": "4 January"}, {"at": "2027-01-04T00:00:00Z"},
                                              {"from": D1, "until": D1}])

    def test_within(self):
        self.check({"within": {"from": D1, "until": D2}}, [{"at": D1}, {"at": "2027-01-06"}, {"at": D2}],
                   [{"at": D0}, {"at": D3}, {}])

    def test_throughout(self):
        self.check({"throughout": {"from": D1, "until": D2}},
                   [{"from": D1, "until": D2}, {"from": D0, "until": D3}],
                   [{"from": "2027-01-05", "until": D2}, {"from": D1, "until": "2027-01-07"}, {"at": D1}, {},
                    {"from": D3, "until": D1}])

    def test_at_in_dates_and_times_is_the_same_moment_in_any_offset(self):
        self.check({"at": "2027-01-04T09:00:00Z"}, [{"at": "2027-01-04T09:00:00Z"}, {"at": "2027-01-04T11:00:00+02:00"}],
                   [{"at": "2027-01-04T09:00:01Z"}, {"at": D1}])


class GoodUntil(unittest.TestCase):

    def test_a_value_already_past_its_good_until_is_refused(self):
        h = form.finish(T.fact(T.time(true_of={"within": {"from": "2026-01-01", "until": "2027-12-31"}},
                                      good_for={"amount": "30", "unit": "day"})))
        life, ledger = offer(h, value(h, at="2027-01-01"), on="2027-01-31")
        self.assertEqual("accepted", life.state, life.reason)
        self.assertEqual("2027-01-31", ledger.entries[1]["time"]["good_until"])
        life, _ = offer(h, value(h, at="2027-01-01"), on="2027-02-01")
        self.assertEqual("refused", life.state)
        self.assertIn("good until 2027-01-31, which has passed", life.reason)

    def test_good_for_alone_asks_for_the_time_and_counts_from_it(self):
        h = form.finish(T.fact(T.time(good_for={"amount": "2", "unit": "hour"})))
        life, ledger = offer(h, value(h, at="2027-01-05T09:00:00+01:00"))
        self.assertEqual("accepted", life.state, life.reason)
        self.assertEqual("2027-01-05T11:00:00+01:00", ledger.entries[1]["time"]["good_until"])
        self.assertEqual("refused", offer(h, value(h, at="2027-01-05T07:59:59Z"))[0].state)
        self.assertTrue(offer(h, value(h))[0].cannot_tell)
        self.assertTrue(offer(h, value(h, at="2027-01-05"))[0].cannot_tell)

    def test_a_throughout_value_counts_from_the_end_of_its_span(self):
        h = form.finish(T.fact(T.time(true_of={"throughout": {"from": D1, "until": D2}},
                                      good_for={"amount": "1", "unit": "week"})))
        life, ledger = offer(h, value(h, **{"from": D1, "until": "2027-01-10"}), on="2027-01-12")
        self.assertEqual("accepted", life.state, life.reason)
        self.assertEqual("2027-01-17", ledger.entries[1]["time"]["good_until"])


if __name__ == "__main__":
    unittest.main()
