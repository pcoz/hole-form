"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Time in a hole: an offer of insurance cover that waits for four facts, each with a time of its own. README.md in this
folder explains the steps.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from holeform import fill, find, record, times, views  # noqa: E402

QUESTION = "Does the cover begin?"
REPORT, FORM, LIVED, VACANT = ("the medical report is clear", "the form is signed",
                               "the applicant lived at the address", "the house stood empty")
FACTS = [{"name": n, "takes": "so or not so"} for n in (REPORT, FORM, LIVED, VACANT)]


def cover(facts):
    """The offer's rule. The cover begins when the first three are so and the house did not stand empty."""
    values = [facts.get(n) for n in (REPORT, FORM, LIVED)]
    if "not so" in values or facts.get(VACANT) == "so":
        return "no"
    return "yes" if values == ["so"] * 3 and facts.get(VACANT) == "not so" else None


def span(until, at_close="stays wanted", if_unfilled=None, start=None):
    return {"from": start, "until": until, "at_close": at_close, "if_unfilled": if_unfilled}


NO_COVER = [{"question": QUESTION, "outcome": "no", "holds": "by the offer's terms"}]
TIME = {
    # Wanted from 1 to 5 March, or the offer lapses. True of some day in the span, and good for 30 days.
    REPORT: {"wanted": span("2027-03-05", "lapses", NO_COVER, start="2027-03-01"),
             "true_of": {"within": {"from": "2027-03-01", "until": "2027-03-05"}},
             "good_for": {"amount": "30", "unit": "day"}},
    # Wanted by 3 March. If it does not come it is late, and still wanted.
    FORM: {"wanted": span("2027-03-03"), "true_of": None, "good_for": None},
    # About one day, and about every day of a month.
    LIVED: {"wanted": None, "true_of": {"at": "2027-01-01"}, "good_for": None},
    VACANT: {"wanted": None, "true_of": {"throughout": {"from": "2027-02-01", "until": "2027-02-28"}},
             "good_for": None},
}
HOLES = find.facts(cover, FACTS, QUESTION, piece="cover rules", case="offer 12", time=TIME)
BY_NAME = {h["thing"]: h for h in HOLES["holes"]}


class Engine:
    """Accepts any value the format allows. The rule above decides what follows from it."""

    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "cover engine", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
desk = fill.Desk(Engine(), ledger, isolate=False)


def offer(name, value, day, **true_of):
    """Offer a value on a day, and say what became of it."""
    hole = BY_NAME[name]
    content = dict({"value": value, "source": "the file"}, **true_of)
    life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "value", "content": content,
                       "by": {"role": "holder of the case", "what": "source", "name": "the file", "version": None},
                       "cost": None}, hole, [hole["key"]], day + "T09:00:00Z", on=day)
    print("  %s, %s: %s" % (day, name, life.state if life.state == "accepted" else "%s, %s" % (
        life.state, life.reason)))
    return life


print("1. Where each fact stands")
for day in ("2027-02-28", "2027-03-04", "2027-03-06"):
    print("  %s: the report is %s, the form is %s" % (
        day, times.standing(BY_NAME[REPORT], day), times.standing(BY_NAME[FORM], day)))

print("2. What is due on 4 March")
for row in views.readiness(HOLES, on="2027-03-04")["due"]:
    print("  by %s: %s (%s)" % (row["until"], row["hole"].split(": ")[1], row["stands"]))

print("3. The day a value is true of")
offer(LIVED, "so", "2027-03-02", at="2027-02-01")
offer(LIVED, "so", "2027-03-02", at="2027-01-01")
offer(VACANT, "not so", "2027-03-02", **{"from": "2027-02-10", "until": "2027-02-28"})
offer(VACANT, "not so", "2027-03-02", **{"from": "2027-01-15", "until": "2027-03-01"})

print("4. A report that goes stale")
report = offer(REPORT, "so", "2027-03-04", at="2027-03-04")
print("  good until %s, which is times.later(...): %s" % (
    ledger.good_until(report.filling), times.later("2027-03-04", "30", "day")))
for day in ("2027-04-03", "2027-04-04"):
    print("  expired on %s: %d to reopen" % (day, len(ledger.expire(day, when=day + "T09:00:00Z"))))

print("5. An offer that lapses")
other = record.Ledger()
desk = fill.Desk(Engine(), other, isolate=False)
offer(REPORT, "so", "2027-03-06", at="2027-03-05")
for attempt in (1, 2):
    print("  recorded in the ledger, call %d: %s" % (
        attempt, other.lapse(BY_NAME[REPORT], "2027-03-06", when="2027-03-06T09:00:00Z")))

print("6. Instants")
print("  notation: %s and %s" % (times.check("2027-03-05"), times.check("2027-03-05T17:00:00+02:00")))
print("  15:30 in London against 17:00 in Jerusalem: %d" % times.compare("2027-03-05T15:30:00Z",
                                                                        "2027-03-05T17:00:00+02:00"))
print("  the parts of a date: %s" % (times.parse("2027-03-05")[2],))
