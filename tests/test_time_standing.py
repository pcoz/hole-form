"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Where a hole stands in time, against an oracle. For every day of the years 2023 to 2028 as the present moment, and
spans whose ends are drawn from the same days with a fixed seed, times.standing() agrees with an oracle written here by
another method: days are counted from a fixed day by arithmetic on the year, month and day, with no use of the
library's parsing or comparison, nor of the datetime module. The ends are among the cases: the present moment equal to
from, equal to until, and one day before and one day after each. The same is done for dates and times, with offsets
that put one moment on two calendar days. The years hold two leap years and every length of month.
"""
import random
import unittest

import timeholes as T
from holeform import form, times

YEARS = range(2023, 2029)
OFFSETS = ["Z", "+02:00", "-05:00", "+14:00", "-12:00", "+05:30", "-09:30"]


def leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def month_length(y, m):
    return [31, 29 if leap(y) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]


def day_number(y, m, d):
    """Days from 1 January 2000, by counting."""
    n = 0
    for year in range(2000, y):
        n += 366 if leap(year) else 365
    for month in range(1, m):
        n += month_length(y, month)
    return n + d - 1


def all_days():
    out = []
    for y in YEARS:
        for m in range(1, 13):
            for d in range(1, month_length(y, m) + 1):
                out.append((y, m, d))
    return out


DAYS = all_days()
INDEX = {d: i for i, d in enumerate(DAYS)}


def date(t):
    return "%04d-%02d-%02d" % t


def neighbour(t, step):
    """The day step days from t, by walking the calendar."""
    y, m, d = t
    for _ in range(abs(step)):
        if step > 0:
            d += 1
            if d > month_length(y, m):
                d, m = 1, m + 1
                if m == 13:
                    m, y = 1, y + 1
        else:
            d -= 1
            if d == 0:
                m -= 1
                if m == 0:
                    m, y = 12, y - 1
                d = month_length(y, m)
    return y, m, d


def oracle(at, frm, until, at_close):
    """Standing by numbers: at, frm and until are whole numbers on one scale (frm or until may be None)."""
    if frm is not None and at < frm:
        return "not yet wanted"
    if until is not None and at > until:
        return "lapsed" if at_close == "lapses" else "late"
    return "wanted"


def hole_with(frm, until, at_close):
    rows = [T.lapse_row()] if at_close == "lapses" else None
    return form.finish(T.fact(T.time(T.wanted(frm, until, at_close, rows))))


def date_spans(rnd, n):
    out = []
    for _ in range(n):
        a, b = sorted(rnd.sample(range(len(DAYS)), 2))
        if rnd.random() < 0.1:
            b = a
        shape = rnd.choice(["both", "both", "from", "until"])
        frm = DAYS[a] if shape in ("both", "from") else None
        until = DAYS[b] if shape in ("both", "until") else None
        close = "lapses" if until is not None and rnd.random() < 0.5 else "stays wanted"
        out.append((frm, until, close))
    return out


class DateStanding(unittest.TestCase):

    def test_the_oracle_counts_days_as_the_calendar_does(self):
        self.assertEqual(366 + 365 * 3 + 366 + 365, len(DAYS))
        self.assertEqual(list(range(day_number(*DAYS[0]), day_number(*DAYS[0]) + len(DAYS))),
                         [day_number(*t) for t in DAYS])
        self.assertIn((2024, 2, 29), INDEX)
        self.assertIn((2028, 2, 29), INDEX)
        self.assertEqual({28, 29, 30, 31}, {month_length(y, m) for y in YEARS for m in range(1, 13)})

    def test_every_day_against_spans_drawn_with_a_fixed_seed(self):
        rnd = random.Random(5656)
        spans = date_spans(rnd, 24)
        checked = 0
        for frm, until, close in spans:
            h = hole_with(date(frm) if frm else None, date(until) if until else None, close)
            nf = day_number(*frm) if frm else None
            nu = day_number(*until) if until else None
            for t in DAYS:
                want = oracle(day_number(*t), nf, nu, close)
                got = times.standing(h, date(t))
                if want != got:
                    self.fail("At %s with the span %s to %s (%s): %s, the oracle says %s." % (
                        date(t), frm, until, close, got, want))
                checked += 1
        self.assertEqual(24 * len(DAYS), checked)

    def test_the_ends_and_the_days_beside_them(self):
        rnd = random.Random(5657)
        n = 0
        for frm, until, close in date_spans(rnd, 400):
            h = hole_with(date(frm) if frm else None, date(until) if until else None, close)
            nf = day_number(*frm) if frm else None
            nu = day_number(*until) if until else None
            for end in (frm, until):
                if end is None:
                    continue
                for step in (-1, 0, 1):
                    t = neighbour(end, step)
                    with self.subTest(at=t, span=(frm, until, close)):
                        self.assertEqual(oracle(day_number(*t), nf, nu, close), times.standing(h, date(t)))
                    n += 1
        self.assertGreater(n, 1200)

    def test_named_ends(self):
        h = hole_with("2024-02-28", "2024-03-01", "lapses")
        self.assertEqual("not yet wanted", times.standing(h, "2024-02-27"))
        self.assertEqual("wanted", times.standing(h, "2024-02-28"))
        self.assertEqual("wanted", times.standing(h, "2024-02-29"))
        self.assertEqual("wanted", times.standing(h, "2024-03-01"))
        self.assertEqual("lapsed", times.standing(h, "2024-03-02"))
        h = hole_with(None, "2023-12-31", "stays wanted")
        self.assertEqual("wanted", times.standing(h, "2023-01-01"))
        self.assertEqual("late", times.standing(h, "2024-01-01"))
        self.assertEqual("wanted", times.standing(form.finish(T.fact()), "2024-01-01"))
        self.assertEqual("wanted", times.standing(form.finish(T.fact(T.time(true_of={"at": "2024-01-01"}))),
                                                  "2030-01-01"))

    def test_a_moment_in_another_notation_is_refused_in_a_sentence(self):
        h = hole_with("2024-02-28", "2024-03-01", "lapses")
        with self.assertRaises(times.TimeError) as e:
            times.standing(h, "2024-02-28T10:00:00Z")
        self.assertIn("not compared", str(e.exception))
        with self.assertRaises(times.TimeError):
            times.standing(h, "2024-02-30")


def moment(t, hh, mm, ss, off):
    """(the instant as written, seconds on one scale) for a day t, a time of day and an offset."""
    text = "%sT%02d:%02d:%02d%s" % (date(t), hh, mm, ss, off)
    shift = 0
    if off != "Z":
        sign = 1 if off[0] == "+" else -1
        shift = sign * (int(off[1:3]) * 3600 + int(off[4:6]) * 60)
    return text, day_number(*t) * 86400 + hh * 3600 + mm * 60 + ss - shift


def rewrite(seconds, off):
    """The same moment written with another offset, by arithmetic on the scale and the calendar."""
    shift = 0
    if off != "Z":
        sign = 1 if off[0] == "+" else -1
        shift = sign * (int(off[1:3]) * 3600 + int(off[4:6]) * 60)
    local = seconds + shift
    day, rest = divmod(local, 86400)
    t = DAYS[day - day_number(*DAYS[0])]
    return "%sT%02d:%02d:%02d%s" % (date(t), rest // 3600, rest % 3600 // 60, rest % 60, off)


class DateTimeStanding(unittest.TestCase):

    def test_every_day_with_a_time_and_an_offset_against_spans(self):
        rnd = random.Random(5658)
        spans = []
        for _ in range(12):
            a, b = sorted(rnd.sample(range(5, len(DAYS) - 5), 2))
            f = moment(DAYS[a], rnd.randrange(24), rnd.randrange(60), rnd.randrange(60), rnd.choice(OFFSETS))
            u = moment(DAYS[b], rnd.randrange(24), rnd.randrange(60), rnd.randrange(60), rnd.choice(OFFSETS))
            spans.append((f, u, rnd.choice(["lapses", "stays wanted"])))
        n = 0
        for (ft, fs), (ut, us), close in spans:
            h = hole_with(ft, ut, close)
            for t in DAYS[5:-5]:
                text, s = moment(t, rnd.randrange(24), rnd.randrange(60), rnd.randrange(60), rnd.choice(OFFSETS))
                want, got = oracle(s, fs, us, close), times.standing(h, text)
                if want != got:
                    self.fail("At %s with the span %s to %s: %s, the oracle says %s." % (text, ft, ut, got, want))
                n += 1
        self.assertEqual(12 * (len(DAYS) - 10), n)

    def test_the_ends_written_with_offsets_that_put_them_on_another_day(self):
        rnd = random.Random(5659)
        n = 0
        for _ in range(300):
            a, b = sorted(rnd.sample(range(5, len(DAYS) - 5), 2))
            ft, fs = moment(DAYS[a], rnd.randrange(24), rnd.randrange(60), rnd.randrange(60), rnd.choice(OFFSETS))
            ut, us = moment(DAYS[b], rnd.randrange(24), rnd.randrange(60), rnd.randrange(60), rnd.choice(OFFSETS))
            close = rnd.choice(["lapses", "stays wanted"])
            h = hole_with(ft, ut, close)
            for end in (fs, us):
                for step in (-86400, -1, 0, 1, 86400):
                    for off in ("+14:00", "-12:00", "Z"):
                        at = rewrite(end + step, off)
                        self.assertEqual(oracle(end + step, fs, us, close), times.standing(h, at), at)
                        n += 1
        self.assertEqual(300 * 2 * 5 * 3, n)

    def test_one_moment_on_two_calendar_days(self):
        h = hole_with("2024-02-29T23:30:00-02:00", "2024-03-01T12:00:00Z", "lapses")
        self.assertEqual("wanted", times.standing(h, "2024-03-01T01:30:00Z"))
        self.assertEqual("not yet wanted", times.standing(h, "2024-03-01T01:29:59Z"))
        self.assertEqual("wanted", times.standing(h, "2024-03-01T23:59:59+12:00"))
        self.assertEqual("lapsed", times.standing(h, "2024-03-01T12:00:01Z"))
        self.assertEqual("lapsed", times.standing(h, "2024-03-01T02:00:01-10:00"))


if __name__ == "__main__":
    unittest.main()
