# Quickstart

This page takes about five minutes. It starts from a function that already exists, finds out what the function is missing, supplies the facts one at a time and arrives at an answer. No knowledge of the rest of the library is needed.

## Installation

```
pip install hole-form
```

## A function that already exists

A shop's delivery charge depends on three facts:

- **the delivery zone**, which is near or far;
- **whether the customer is a member**;
- **the order total**.

The function `charge` in the program below decides whether a charge is owed. It takes whatever facts are known and returns `"yes"`, `"no"` or `None` when it cannot tell. It is an ordinary function, and nothing in it mentions holes.

## The program

Save this as a file and run it.

```python
from decimal import Decimal

from holeform import find

QUESTION = "Is a delivery charge owed?"
FACTS = [
    {"name": "the delivery zone", "takes": "one of", "values": ["near", "far"]},
    {"name": "the customer is a member", "takes": "so or not so"},
    {"name": "the order total", "takes": "an amount", "unit": "euro",
     "thresholds": [{"comparison": "at least", "amount": "50.00"}]},
]


def charge(facts):
    """Far deliveries are charged. Near ones are free for members and for orders of 50.00 or more."""
    zone = facts.get("the delivery zone")
    member = facts.get("the customer is a member")
    total = facts.get("the order total")
    if zone == "far":
        return "yes"
    if zone == "near" and (member == "so" or (total is not None and Decimal(total) >= 50)):
        return "no"
    if zone == "near" and member == "not so" and total is not None:
        return "yes"
    return None


# The facts of one order, as they arrive.
ARRIVING = [("the delivery zone", "near"), ("the customer is a member", "not so"), ("the order total", "62.40")]

known = {}
for name, value in [(None, None)] + ARRIVING:
    if name:
        known[name] = value
        print("Supplied: %s: %s." % (name, value))
    holes = find.facts(charge, FACTS, QUESTION, known, piece="delivery-charges", case="Order 123")
    if not holes["complete"]:
        raise SystemExit(holes["limits"][0]["limit"])    # an unfinished search is not "nothing missing"
    missing = [h["thing"] for h in holes["holes"]]
    print("  Answer: %s. Still missing: %s." % (charge(known) or "cannot tell", ", ".join(missing) or "nothing"))
```

It prints:

```
  Answer: cannot tell. Still missing: the delivery zone, the customer is a member, the order total.
Supplied: the delivery zone: near.
  Answer: cannot tell. Still missing: the customer is a member, the order total.
Supplied: the customer is a member: not so.
  Answer: cannot tell. Still missing: the order total.
Supplied: the order total: 62.40.
  Answer: no. Still missing: nothing.
```

## Steps

1. **Declare the facts.** `FACTS` tells the finder the name of each fact and the values it can take. An amount is declared with the thresholds that the rules use, here 50.00.
2. **Ask what is missing.** `find.facts(charge, FACTS, QUESTION, known)` calls `charge` many times with different facts filled in. It returns a set of holes, one for each fact that could still change the answer.
3. **Name the case.** `case="Order 123"` gives each hole the same identity as the order develops. Where holes are to be passed between systems or recorded over the life of a case, the host should provide a consistent and unambiguous name for the case. Without one the library identifies the case by the facts known so far, and a hole's key then changes as facts arrive.
4. **Check that the search finished.** `holes["complete"]` is false when the search stopped at its limit, and the program then stops with the reason.
5. **Supply a fact and ask again.** Each time a fact arrives it is added to `known`, and the list of what is missing shrinks.
6. **Stop when nothing is missing.** With all three facts the function answers "no", and the finder reports no hole.

## Answers given early

By default the library treats an answer given by the function as settled. In this example `charge` returns `None` until it has what it needs, so that default is right.

Many functions answer sooner, on an assumption about a fact that nobody stated. A screen that counts an unstated disqualification as "no" will say "eligible" at once. For such a function use `find.stable`, or pass `settle="stable"` to `find.facts`, to investigate whether supplying further facts could change the answer already given. The [guide](guide.md#stability-check) has an example.

## Contents of a hole

Each entry of `holes["holes"]` is a dictionary. Four of its fields are the ones most often used.

| Field | Contents |
|---|---|
| `thing` | The name of the fact that is missing |
| `said` | A ready-made sentence that asks for it, one for each kind of person who might be asked |
| `each_value` | What each value of the fact would decide |
| `shown_by` | Two cases that differ only in this fact and give different outcomes |

A hole may also say by when an answer is wanted (`time`) and what stands until it comes (`meanwhile`). The finder does not work either out, and `find.facts` takes both from the host.

`holes["ways"]` gives the smallest groups of facts that settle the question whatever values they take. `holes["complete"]` says whether the search finished. Where it did not, `holes["limits"]` says where it stopped, and an empty list of holes must then *not* be read as "nothing is missing".

## Next steps

| To do this | Read |
|---|---|
| Run an interview that asks only for facts that still matter | [Guide: Finder](guide.md#finder) and `examples/intake.py` |
| Check whether an answer already given could still change | [Guide: Stability check](guide.md#stability-check) |
| Find the amounts at which an answer changes | [Guide: Boundaries](guide.md#boundaries) |
| Say what stands while a fact is missing | [Guide: What stands meanwhile](guide.md#what-stands-meanwhile) and `examples/deposit_meanwhile.py` |
| Use the rest of the library with a plain function | [Guide: Wrapper](guide.md#wrapper) |
| Understand the idea behind it | The book, [Holes as Values](../ebook/index.md) |
