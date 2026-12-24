"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

What stands while a matter is open. A letting agency asks whether a deduction can be made from a deposit, and the
check-out report has not arrived. In four flats the same fact is missing. What differs is what stands while it is:
nothing held says, or the agent holds the deposit on bare fact, or a statement of the agency says that the agent is to
hold it, or a statement says so and the account shows the landlord holding the money. In a fifth case a pump goes on
running while its level cannot be read, and the hole lapses.

The program prints who is told what, and what the ledger keeps when the pump's hole lapses. The holes are written out
here by hand. In use an engine reports them, and says what stands from what it holds.

Run it from the root of the repository: python examples/deposit_meanwhile.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from holeform import form, record  # noqa: E402

RULES = [{"piece": "deposits", "number": 1, "text": "Wear after a long tenancy is fair wear and tear."},
         {"piece": "deposits", "number": 2, "text": "A deduction is made only for damage the check-out report shows."}]
KEEPS = {"piece": "deposits", "number": 3,
         "text": "While the check-out report is missing, the agent holds the deposit."}
PUMP = {"piece": "pump rules", "number": 1, "text": "The pump runs while the water is below the top mark."}


def piece(name, version, statements):
    return {"piece": name, "version": version, "fingerprint": form.fingerprint(statements)}


def missing_fact(thing, question, rules, needed_by, case, yes, no, **optional):
    """A finished hole for a fact that is so or not so and that one question needs."""
    return form.finish(dict({
        "form": "hole/1", "kind": "missing fact", "about": [thing], "in": [rules],
        "case": {"name": case, "fingerprint": form.fingerprint(case)},
        "blocks": [{"question": question, "stands": "open"}], "for_whom": "holder of the case", "owner": None,
        "position": [1], "thing": thing, "takes": "so or not so", "values": ["so", "not so"], "unit": None,
        "needed_by": [needed_by], "each_value": [
            {"value": "so", "question": question, "outcome": yes, "holds": "always"},
            {"value": "not so", "question": question, "outcome": no, "holds": "always"}],
        "may_be_unknown": True, "standing_wanted": ["source"]}, **optional))


def flat(name, rules, **meanwhile):
    return missing_fact("the check-out report shows damage", "Can a deduction be made from the deposit?", rules,
                        RULES[1], name, "yes", "no", **meanwhile)


NOTHING_HELD = {"what_stands": None, "kept_by": None, "ground": None, "stated_in": [], "in_fact": "not known",
                "instead": None, "bears_on": []}
ON_BARE_FACT = {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "bare fact",
                "stated_in": [], "in_fact": "so", "instead": None, "bears_on": []}
BY_A_RULE = dict(ON_BARE_FACT, ground="stated rule", stated_in=[dict(KEEPS, what="statement")])
DEPARTED_FROM = dict(BY_A_RULE, in_fact="not so", instead="the landlord holds the deposit")

SILENT = piece("deposits", "1", RULES)             # the agency's statements, with nothing on who holds meanwhile
WRITTEN = piece("deposits", "2", RULES + [KEEPS])  # the same, once the manager has written the rule down
FLATS = [flat("flat 8", SILENT, meanwhile=NOTHING_HELD), flat("flat 9", SILENT, meanwhile=ON_BARE_FACT),
         flat("flat 10", WRITTEN, meanwhile=BY_A_RULE), flat("flat 11", WRITTEN, meanwhile=DEPARTED_FROM)]


def told(hole, who):
    """What the addressee is told of what stands: the end of the paragraph."""
    said = hole["said"][who]
    return said[max(said.rfind("While this is open,"), said.rfind("Nothing held says")):]


for hole in FLATS:
    print("In %s" % hole["case"]["name"])
    print("  the owner of the rules is told: " + told(hole, "owner"))
    print("  the developer is told: " + told(hole, "developer"))
print("The hole of flat 9 has the key it has with nothing said of what stands: %s." %
      (FLATS[1]["key"] == flat("flat 9", SILENT)["key"]))
print()

NO = [{"question": "May the pump run?", "outcome": "no", "holds": "always"}]
RUNNING = {"what_stands": "the pump is running", "kept_by": "the pump controller", "ground": "bare fact",
           "stated_in": [], "in_fact": "so", "instead": None,
           "bears_on": [{"what": "the tank", "value": "full in about 40 minutes at the present rate"}]}
pump = missing_fact(
    "the water is below the top mark", "May the pump run?", piece("pump rules", "1", [PUMP]), PUMP, "tank 2", "yes",
    "no", meanwhile=RUNNING, time={
        "wanted": {"from": None, "until": "2027-03-03T14:40:00Z", "at_close": "lapses", "if_unfilled": NO},
        "true_of": None, "good_for": None})
print("At the pump, the holder of the case is told:")
print("  " + pump["said"]["holder of the case"])
print()
ledger = record.Ledger()
ledger.lapse(pump, "2027-03-03T14:41:00Z")
entry = ledger.entries[0]
print("The ledger records at %s: %s, %s." % (entry["when"], entry["entry"], entry["reason"]))
print("What stood until then: %s, on %s." % (entry["meanwhile"]["what_stands"], entry["meanwhile"]["ground"]))
