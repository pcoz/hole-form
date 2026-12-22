"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

An order in time. An order may be invoiced when its goods are picked, an export licence is held and a carrier is
chosen. The goods are wanted picked by a date. The licence is a fact good for 30 days from the day it is true of. The
carrier is a choice between two courses that the rules both allow, wanted by a date, and if nobody chooses by then the
choice lapses and the order goes by road. A small engine reports the holes of the order on each date; the package
says who is asked for what and by when, takes the fillings on three dates, expires the licence when it goes stale so
that its hole opens again, and in a second run records the choice lapsing.

The engine here is a stand-in written for the example: it knows the three rules of the order and nothing else. The
dates are given by the program, because the package does not read the clock.

Run it from the root of the repository: python examples/order_in_time.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from holeform import fill, form, record, views  # noqa: E402

QUESTION = "May the order be invoiced?"
RULES = [{"piece": "order-rules", "number": 1, "text": "An order may be invoiced when its goods are picked, an export "
                                                         "licence is held and a carrier is chosen."},
         {"piece": "order-rules", "number": 2, "text": "An order goes by road or by air."},
         {"piece": "order-rules", "number": 3, "text": "A carrier not chosen by the agreed date is road."}]
PIECE = {"piece": "order-rules", "version": "1", "fingerprint": form.fingerprint(RULES)}
CASE = {"name": "order 1042", "fingerprint": form.fingerprint({"case": "order 1042"})}
OPEN = {"question": QUESTION, "outcome": "not settled", "holds": "still open"}
NO = {"question": QUESTION, "outcome": "no", "holds": "firmly"}
WHEN_IN = {"question": QUESTION, "holds": "firmly"}
BY = "yes, by %s, once the goods are picked and the licence is held"


def fact(thing, place, time):
    return form.finish({
        "form": "hole/1", "kind": "missing fact", "about": [thing], "in": [PIECE], "case": CASE,
        "blocks": [{"question": QUESTION, "stands": "open"}], "for_whom": "holder of the case",
        "owner": "Dana Levi", "position": [place], "thing": thing, "takes": "so or not so",
        "values": ["so", "not so"], "unit": None, "needed_by": [RULES[0]],
        "each_value": [dict(OPEN, value="so"), dict(NO, value="not so")], "may_be_unknown": True,
        "standing_wanted": ["source"], "time": time})


PICKED = fact("the goods are picked", 1, {
    "wanted": {"from": None, "until": "2027-03-05", "at_close": "stays wanted", "if_unfilled": None},
    "true_of": None, "good_for": None})
LICENCE = fact("an export licence is held", 2, {
    "wanted": {"from": None, "until": "2027-03-06", "at_close": "stays wanted", "if_unfilled": None},
    "true_of": {"within": {"from": "2027-02-01", "until": "2027-03-31"}},
    "good_for": {"amount": "30", "unit": "day"}})
CARRIER = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the carrier"], "in": [PIECE], "case": CASE,
    "blocks": [{"question": QUESTION, "stands": "open"}], "for_whom": "decider", "owner": "Dana Levi",
    "position": [3], "matter": "the carrier",
    "between": [
        {"option": "road", "text": "The order goes by road.", "leads_to": [dict(WHEN_IN, outcome=BY % "road")],
         "bears_on": [{"what": "cost", "value": "400"}, {"what": "days on the way", "value": "5"}]},
        {"option": "air", "text": "The order goes by air.", "leads_to": [dict(WHEN_IN, outcome=BY % "air")],
         "bears_on": [{"what": "cost", "value": "1,900"}, {"what": "days on the way", "value": "1"}]}],
    "allowed_by": [RULES[1]], "decider": "Yael Cohen",
    "time": {"wanted": {"from": None, "until": "2027-03-07", "at_close": "lapses",
                        "if_unfilled": [dict(WHEN_IN, outcome=BY % "road", holds="by statement 3")]},
             "true_of": None, "good_for": None}})
HOLES = [PICKED, LICENCE, CARRIER]


class OrderEngine:
    """Knows the rules of the order: each of the three holes is open until a filling in force or a lapse closes it."""

    def __init__(self, ledger):
        self.ledger = ledger

    def closed(self):
        keys = {k for n in self.ledger.standing() for k in self.ledger.closes_of(n)}
        keys |= {e["hole"]["key"] for e in self.ledger.entries if e["entry"] == "lapsed"}
        return keys

    def holes_over(self, piece, questions, case=None):
        holes = [h for h in HOLES if h["key"] not in self.closed()]
        ways = [{"question": QUESTION, "ways": [[h["key"] for h in holes]], "complete": True}] if holes else []
        return form.make_set({"questions": [QUESTION]}, holes, ways, [], [], True, {"name": "order engine", "version": "1"})

    def holes_of(self, answer):
        return self.holes_over(PIECE["piece"], [QUESTION])

    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def clashes(self, hole, inputs, value):
        return None

    def check_statement(self, hole, statement):
        return {"closes": True, "clashes": [], "why": "the choice is one of the courses the rules allow"}

    def check_repair(self, hole, repair):
        return {"resolved": False, "clashes": [], "changes": []}

    def describe(self):
        return {"name": "order engine", "version": "1", "internal_patterns": [], "statement_form": "words"}


SHIPPING = {"role": "holder of the case", "what": "source", "name": "the warehouse system", "version": None}
COMPLIANCE = {"role": "holder of the case", "what": "person", "name": "Avi Ben-David", "version": None}
YAEL = {"role": "decider", "what": "person", "name": "Yael Cohen", "version": None}


def value(hole, by, at=None):
    content = {"value": "so", "source": by["name"]}
    if at:
        content["at"] = at
    return {"form": "proposal/1", "for": hole["key"], "returns": "value", "content": content, "by": by, "cost": None}


def choose(option, by):
    return {"form": "proposal/1", "for": CARRIER["key"], "returns": "choice",
            "content": {"option": option, "why": "the customer asked for the cheaper course"}, "by": by,
            "cost": None}


def asked(engine, on):
    s = engine.holes_over(PIECE["piece"], [QUESTION])
    r = views.readiness(s, on=on)
    print("On %s, %s" % (on, "the order may be invoiced." if r["ready"] else "the order is waiting for:"))
    for d in r["due"]:
        print("  %s, from the %s, by %s (%s)." % (d["hole"], d["to"], d["until"], d["stands"]))
    return s


def offer(desk, engine, proposal, hole, on):
    s = engine.holes_over(PIECE["piece"], [QUESTION])
    life = desk.offer(proposal, hole, [h["key"] for h in s["holes"]], on + "T09:00:00Z", on=on)
    if life.state == "accepted" and not life.needs_confirmation:
        life.use(on + "T09:00:00Z")
    print("  %s: %s." % (words_of(hole), life.state if life.state != "refused" else "refused, " + life.reason))


def words_of(hole):
    return hole["thing"] if hole["kind"] == "missing fact" else hole["matter"]


def first_run():
    print("First run")
    ledger = record.Ledger()
    engine = OrderEngine(ledger)
    desk = fill.Desk(engine, ledger, isolate=False)
    asked(engine, "2027-03-01")
    print()
    print("The decider is told:")
    print("  " + CARRIER["said"]["decider"])
    print()
    offer(desk, engine, value(PICKED, SHIPPING), PICKED, "2027-03-02")
    offer(desk, engine, value(LICENCE, COMPLIANCE, at="2027-03-03"), LICENCE, "2027-03-03")
    offer(desk, engine, choose("road", YAEL), CARRIER, "2027-03-04")
    asked(engine, "2027-03-04")
    print("  The licence is good until %s." % ledger.good_until(4))
    print()
    reopened = ledger.expire("2027-04-03", when="2027-04-03T00:00:00Z")
    print("On 2027-04-03 the licence has gone stale. Holes to reopen: %d." % len(reopened))
    asked(engine, "2027-04-03")
    print()


def second_run():
    print("Second run")
    ledger = record.Ledger()
    engine = OrderEngine(ledger)
    desk = fill.Desk(engine, ledger, isolate=False)
    offer(desk, engine, value(PICKED, SHIPPING), PICKED, "2027-03-02")
    offer(desk, engine, value(LICENCE, COMPLIANCE, at="2027-03-03"), LICENCE, "2027-03-03")
    asked(engine, "2027-03-08")
    offer(desk, engine, choose("air", YAEL), CARRIER, "2027-03-08")
    line = ledger.lapse(CARRIER, "2027-03-08", when="2027-03-08T09:00:00Z")
    print("  The lapse is recorded on line %d of the ledger: %s." % (line, ledger.entries[line - 1]["reason"]))
    said = CARRIER["said"]["decider"]
    print("  The decider had been told: " + said[said.index("If none has come"):])
    asked(engine, "2027-03-08")


if __name__ == "__main__":
    first_run()
    second_run()
