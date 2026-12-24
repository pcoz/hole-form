"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

What stands meanwhile: an order that waits for five facts, and what the goods and the money do while each is not known.
README.md in this folder explains the steps.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from holeform import find, form, record, views, words  # noqa: E402

QUESTION = "May the order be sent?"
LICENCE, PAID, PLACE, CARRIER, SIZE = ("an export licence is held", "the order is paid", "the order is urgent",
                                       "a carrier is booked", "the parcel is under two metres")
FACTS = [{"name": n, "takes": "so or not so"} for n in (LICENCE, PAID, PLACE, CARRIER, SIZE)]


def send(facts):
    values = [facts.get(f["name"]) for f in FACTS]
    return "no" if "not so" in values else "yes" if values == ["so"] * 5 else None


def statement(number, text):
    return {"what": "statement", "piece": "dispatch", "number": number, "text": text}


def field(**given):
    """The field, with every member that is not given left empty."""
    return dict({"what_stands": None, "kept_by": None, "ground": None, "stated_in": [], "in_fact": "not known",
                 "instead": None, "bears_on": []}, **given)


MEANWHILE = {
    # A stated rule speaks of this very fact, and the case shows it kept.
    LICENCE: field(what_stands="the goods stay on the shelf", kept_by="the warehouse", ground="stated rule",
                   stated_in=[statement(4, "Without a known licence, goods stay on the shelf.")], in_fact="so",
                   bears_on=[{"what": "storage", "value": "12 pounds a day"}]),
    # A general rule covers this fact as one of a kind, and the case shows otherwise.
    PAID: field(what_stands="the invoice stays open", kept_by="accounts", ground="general rule",
                stated_in=[statement(7, "Papers stay open while anything about their order is not known.")],
                in_fact="not so", instead="the invoice was closed on Monday"),
    # Nobody said that it should be so. The queue does it.
    PLACE: field(what_stands="the order waits behind every other", kept_by="the queue", ground="bare fact",
                 in_fact="so"),
    # The engine looked, and nothing it holds says what stands.
    CARRIER: field(),
    # The engine does not know, and says why.
    SIZE: {"not worked out": "the measuring system does not say where parcels lie"},
}

print("1. Each field is checked by itself")
for name in MEANWHILE:
    print("  %s: %d faults" % (name, len(form.meanwhile_faults(MEANWHILE[name], ["dispatch"]))))
print("  " + form.meanwhile_faults(field(what_stands="the goods wait"), ["dispatch"])[0])

print("2. What the owner of the rules is told")
for name in MEANWHILE:
    print("  %s: %s" % (name, words.meanwhile_said(MEANWHILE[name], True, None, ["dispatch"])))

print("3. On the holes")
holes = find.facts(send, FACTS, QUESTION, piece="dispatch", case="order 1042", meanwhile=MEANWHILE)
plain = find.facts(send, FACTS, QUESTION, piece="dispatch", case="order 1042")
print("  the keys are the same: %s" % ([h["key"] for h in holes["holes"]] == [h["key"] for h in plain["holes"]]))
print("  the developer is told: %s" % words.meanwhile_said(MEANWHILE[LICENCE], False))

print("4. The readiness report")
report = views.readiness(holes)
print("  " + "; ".join("%s %d" % c for c in report["counts"]["meanwhile"].items()))
for row in report["meanwhile"]:
    print("  %s | %s | %s" % (row["hole"].split(": ")[1], row["ground"], row["in_fact"]))

print("5. The ledger")
hole = holes["holes"][0]
ledger = record.Ledger()
filling = ledger.append(entry="proposed", hole=hole, when="2027-03-02T09:00:00Z", content={"value": "so"},
                        proposed_by={"role": "holder of the case", "name": "compliance"})
ledger.append(entry="accepted", filling=filling, hole=hole, when="2027-03-02T09:00:00Z", closes=[hole["key"]],
              accepted_by={"confirmation": "not required"})
print("  when the licence was known: %s" % ledger.entries[-1]["meanwhile"]["what_stands"])
