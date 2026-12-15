"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Boundaries of a delivery charge. A shop charges for delivery by zone, and delivers free once the order total, less any
voucher, reaches 50.00 near and 100.00 far. Members also get 10 per cent off the total after the voucher, and the free
delivery is judged on what they pay.

The program finds where the charge changes along the order total when the amount that decides it is worked out from
three inputs, maps the boundaries of the charge in five states, stores the cases of the map, and runs them against a
second version of the function in which "at least 50.00" was written as "more than 50.00". The stored cases name the
case that the second version answers differently, and cases.differences finds the same.

Run it from the root of the repository: python examples/boundaries.py
"""
import pathlib
import sys
from decimal import Decimal

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from holeform import cases  # noqa: E402

QUESTION = "What is the delivery charge?"
FACTS = [
    {"name": "the delivery zone", "takes": "one of", "values": ["near", "far"]},
    {"name": "the customer is a member", "takes": "so or not so"},
    {"name": "the order total", "takes": "an amount", "unit": "euro", "range": ["0.00", "200.00"], "step": "0.01"},
    {"name": "the voucher", "takes": "an amount", "unit": "euro", "range": ["0.00", "40.00"], "step": "0.01"},
]


def paid(inputs):
    """What the customer pays: the order total less the voucher, less 10 per cent for a member."""
    after = Decimal(inputs["the order total"]) - Decimal(inputs["the voucher"])
    return after * Decimal("0.9") if inputs["the member discount"] == "1" else after


def charge(facts, free_from_more_than=False):
    """The delivery charge. The zone and the order total are needed. No voucher counts as 0.00, and a customer not
    stated to be a member is charged as one who is not."""
    zone, total = facts.get("the delivery zone"), facts.get("the order total")
    if zone is None or total is None:
        return None
    amount = paid({"the order total": total, "the voucher": facts.get("the voucher", "0.00"),
                   "the member discount": "1" if facts.get("the customer is a member") == "so" else "0"})
    limit = Decimal("50.00") if zone == "near" else Decimal("100.00")
    free = amount > limit if free_from_more_than else amount >= limit
    return "free" if free else ("4.95" if zone == "near" else "9.95")


def charge_recoded(facts):
    return charge(facts, free_from_more_than=True)


# 1. A boundary on a worked-out amount: what a member pays, against the threshold of 50.00.
r = cases.derived_cases(paid, ["the order total", "the voucher", "the member discount"],
                        [{"comparison": "at least", "amount": "50.00"}], "the order total",
                        {"the voucher": "5.00", "the member discount": "1"}, "0.00", "200.00", "0.01")
for c in r["thresholds"][0]["cases"]:
    print("%s: %s" % (c["side"], c["name"]))
print(r["thresholds"][0]["said"])
print("Calls of the quantity: %d" % r["calls"])
print()

# 2. The boundaries of the charge in five states.
STATES = [{"the delivery zone": "near"}, {"the delivery zone": "far"},
          {"the delivery zone": "near", "the customer is a member": "so"},
          {"the delivery zone": "near", "the voucher": "10.00"},
          {"the delivery zone": "near", "the order total": "62.40"}]
m = cases.boundary_map(charge, FACTS, QUESTION, STATES)
print(cases.map_text(m))
print()

# 3. The cases of the map, stored as JSON and run again.
stored = cases.regression_cases(m)
text = cases.stored_bytes(stored)
print("Stored: %d cases in %d bytes." % (len(stored["cases"]), len(text)))
print(cases.rerun_cases(stored, charge)["said"])

# 4. The recoded version, caught by the stored cases and by a comparison of the two functions.
again = cases.rerun_cases(stored, charge_recoded)
print(again["said"])
for ch in again["changed"]:
    print("  %s: was %s, now %s" % (ch["facts"], ch["was"]["outcome"], ch["now"]["outcome"]))
d = cases.differences(charge, charge_recoded, FACTS, QUESTION, STATES)
print(d["said"])
for c in d["cases"]:
    print("  %s: %s, then %s" % (c["facts"], c["first"]["outcome"], c["second"]["outcome"]))
