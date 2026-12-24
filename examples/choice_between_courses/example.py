"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A choice between courses: a boiler that may be repaired or replaced. The rules allow both, and the landlord has the
say. README.md in this folder explains the steps.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from holeform import fill, form, record  # noqa: E402

QUESTION = "What happens to the boiler?"
RULE = {"piece": "repairs", "number": 4, "text": "A boiler past ten years is repaired or replaced."}


def course(option, text, cost):
    return {"option": option, "text": text,
            "leads_to": [{"question": QUESTION, "outcome": option, "holds": "always"}],
            "bears_on": [{"what": "cost in pounds", "value": cost}]}


hole = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the boiler"],
    "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint(RULE)}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "decider", "owner": None, "position": [1], "matter": "the boiler",
    "between": [course("repair", "The old boiler is repaired.", "300"),
                course("replace", "A new boiler is fitted.", "2,400")],
    "allowed_by": [RULE], "decider": "Dana Levi",
    "time": {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses",
                        "if_unfilled": [{"question": QUESTION, "outcome": "repair", "holds": "by statement 5"}]},
             "true_of": None, "good_for": None}})


class Engine:
    """Accepts any listed course. A real engine would also look for a clash with what it holds."""

    def check_statement(self, hole, statement):
        return {"closes": True, "clashes": [], "why": "the rules allow it"}

    def describe(self):
        return {"name": "repairs engine", "version": "1", "internal_patterns": [], "statement_form": "words"}


PROGRAM = {"role": "proposer", "what": "model", "name": "a cost program", "version": "1"}
DANA = {"role": "decider", "what": "person", "name": "Dana Levi", "version": None}


def offer(option, by, day):
    ledger = record.Ledger()
    life = fill.Desk(Engine(), ledger, isolate=False).offer(
        {"form": "proposal/1", "for": hole["key"], "returns": "choice",
         "content": {"option": option, "why": "it costs less"}, "by": by, "cost": None},
        hole, [hole["key"]], day + "T09:00:00Z", on=day)
    print("  %s offers %r: %s%s" % (by["name"], option, ledger.entries[-1]["entry"],
                                    ", " + life.reason if life.reason else ""))
    return life


print("1. What the landlord is asked")
print("  " + hole["said"]["decider"])
print("2. A program offers a course")
offer("sell the flat", PROGRAM, "2027-03-01")
life = offer("repair", PROGRAM, "2027-03-01")
print("  waits for the landlord: %s; in force: %s" % (life.needs_confirmation, life.in_force))
life.confirm({"role": "decider", "name": "Dana Levi"}, "2027-03-02T09:00:00Z")
print("  confirmed by the landlord; in force: %s" % life.in_force)
print("3. The landlord chooses in person")
life = offer("replace", DANA, "2027-03-01")
print("  waits for the landlord: %s; in force: %s" % (life.needs_confirmation, life.in_force))
print("4. Nobody chooses")
offer("replace", DANA, "2027-03-06")
ledger = record.Ledger()
ledger.lapse(hole, "2027-03-06", when="2027-03-06T09:00:00Z")
row = hole["time"]["wanted"]["if_unfilled"][0]
print("  the ledger says: %s. Then: %s, %s." % (ledger.entries[0]["entry"], row["outcome"], row["holds"]))
