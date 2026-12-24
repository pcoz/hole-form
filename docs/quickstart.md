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

## Dates, choices and what stands meanwhile

The same function can be asked with more said about the facts. Each program below runs by itself.

**A date.** Pass `time` to `find.facts`, and the hole says by when the fact is wanted. Use it for an offer that runs out. *Limitation:* the library does not read the clock. You pass the present day in.

**Question:** A quote for cover lapses if no medical report comes by 5 March. Is the report still wanted on the 6th, and how long is one good for?

```python
from holeform import find, times

FACT = "the medical report is clear"
wanted = {"from": None, "until": "2027-03-05", "at_close": "lapses",
          "if_unfilled": [{"question": "Is cover given?", "outcome": "no", "holds": "by the offer's terms"}]}
holes = find.facts(lambda facts: {"so": "yes", "not so": "no"}.get(facts.get(FACT)),
                   [{"name": FACT, "takes": "so or not so"}], "Is cover given?", piece="cover", case="offer 12",
                   time={FACT: {"wanted": wanted, "true_of": None, "good_for": {"amount": "30", "unit": "day"}}})
hole = holes["holes"][0]
print("On 5 March:", times.standing(hole, "2027-03-05"))
print("On 6 March:", times.standing(hole, "2027-03-06"))
print("A report of 3 March is good until", times.good_until(hole, "2027-03-03"))
```

It prints:

```
On 5 March: wanted
On 6 March: lapsed
A report of 3 March is good until 2027-04-02
```

**Answer:** No. On 6 March the hole has lapsed, and the rules' answer for a lapse applies. A report true of 3 March would have been good until 2 April.

**What stands meanwhile.** Pass `meanwhile`, and the hole says how things lie while the fact is missing. Use it where somebody holds money or goods. *Limitation:* the library carries what stands and the ground it is given. It does not find either, and it passes no judgement on them.

**Question:** While the check-out report is missing, who has the deposit, and who said so?

```python
from holeform import find, words

FACT = "the check-out report shows damage"
meanwhile = {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "bare fact",
             "stated_in": [], "in_fact": "so", "instead": None, "bears_on": []}
holes = find.facts(lambda facts: {"so": "yes", "not so": "no"}.get(facts.get(FACT)),
                   [{"name": FACT, "takes": "so or not so"}], "Can a deduction be made?", piece="deposits",
                   case="flat 9", meanwhile={FACT: meanwhile})
print(words.meanwhile_said(holes["holes"][0]["meanwhile"], True, pieces=["deposits"]))
```

It prints:

```
While this is open, the agent holds the deposit. The agent keeps it so. No statement of deposits says that it is to stand. It stands on bare fact. No date is set, so it stands for as long as this is open.
```

**Answer:** The agent has it, and nobody said so. The owner of the rules now knows that a rule was followed and never written.

**A choice.** The finder does not report one, because a function does not say that it leaves a choice open. The program that holds the rules writes the hole. *Limitation:* the library states the choice and records it. It does not weigh one course against another.

**Question:** A program offers two courses for a boiler, and the landlord offers one. What becomes of each?

```python
from holeform import fill, form

hole = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the boiler"],
    "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint("repairs 1")}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": "What happens to the boiler?", "stands": "open"}],
    "for_whom": "decider", "owner": None, "position": [1], "matter": "the boiler",
    "between": [{"option": "repair", "text": "It is repaired.", "leads_to": [], "bears_on": []},
                {"option": "replace", "text": "It is replaced.", "leads_to": [], "bears_on": []}],
    "allowed_by": [], "decider": "Dana Levi",
})
PROGRAM = {"role": "proposer", "what": "model", "name": "a program", "version": "1"}
DANA = {"role": "decider", "what": "person", "name": "Dana Levi", "version": None}
for by, option in ((PROGRAM, "sell the flat"), (PROGRAM, "repair"), (DANA, "replace")):
    read = fill.read_proposal({"form": "proposal/1", "for": hole["key"], "returns": "choice", "by": by,
                               "content": {"option": option, "why": None}, "cost": None}, hole, [hole["key"]])
    print("%s, %s: %s" % (by["name"], option, read["cannot_tell"] or (
        "waits for Dana Levi" if fill.needs_confirmation(hole, "choice", by) else "needs nobody else")))
```

It prints:

```
a program, sell the flat: the option is not one of the listed courses
a program, repair: waits for Dana Levi
Dana Levi, replace: needs nobody else
```

**Answer:** A course that is not listed is not taken. A listed one from a program waits for the landlord. The landlord's own choice needs nobody else.

## Next steps

| To do this | Read |
|---|---|
| Run an interview that asks only for facts that still matter | [Guide: Finder](guide.md#finder) and `examples/intake.py` |
| Check whether an answer already given could still change | [Guide: Stability check](guide.md#stability-check) |
| Find the amounts at which an answer changes | [Guide: Boundaries](guide.md#boundaries) |
| Say by when a fact is wanted | [Guide: Time in a hole](guide.md#time-in-a-hole) and [`examples/time_in_a_hole/`](../examples/time_in_a_hole/README.md) |
| Leave a choice to the person who has the say | [Guide: Making a choice](guide.md#making-a-choice) and [`examples/choice_between_courses/`](../examples/choice_between_courses/README.md) |
| Say what stands while a fact is missing | [Guide: What stands meanwhile](guide.md#what-stands-meanwhile) and `examples/deposit_meanwhile.py` |
| Use the rest of the library with a plain function | [Guide: Wrapper](guide.md#wrapper) |
| Understand the idea behind it | The book, [Holes as Values](../ebook/index.md) |
