"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A function proposed by a stand-in for a language model and tested by the harness. A shop's rules say that an order
of 50.00 or more is delivered free. No code works this out yet, so the engine reports a grade 2 missing computation.
Its cases come from cases.py, around the threshold of 50.00. A stand-in for a language model reads what it is given
and proposes a function. Its first function treats exactly 50.00 wrongly and is refused. It reads the reason, proposes
again, and the second function passes. A named developer then registers it, and it supplies a value in a live case.

Run it from the root of the repository: python examples/proposed_function.py
"""
import pathlib
import sys
from decimal import Decimal

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from holeform import cases, fill, form, harness, record  # noqa: E402

THING = "the order is delivered free"
TOTAL = "the order total"
STATEMENT = {"piece": "delivery-charges", "number": 4, "text": "An order of 50.00 or more is delivered free."}
PIECE = {"piece": "delivery-charges", "version": "2", "fingerprint": form.fingerprint([STATEMENT])}
RULE = {"inputs": [{"thing": TOTAL, "unit": "euro"}],
        "thresholds": [{"input": TOTAL, "comparison": "at least", "amount": "50.00"}]}


def over_fifty(inputs):
    """The stand-in's first function: it reads "50.00 or more" as "more than 50.00"."""
    total = inputs.get(TOTAL)
    if total is None:
        return {"cannot tell": [TOTAL]}
    return {"value": "so" if Decimal(total.replace(",", "")) > 50 else "not so", "grounds": [TOTAL]}


def fifty_or_more(inputs):
    """The stand-in's second function."""
    total = inputs.get(TOTAL)
    if total is None:
        return {"cannot tell": [TOTAL]}
    return {"value": "so" if Decimal(total.replace(",", "")) >= 50 else "not so", "grounds": [TOTAL]}


def stand_in_model(offered):
    """In place of a language model: it proposes its first function, and after a refusal its second."""
    tried = [r["content"]["content"]["name"] for r in offered["refused"]]
    fn = fifty_or_more if "over_fifty" in tried else over_fifty
    return {"form": "proposal/1", "for": offered["hole"]["key"], "returns": "function",
            "content": {"callable": fn, "name": fn.__name__, "version": "1"},
            "by": {"role": "proposer", "what": "model", "name": "a stand-in model", "version": "s-1"}, "cost": None}


class Engine:
    def describe(self):
        return {"name": "delivery-engine", "version": "1", "internal_patterns": [], "statement_form": "a sentence"}

    def clashes(self, hole, inputs, value):
        return None  # the engine's decision: this value clashes with nothing it holds


if __name__ == "__main__":
    hole = form.finish({
        "form": "hole/1", "kind": "missing computation", "about": [THING], "in": [PIECE], "case": None,
        "blocks": [{"question": "Is a delivery charge owed?", "stands": "open"}], "for_whom": "developer",
        "owner": "Dana Levi", "position": [4], "thing": THING, "grade": 2, "returns": ["so", "not so"],
        "inputs": [{"thing": TOTAL, "takes": "an amount", "values": [], "unit": "euro"}],
        "definition": {"words": "The order is delivered free when its total is 50.00 or more.", "source": STATEMENT},
        "contract": dict(form.CONTRACT), "thresholds": cases.hole_thresholds(RULE, used_by=[STATEMENT]),
        "cases": cases.threshold_cases(RULE), "checks": [{"check": c} for c in form.CHECKS],
        "needed_by": [STATEMENT]})
    print("Cases:", ", ".join("%s (%s)" % (c["name"], c["expected"]) for c in hole["cases"]))
    desk = fill.Desk(Engine(), record.Ledger())
    for attempt in (1, 2):
        life = desk.offer(stand_in_model(desk.offered(hole)), hole, {hole["key"]}, "2026-12-14T11:0%d:00Z" % attempt)
        print("Attempt %d: %s.%s" % (attempt, life.state, " " + life.reason if life.reason else ""))
        if life.state == "accepted":
            break
    life.confirm({"role": "developer", "name": "Avi Cohen"}, "2026-12-14T11:05:00Z")
    life.use("2026-12-14T11:05:00Z")
    registered = harness.Registered(hole, {"callable": fifty_or_more, "name": "fifty_or_more", "version": "1"},
                                    {"role": "developer", "name": "Avi Cohen"})
    print("Registered by Avi Cohen. For an order of 62.40:", registered.supply({TOTAL: "62.40"})["value"])
    registered.close()
