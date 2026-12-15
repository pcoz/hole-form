"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A rule set checked for conflicts. The rules of a leave policy and the particulars of one leave request are checked
for statements that cannot stand together. The consistency function tries every way the matters of the request could
fall: whether it is for December, whether a manager approved it, how many days it covers and whether leave is
granted. A set of statements stands when at least one way satisfies all of them. The finder reports each smallest set
that cannot stand together as a clash, and lists one repair for each member.

Run it from the root of the repository: python examples/rule_conflicts.py
"""
import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from holeform import find  # noqa: E402

POLICY = "leave-policy"
STATEMENTS = [
    {"what": "statement", "piece": POLICY, "number": 1, "text": "Leave in December is refused.", "owner": "Dana Levi"},
    {"what": "statement", "piece": POLICY, "number": 2, "text": "Leave that a manager approved is granted.",
     "owner": "Dana Levi"},
    {"what": "statement", "piece": POLICY, "number": 3, "text": "Leave of more than five days needs a manager's "
                                                                "approval.", "owner": "Dana Levi"},
    {"what": "particular", "text": "The request is for December.", "source": "the request form"},
    {"what": "particular", "text": "The manager approved the request.", "source": "the approval email"},
    {"what": "particular", "text": "The request covers six days.", "source": "the request form"},
    {"what": "report", "text": "The request covers two days.", "source": "the team calendar"},
]

# The meaning of each statement, as a test on one way the matters could fall.
MEANS = {
    "Leave in December is refused.": lambda w: not w["december"] or not w["granted"],
    "Leave that a manager approved is granted.": lambda w: not w["approved"] or w["granted"],
    "Leave of more than five days needs a manager's approval.": lambda w: w["days"] <= 5 or not w["granted"]
                                                                          or w["approved"],
    "The request is for December.": lambda w: w["december"],
    "The manager approved the request.": lambda w: w["approved"],
    "The request covers six days.": lambda w: w["days"] == 6,
    "The request covers two days.": lambda w: w["days"] == 2,
}
WAYS = [dict(zip(("december", "approved", "granted", "days"), v))
        for v in itertools.product([True, False], [True, False], [True, False], [2, 6])]


def consistent(subset):
    return any(all(MEANS[s["text"]](w) for s in subset) for w in WAYS)


def show(hole_set):
    for h in hole_set["holes"]:
        print("A clash %s, put to the %s." % (h["where"], h["for_whom"]))
        print("  " + h["said"][h["for_whom"]])


if __name__ == "__main__":
    found = find.clashes(consistent, STATEMENTS, piece=POLICY)
    print("Clashes: %d." % len(found["holes"]))
    show(found)
    print()
    rest = [s for s in STATEMENTS if s["text"] != "Leave in December is refused."]
    print("The owner withdraws statement 1. Clashes left: %d." % len(find.clashes(consistent, rest,
                                                                                 piece=POLICY)["holes"]))
