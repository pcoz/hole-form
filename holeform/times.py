"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Time in a hole (specification 1.10). An instant is written in one of two notations: a calendar date, YYYY-MM-DD, or a
date and time with its offset, YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM or -HH:MM. Dates are compared as days and
date-times as moments, and the two notations are never compared with each other.

standing(hole, at) says where a hole stands in time at a present moment, good_until(hole, true_of) says until when a
filling stays good, and later(instant, amount, unit) counts forward. The package does not read the clock. Every
function here that depends on the present moment takes it from the caller.

A fact wanted by a date, with an answer that stays good for 30 days:

>>> hole = {"time": {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses", "if_unfilled": []},
...                  "true_of": None, "good_for": {"amount": "30", "unit": "day"}}}
>>> standing(hole, "2027-03-05"), standing(hole, "2027-03-06")
('wanted', 'lapsed')
>>> good_until(hole, "2027-03-03")
'2027-04-02'
"""
import datetime
import re

DATE = "date"
DATE_TIME = "date-time"
DATE_UNITS = ("day", "week", "month", "year")
TIME_UNITS = DATE_UNITS + ("hour", "minute", "second")
AT_CLOSE = ("stays wanted", "lapses")
STANDINGS = ("not yet wanted", "wanted", "late", "lapsed")
TRUE_OF = ("at", "within", "throughout")
WANTED_FIELDS = ("from", "until", "at_close", "if_unfilled")
TIME_FIELDS = ("wanted", "true_of", "good_for")

_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_DATE_TIME = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(Z|([+-])(\d{2}):(\d{2}))$")
_SECONDS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800}


class TimeError(ValueError):
    """Raised with a sentence that names the fault."""


def notation(instant):
    """The notation of an instant, "date" or "date-time", or None where it is not one.

    >>> notation("2027-03-05"), notation("2027-03-05T17:00:00Z"), notation("5 March")
    ('date', 'date-time', None)
    """
    try:
        return parse(instant)[0]
    except TimeError:
        return None


def parse(instant):
    """(notation, a whole number that orders instants of the notation, the parts). Refuses what is no real instant.

    >>> parse("2027-03-05")[2]
    (2027, 3, 5)
    >>> parse("2027-02-30")
    Traceback (most recent call last):
    ...
    holeform.times.TimeError: The instant 2027-02-30 is not a real date.
    """
    if not isinstance(instant, str):
        raise TimeError("An instant is a string, and %r is not." % (instant,))
    m = _DATE.match(instant)
    if m:
        y, mo, d = (int(x) for x in m.groups())
        try:
            day = datetime.date(y, mo, d)
        except ValueError:
            raise TimeError("The instant %s is not a real date." % instant) from None
        return DATE, day.toordinal(), (y, mo, d)
    m = _DATE_TIME.match(instant)
    if not m:
        raise TimeError("The instant %s is neither a date (YYYY-MM-DD) nor a date and time with its offset "
                        "(YYYY-MM-DDTHH:MM:SS followed by Z, +HH:MM or -HH:MM)." % instant)
    y, mo, d, hh, mi, ss = (int(x) for x in m.groups()[:6])
    try:
        day = datetime.date(y, mo, d)
    except ValueError:
        raise TimeError("The instant %s is not a real date." % instant) from None
    if hh > 23 or mi > 59 or ss > 59:
        raise TimeError("The instant %s is not a real time of day." % instant)
    if m.group(7) == "Z":
        off = 0
    else:
        oh, om = int(m.group(9)), int(m.group(10))
        if oh > 23 or om > 59:
            raise TimeError("The offset of the instant %s is not a real offset." % instant)
        off = (oh * 3600 + om * 60) * (1 if m.group(8) == "+" else -1)
    moment = day.toordinal() * 86400 + hh * 3600 + mi * 60 + ss - off
    return DATE_TIME, moment, (y, mo, d, hh, mi, ss, m.group(7))


def check(instant):
    """The instant's notation; raises TimeError where the instant is not a real date or time.

    >>> check("2027-03-05T17:00:00+02:00")
    'date-time'
    """
    return parse(instant)[0]


def compare(a, b):
    """-1, 0 or 1 as instant a is before, at or after instant b. The two must be in one notation.

    An answer at 15:30 in London comes after a close at 17:00 in Jerusalem:

    >>> compare("2027-03-05T15:30:00Z", "2027-03-05T17:00:00+02:00")
    1
    """
    na, va, _ = parse(a)
    nb, vb, _ = parse(b)
    if na != nb:
        raise TimeError("The instants %s and %s are in two notations, a date and a date with a time, which are not "
                        "compared." % (a, b))
    return (va > vb) - (va < vb)


def _whole(amount):
    if isinstance(amount, bool):
        raise TimeError("The amount %r is not a whole number." % (amount,))
    if isinstance(amount, int):
        n = amount
    elif isinstance(amount, str) and re.match(r"^[0-9]+$", amount):
        n = int(amount)
    else:
        raise TimeError("The amount %r is not a whole number written as a string." % (amount,))
    if n < 0:
        raise TimeError("The amount %r is below zero." % (amount,))
    return n


def _add_months(y, mo, d, months):
    k = y * 12 + (mo - 1) + months
    ny, nm = divmod(k, 12)
    nm += 1
    if not 1 <= ny <= 9999:
        raise TimeError("The instant counted to lies outside the years 1 to 9999.")
    last = (datetime.date(ny + (nm == 12), nm % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return ny, nm, min(d, last)


def later(instant, amount, unit):
    """The instant that amount of the unit later, in the instant's notation and, for a date-time, its offset.

    A month later is the same day of the following month, or that month's last day where it has no such day. A year
    later is the same day and month, with 29 February going to 28 February in a year that has none. A date counts in
    days, weeks, months and years; a date-time also in hours, minutes and seconds.

    >>> later("2027-01-31", "1", "month"), later("2027-03-05T23:30:00Z", "45", "minute")
    ('2027-02-28', '2027-03-06T00:15:00Z')
    """
    kind, _, parts = parse(instant)
    n = _whole(amount)
    units = DATE_UNITS if kind == DATE else TIME_UNITS
    if unit not in units:
        raise TimeError("The unit %r is not one of %s, the units of %s." % (
            unit, ", ".join(units), "a date" if kind == DATE else "a date and time"))
    y, mo, d = parts[:3]
    hh, mi, ss = parts[3:6] if kind == DATE_TIME else (0, 0, 0)
    if unit in ("month", "year"):
        y, mo, d = _add_months(y, mo, d, n * (12 if unit == "year" else 1))
        local = datetime.datetime(y, mo, d, hh, mi, ss)
    else:
        try:
            local = datetime.datetime(y, mo, d, hh, mi, ss) + datetime.timedelta(seconds=n * _SECONDS[unit])
        except OverflowError:
            raise TimeError("The instant counted to lies outside the years 1 to 9999.") from None
    if kind == DATE:
        return "%04d-%02d-%02d" % (local.year, local.month, local.day)
    return "%04d-%02d-%02dT%02d:%02d:%02d%s" % (local.year, local.month, local.day, local.hour, local.minute,
                                                local.second, parts[6])


# --- a hole's time ----------------------------------------------------------------------------------------------

def time_of(hole):
    """The hole's field time, or None."""
    t = hole.get("time") if isinstance(hole, dict) else None
    return t if isinstance(t, dict) else None


def instants_of(time):
    """Every instant a hole's time names, in the order wanted (from, until), then true_of.

    An answer may be asked for at a moment, within a span or throughout one:

    >>> february = {"from": "2027-02-01", "until": "2027-02-28"}
    >>> instants_of({"wanted": None, "true_of": {"at": "2027-02-28"}, "good_for": None})
    ['2027-02-28']
    >>> instants_of({"wanted": None, "true_of": {"within": february}, "good_for": None})
    ['2027-02-01', '2027-02-28']
    >>> instants_of({"wanted": None, "true_of": {"throughout": february}, "good_for": None})
    ['2027-02-01', '2027-02-28']
    """
    out = []
    if not isinstance(time, dict):
        return out
    w = time.get("wanted")
    if isinstance(w, dict):
        out += [w.get(e) for e in ("from", "until") if w.get(e) is not None]
    t = time.get("true_of")
    if isinstance(t, dict):
        for form_ in TRUE_OF:
            if form_ in t:
                v = t[form_]
                out += [v] if form_ == "at" else [v.get(e) for e in ("from", "until") if isinstance(v, dict)
                                                  and v.get(e) is not None]
    return out


def notation_of(hole):
    """The notation of a hole's instants, "date" or "date-time", or None where it names none."""
    for i in instants_of(time_of(hole)):
        n = notation(i)
        if n is not None:
            return n
    return None


def standing(hole, at):
    """Where the hole stands in time at the moment at: "not yet wanted" (before from), "wanted", "late" (after until,
    where the hole stays wanted) or "lapsed" (after until, where it lapses). A hole with no span is "wanted". at is
    in the hole's notation.

    >>> late = {"time": {"wanted": {"from": "2027-03-01", "until": "2027-03-05", "at_close": "stays wanted",
    ...                             "if_unfilled": None}, "true_of": None, "good_for": None}}
    >>> [standing(late, day) for day in ("2027-02-28", "2027-03-01", "2027-03-06")]
    ['not yet wanted', 'wanted', 'late']
    """
    kind = check(at)
    t = time_of(hole)
    w = t.get("wanted") if t else None
    if not isinstance(w, dict):
        return "wanted"
    own = notation_of(hole)
    if own is not None and own != kind:
        raise TimeError("The hole's span is written in %s, and the moment %s is not; the two notations are not "
                        "compared." % ("dates" if own == DATE else "dates and times", at))
    if w.get("from") is not None and compare(at, w["from"]) < 0:
        return "not yet wanted"
    if w.get("until") is not None and compare(at, w["until"]) > 0:
        return "lapsed" if w.get("at_close") == "lapses" else "late"
    return "wanted"


def good_until(hole, true_of):
    """The last instant at which a filling true of the given instant is good, or None where the hole has no
    good_for.

    >>> hole = {"time": {"wanted": None, "true_of": None, "good_for": {"amount": "1", "unit": "month"}}}
    >>> good_until(hole, "2027-01-31")
    '2027-02-28'
    """
    t = time_of(hole)
    g = t.get("good_for") if t else None
    if not isinstance(g, dict):
        return None
    return later(true_of, g["amount"], g["unit"])
