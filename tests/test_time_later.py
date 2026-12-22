"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Counting forward, against an oracle. For every day of 2023 to 2028 and every amount from 1 to 13 in each unit,
times.later() agrees with an oracle written here by another method: a calendar walked by counting, with no use of the
library's parsing or of the datetime module. A month later is the same day of the following month or that month's
last day; a year later is the same day and month, with 29 February going to 28 February. Named cases are asserted
singly as well, and good_until() is later() from the time a filling is true of.
"""
import random
import unittest

import timeholes as T
from holeform import form, times
from test_time_standing import DAYS, OFFSETS, date, leap, month_length

# A calendar long enough to count 13 years on from the last day of 2028.
CALENDAR = [(y, m, d) for y in range(2023, 2043) for m in range(1, 13) for d in range(1, month_length(y, m) + 1)]
PLACE = {t: i for i, t in enumerate(CALENDAR)}


def oracle_date(t, n, unit):
    y, m, d = t
    if unit == "day":
        return CALENDAR[PLACE[t] + n]
    if unit == "week":
        return CALENDAR[PLACE[t] + 7 * n]
    if unit == "month":
        months = (m - 1) + n
        y, m = y + months // 12, months % 12 + 1
        return y, m, min(d, month_length(y, m))
    y += n
    if m == 2 and d == 29 and not leap(y):
        d = 28
    return y, m, d


def split(text):
    """(day, hour, minute, second, offset) of a date and time, by slicing the text."""
    t = (int(text[0:4]), int(text[5:7]), int(text[8:10]))
    return t, int(text[11:13]), int(text[14:16]), int(text[17:19]), text[19:]


def oracle_moment(text, n, unit):
    t, hh, mm, ss, off = split(text)
    if unit in ("month", "year"):
        y, m, d = oracle_date(t, n, unit)
        return "%04d-%02d-%02dT%02d:%02d:%02d%s" % (y, m, d, hh, mm, ss, off)
    seconds = PLACE[t] * 86400 + hh * 3600 + mm * 60 + ss + n * {"second": 1, "minute": 60, "hour": 3600,
                                                                 "day": 86400, "week": 604800}[unit]
    day, rest = divmod(seconds, 86400)
    return "%sT%02d:%02d:%02d%s" % (date(CALENDAR[day]), rest // 3600, rest % 3600 // 60, rest % 60, off)


class LaterOnDates(unittest.TestCase):

    def test_every_day_every_amount_every_unit(self):
        n = 0
        for t in DAYS:
            text = date(t)
            for unit in times.DATE_UNITS:
                for amount in range(1, 14):
                    want = date(oracle_date(t, amount, unit))
                    got = times.later(text, str(amount), unit)
                    if want != got:
                        self.fail("%s and %d %s: %s, the oracle says %s." % (text, amount, unit, got, want))
                    n += 1
        self.assertEqual(len(DAYS) * 4 * 13, n)

    def test_named_cases(self):
        self.assertEqual("2023-02-28", times.later("2023-01-31", "1", "month"))
        self.assertEqual("2024-02-29", times.later("2024-01-31", "1", "month"))
        self.assertEqual("2023-04-30", times.later("2023-03-31", "1", "month"))
        self.assertEqual("2025-02-28", times.later("2024-02-29", "1", "year"))
        self.assertEqual("2028-02-29", times.later("2024-02-29", "4", "year"))
        self.assertEqual("2024-02-29", times.later("2023-11-30", "3", "month"))
        self.assertEqual("2023-02-28", times.later("2022-11-30", "3", "month"))
        self.assertEqual("2024-01-01", times.later("2023-12-31", "1", "day"))
        self.assertEqual("2024-01-07", times.later("2023-12-31", "1", "week"))

    def test_a_unit_of_the_clock_on_a_date_is_refused(self):
        for unit in ("hour", "minute", "second", "fortnight"):
            with self.assertRaises(times.TimeError):
                times.later("2024-01-01", "1", unit)
        for amount in ("1.5", "-1", "one", 1.0, True):
            with self.assertRaises(times.TimeError):
                times.later("2024-01-01", amount, "day")


class LaterOnDatesAndTimes(unittest.TestCase):

    def test_every_day_with_a_time_and_an_offset(self):
        rnd = random.Random(5757)
        n = 0
        for t in DAYS:
            text = "%sT%02d:%02d:%02d%s" % (date(t), rnd.randrange(24), rnd.randrange(60), rnd.randrange(60),
                                            rnd.choice(OFFSETS))
            for unit in times.TIME_UNITS:
                for amount in range(1, 14):
                    want, got = oracle_moment(text, amount, unit), times.later(text, amount, unit)
                    if want != got:
                        self.fail("%s and %d %s: %s, the oracle says %s." % (text, amount, unit, got, want))
                    n += 1
        self.assertEqual(len(DAYS) * 7 * 13, n)

    def test_named_cases(self):
        # Across a change of day by its offset: the time of day is counted in the instant's own offset.
        self.assertEqual("2024-03-01T01:30:00+02:00", times.later("2024-02-29T23:30:00+02:00", "2", "hour"))
        self.assertEqual("2024-01-01T00:00:00-05:00", times.later("2023-12-31T23:59:59-05:00", "1", "second"))
        self.assertEqual("2024-02-29T22:00:00Z", times.later("2024-01-31T22:00:00Z", "1", "month"))
        self.assertEqual("2025-02-28T08:00:00+14:00", times.later("2024-02-29T08:00:00+14:00", "1", "year"))
        a, b = "2024-02-29T23:30:00-02:00", "2024-03-01T01:30:00Z"     # one moment, two calendar days
        self.assertEqual(0, times.compare(times.later(a, "90", "minute"), times.later(b, "90", "minute")))


class GoodUntil(unittest.TestCase):

    def test_good_until_counts_from_the_time_a_filling_is_true_of(self):
        h = form.finish(T.fact(T.time(true_of={"within": {"from": "2024-01-01", "until": "2024-12-31"}},
                                      good_for={"amount": "30", "unit": "day"})))
        self.assertEqual("2024-03-30", times.good_until(h, "2024-02-29"))
        self.assertIsNone(times.good_until(form.finish(T.fact(T.time(true_of={"at": "2024-01-01"}))),
                                           "2024-01-01"))
        h = form.finish(T.fact(T.time(good_for={"amount": "1", "unit": "month"})))
        self.assertEqual("2024-02-29", times.good_until(h, "2024-01-31"))


if __name__ == "__main__":
    unittest.main()
