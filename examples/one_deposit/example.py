"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

One deposit, with time, a choice and what stands meanwhile together. A check-out report is wanted by a date. Whether to
claim for the carpet is a choice that only the agent may make. While either is open, the agent holds the deposit.
README.md in this folder explains the steps.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from holeform import fill, form, record, views  # noqa: E402

QUESTION = "How much of the deposit goes back?"
RULES = [{"piece": "deposits", "number": 1, "text": "Damage is shown by the check-out report."},
         {"piece": "deposits", "number": 2, "text": "The agent may claim for a worn carpet or waive the claim."},
         {"piece": "deposits", "number": 3,
          "text": "While the check-out report is missing, the agent holds the deposit."}]
KEPT = {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "stated rule",
        "stated_in": [dict(RULES[2], what="statement")], "in_fact": "so", "instead": None, "bears_on": []}
COMMON = {"form": "hole/1", "in": [{"piece": "deposits", "version": "1", "fingerprint": form.fingerprint(RULES)}],
          "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
          "blocks": [{"question": QUESTION, "stands": "open"}], "owner": "the property manager"}


def wanted(until, at_close="stays wanted", if_unfilled=None):
    return {"wanted": {"from": None, "until": until, "at_close": at_close, "if_unfilled": if_unfilled},
            "true_of": None, "good_for": None}


REPORT = form.finish(dict(
    COMMON, kind="missing fact", about=["the report shows damage"], for_whom="holder of the case", position=[1],
    thing="the report shows damage", takes="so or not so", values=["so", "not so"], unit=None, needed_by=[RULES[0]],
    each_value=[], may_be_unknown=True, standing_wanted=["source"], time=wanted("2027-03-05"), meanwhile=KEPT))
CARPET = form.finish(dict(
    COMMON, kind="choice", about=["the worn carpet"], for_whom="decider", position=[2], matter="the worn carpet",
    between=[{"option": "claim", "text": "The agent claims for the carpet.", "bears_on": [],
              "leads_to": [{"question": QUESTION, "outcome": "all but 80 pounds", "holds": "always"}]},
             {"option": "waive", "text": "The agent waives the claim.", "bears_on": [],
              "leads_to": [{"question": QUESTION, "outcome": "all of it", "holds": "always"}]}],
    allowed_by=[RULES[1]], decider="Noa Levi",
    time=wanted("2027-03-12", "lapses", [{"question": QUESTION, "outcome": "all of it", "holds": "by custom"}]),
    # No statement speaks of the deposit while this choice is open, so what stands is on bare fact.
    meanwhile=dict(KEPT, ground="bare fact", stated_in=[])))


class Engine:
    """The holes still open are those that no filling in force has closed."""

    def __init__(self, ledger):
        self.ledger = ledger

    def open_holes(self):
        closed = {k for n in self.ledger.standing() for k in self.ledger.closes_of(n)}
        holes = [h for h in (CARPET, REPORT) if h["key"] not in closed]
        ways = [{"question": QUESTION, "ways": [[h["key"] for h in holes]], "complete": True}] if holes else []
        return form.make_set({"questions": [QUESTION]}, holes, ways, [], [], True, {"name": "deposits", "version": "1"})

    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def check_statement(self, hole, statement):
        return {"closes": True, "clashes": [], "why": "the rules allow it"}

    def describe(self):
        return {"name": "deposits", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
engine = Engine(ledger)
desk = fill.Desk(engine, ledger, isolate=False)


def show(day):
    report = views.readiness(engine.open_holes(), on=day)
    print("On %s: %s" % (day, "nothing is open" if report["ready"] else "%d open" % len(report["due"])))
    for due in report["due"]:
        print("  wanted by %s from the %s (%s): %s" % (due["until"], due["to"], due["stands"],
                                                      due["hole"].split(": ")[1]))
    for row in report.get("meanwhile", []):
        print("  meanwhile %s, on a ground of %s: %s" % (row["what_stands"], row["ground"], row["hole"].split(": ")[1]))


def offer(hole, returns, content, by, day):
    life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": returns, "content": content, "by": by,
                       "cost": None}, hole, [hole["key"]], day + "T09:00:00Z", on=day)
    print("  %s offers %s: %s%s" % (by["name"], content.get("option") or content.get("value"),
                                    ledger.entries[-1]["entry"], ", " + life.reason if life.reason else ""))
    return life


CLERK = {"role": "holder of the case", "what": "person", "name": "the inventory clerk", "version": None}
PROGRAM = {"role": "proposer", "what": "model", "name": "a program", "version": "1"}

show("2027-03-04")
show("2027-03-06")
offer(REPORT, "value", {"value": "not so", "source": "the check-out report"}, CLERK, "2027-03-08")
print("  what stood until then: %s, %s" % (ledger.entries[-1]["meanwhile"]["what_stands"],
                                           ledger.entries[-1]["meanwhile"]["ground"]))
show("2027-03-08")
offer(CARPET, "choice", {"option": "split the cost", "why": None}, PROGRAM, "2027-03-09")
choice = offer(CARPET, "choice", {"option": "waive", "why": "the carpet was old"}, PROGRAM, "2027-03-09")
show("2027-03-09")
choice.confirm({"role": "decider", "name": "Noa Levi"}, "2027-03-10T09:00:00Z")
print("  Noa Levi confirms")
show("2027-03-10")
