"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

An intake interview driven by missing facts. A decision function decides whether a landlord may keep part of a
tenancy deposit. The finder reports what is missing. The interview asks the holder of the case for the fact that would
settle the most, takes the answer, and asks again until the question is settled. A search that stops at its limit is
reported and is never read as a settled question. The answers come from a script here,
in place of a person.

Run it from the root of the repository: python examples/intake.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from holeform import find, views  # noqa: E402

QUESTION = "May the landlord keep part of the deposit?"
FACTS = [
    {"name": "the kitchen was damaged", "takes": "so or not so"},
    {"name": "the rent was paid in full", "takes": "so or not so"},
    {"name": "the condition of the garden", "takes": "one of", "values": ["as let", "overgrown", "ruined"]},
    {"name": "the length of the tenancy", "takes": "an amount", "unit": "day",
     "thresholds": [{"comparison": "at least", "amount": "730"}]},
]


def keep_part(facts):
    """The landlord may keep part of the deposit for damage or for unpaid rent. A ruined garden counts as damage.
    After two years or more, an overgrown garden counts as fair wear."""
    damaged = facts.get("the kitchen was damaged")
    paid = facts.get("the rent was paid in full")
    garden = facts.get("the condition of the garden")
    days = facts.get("the length of the tenancy")
    if damaged == "so" or paid == "not so" or garden == "ruined":
        return "yes"
    worn = None                       # an overgrown garden: fair wear after two years, damage before
    if garden == "overgrown" and days is not None:
        worn = int(days) >= 730
        if not worn:
            return "yes"
    if damaged == "not so" and paid == "so" and (garden == "as let" or worn):
        return "no"
    return None


# The answers the holder of the case would give, in place of a person.
TENANT = {"the kitchen was damaged": "not so", "the rent was paid in full": "so",
          "the condition of the garden": "overgrown", "the length of the tenancy": "731"}


if __name__ == "__main__":
    known = {}
    while True:
        holes = find.facts(keep_part, FACTS, QUESTION, known, piece="tenancy-deposit", case="Flat 4, Elm Road")
        if not holes["complete"]:
            # A search that stopped at its limit has not shown that nothing is missing.
            sys.exit(holes["limits"][0]["limit"])
        if not holes["holes"]:
            break
        ranked, _, _ = views.rank(holes)
        hole = ranked[0]
        print("Holes: %d. Asking for %s." % (len(holes["holes"]), hole["thing"]))
        print("  " + hole["said"]["holder of the case"])
        known[hole["thing"]] = TENANT[hole["thing"]]
        print("  The answer: %s." % known[hole["thing"]])
        print()
    print("Settled with %d facts: %s" % (len(known), keep_part(known)))
