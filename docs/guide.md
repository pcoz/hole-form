# Guide to hole-form

This guide describes every part of the library in turn with an example for each that runs as shown. The format itself is specified in [specification.md](specification.md), and the situations in which the library is used are described in [use-cases.md](use-cases.md).

The examples that read a file, such as a fixture under `tests/`, are run from the root of the repository. The others run wherever the package is installed.

## Reading paths

The guide is long because it is both a tutorial and a reference. Few readers need all of it.

| If you want to | Read |
|---|---|
| **Try the library on a function you have** | The [Quickstart](quickstart.md), then [Finder](#finder), [Boundaries](#boundaries) and [Wrapper](#wrapper) |
| **Write an engine that reports its own holes** | [Terms](#terms), [Kinds of hole](#kinds-of-hole), [Hole sets and limit notices](#hole-sets-and-limit-notices) and [Engine interface](#engine-interface) |
| **Take proposals from people, programs or a language model** | [Proposals and fillings](#proposals-and-fillings), [Testing a proposed function](#testing-a-proposed-function) and [Record of fillings](#record-of-fillings) |
| **Build forms, schemas or agent tools from the rules** | [Views](#views) and [Command line](#command-line) |

## Contents

- [Terms](#terms)
- [Kinds of hole](#kinds-of-hole)
- [Time in a hole](#time-in-a-hole)
- [What stands meanwhile](#what-stands-meanwhile)
- [Hole sets and limit notices](#hole-sets-and-limit-notices)
- [Proposals and fillings](#proposals-and-fillings)
- [Testing a proposed function](#testing-a-proposed-function)
- [Record of fillings](#record-of-fillings)
- [Views](#views)
- [Finder](#finder)
- [Threshold cases](#threshold-cases)
- [Boundaries](#boundaries)
- [Wrapper](#wrapper)
- [Command line](#command-line)
- [Engine interface](#engine-interface)
- [Example](#example)
- [Example programs](#example-programs)
- [Release manifests and pins](#release-manifests-and-pins)

## Terms

| Term | Meaning |
|---|---|
| **engine** | The program that holds the rules, answers questions and uses this library |
| **piece** | A set of rules that the engine holds under one name and version |
| **case** | The facts supplied for one matter |
| **owner** | The person responsible for the rules of a piece |
| **holder of the case** | The person or system that has the facts of a case |
| **developer** | The person who writes code for a missing calculation |
| **decider** | The person who has the say over a choice between courses in a case |
| **proposal** | An answer offered for a hole |
| **filling** | A proposal that the engine has accepted and, where needed, a named person has confirmed |
| **decision function** | A function of a program that takes the facts of a case, any of which may be absent, and returns an outcome |
| **outcome** | The result a decision function returns: whether the question is settled, and if so the answer and how firmly it holds |

A proposal can come from a person, a program or a language model. The engine decides whether to accept it. Rules, repairs and code also need a named person to confirm them before they are used.

## Kinds of hole

There are five kinds of hole. All five share a set of common fields:

| Field | Contents |
|---|---|
| `form` | Always `"hole/1"` |
| `kind` | One of the five kinds below |
| `about` | The things the hole concerns in the words of the piece |
| `in` | The pieces involved, each with its version and a sha256 fingerprint |
| `case` | The case, or `null` when the hole applies to a piece whatever the case |
| `blocks` | The questions that are waiting on this hole and how each one currently stands |
| `for_whom` | Who can supply what is missing: the owner, the holder of the case, the developer, or for a choice the decider |
| `owner` | The owner's name, where known |
| `position` | An ordering hint from the engine. It is never shown to a person |

The library adds two more fields. `key` is a sha256 of the fields that identify the hole. `said` holds a ready-made sentence for each of the three people the hole might be addressed to, and for a choice a fourth, for the decider.

A hole of any kind may also carry the field `time`, described in [Time in a hole](#time-in-a-hole), and the field `meanwhile`, described in [What stands meanwhile](#what-stands-meanwhile).

If the engine could not work out the value of a field, the field holds `{"not worked out": reason}`. An empty list means the engine did work it out and there is nothing to list.

The examples below show holes as an engine supplies them before `form.finish()` adds `key` and `said`. Each example validates against the library.

### Missing fact

A missing fact is something the questions depend on that the case does not supply. The holder of the case is asked for it.

```json
{
 "form": "hole/1", "kind": "missing fact",
 "about": ["the condition of the kitchen at departure"],
 "in": [{"piece": "tenancy-deposit", "version": "3", "fingerprint": "sha256:11786ca277261e99e730c3fbb7de2b6bc1e4c32b28eb46a003d40d7084f917b3"}],
 "case": {"name": "Flat 4, Elm Road", "fingerprint": "sha256:a0b6521a67849d391440f2f0c18f05876efa8bdd548663525c91c19936b6f1fa"},
 "blocks": [{"question": "May the landlord keep part of the deposit?", "stands": "open"}],
 "for_whom": "holder of the case", "owner": null, "position": [4],
 "thing": "the condition of the kitchen at departure",
 "takes": "one of", "values": ["as let", "fair wear", "damaged"], "unit": null,
 "needed_by": [{"piece": "tenancy-deposit", "number": 6, "text": "Damage beyond fair wear may be met from the deposit."}],
 "each_value": [
  {"value": "as let", "question": "May the landlord keep part of the deposit?", "outcome": "no", "holds": "firmly"},
  {"value": "fair wear", "question": "May the landlord keep part of the deposit?", "outcome": "no", "holds": "firmly"},
  {"value": "damaged", "question": "May the landlord keep part of the deposit?", "outcome": "yes", "holds": "firmly"}
 ],
 "may_be_unknown": true, "standing_wanted": ["source"]
}
```

`takes` is `"so or not so"`, `"one of"` or `"an amount"`. `each_value` lists what the answer to each question would be for each possible value. `standing_wanted` says what must come with the value: its source, how firmly it is known, or both.

### Missing computation

A missing computation is something the piece says is calculated from other facts of the case, where no accepted calculation exists yet. There are three grades, depending on how fully the piece defines the calculation.

| Grade | How the piece defines it | What is needed | Addressed to |
|---|---|---|---|
| 1 | As an equation | No code. An equation evaluator outside this library works it out | The holder of the case, for any input amount that is missing |
| 2 | In words | A function. It has to pass the tests described under "Testing a proposed function" and be registered by a named developer | The developer |
| 3 | Not defined | A definition from the owner. A function offered at this grade is refused without being read | The owner |

A grade 2 hole gives a developer what is needed to write the function: what it returns, its inputs, the thresholds the rules use, the test cases around those thresholds and the checks it has to pass.

```json
{
 "form": "hole/1", "kind": "missing computation",
 "about": ["the tenancy ran two years or more"],
 "in": [{"piece": "tenancy-deposit", "version": "3", "fingerprint": "sha256:11786ca277261e99e730c3fbb7de2b6bc1e4c32b28eb46a003d40d7084f917b3"}],
 "case": null,
 "blocks": [{"question": "May the landlord keep part of the deposit?", "stands": "open"}],
 "for_whom": "developer", "owner": "Dana Levi", "position": [2],
 "thing": "the tenancy ran two years or more", "grade": 2, "returns": ["so", "not so"],
 "inputs": [{"thing": "the length of the tenancy", "takes": "an amount", "values": [], "unit": "day"}],
 "definition": {
  "words": "The tenancy ran two years or more when its length is at least 730 days.",
  "source": {"piece": "tenancy-deposit", "number": 8, "text": "A tenancy has run two years or more when its length is at least 730 days."}
 },
 "contract": {"returns": "one of the hole's returns, with grounds naming the inputs it used",
              "or": "cannot tell, naming what is missing", "never": "a guess"},
 "thresholds": [{"input": "the length of the tenancy", "comparison": "at least", "amount": "730", "unit": "day",
                 "used_by": [{"piece": "tenancy-deposit", "number": 8, "text": "A tenancy has run two years or more when its length is at least 730 days."}]}],
 "cases": [
  {"name": "one day under two years", "inputs": {"the length of the tenancy": "729"}, "expected": "not so",
   "why": "just under the threshold of statement 8",
   "follows": [{"value": "so", "question": "May the landlord keep part of the deposit?", "outcome": "no", "holds": "firmly"},
               {"value": "not so", "question": "May the landlord keep part of the deposit?", "outcome": "yes", "holds": "firmly"}]},
  {"name": "exactly two years", "inputs": {"the length of the tenancy": "730"}, "expected": "so",
   "why": "at the threshold of statement 8",
   "follows": [{"value": "so", "question": "May the landlord keep part of the deposit?", "outcome": "no", "holds": "firmly"},
               {"value": "not so", "question": "May the landlord keep part of the deposit?", "outcome": "yes", "holds": "firmly"}]}
 ],
 "checks": [{"check": "same again"}, {"check": "inputs only"}, {"check": "missing input"},
            {"check": "threshold side"}, {"check": "one change"}, {"check": "no clash"}],
 "needed_by": [{"piece": "tenancy-deposit", "number": 9, "text": "After a tenancy of two years or more the landlord may not keep any part of the deposit for fair wear."}]
}
```

`contract` holds the same three statements in every missing computation. Every amount is written as a string, and floating-point values are refused throughout the format.

### Missing rule

A missing rule is reported when a question stays open however the known facts turn out so that no further fact from the holder of the case would settle it. The owner is asked to write the rule.

```json
{
 "form": "hole/1", "kind": "missing rule",
 "about": ["the deposit is to be returned in full"],
 "in": [{"piece": "tenancy-deposit", "version": "3", "fingerprint": "sha256:11786ca277261e99e730c3fbb7de2b6bc1e4c32b28eb46a003d40d7084f917b3"}],
 "case": null,
 "blocks": [{"question": "Is the deposit to be returned in full?", "stands": "open"}],
 "for_whom": "owner", "owner": "Dana Levi", "position": [1],
 "target": "the deposit is to be returned in full",
 "unsettled": [{"thing": "the tenant left before the end of the term", "value": "so"},
               {"thing": "a new tenant took the flat at once", "value": "so"}],
 "examples": [],
 "form_wanted": [{"kind": "rule", "about": ["the tenant left before the end of the term", "a new tenant took the flat at once"],
                  "to": "the deposit is to be returned in full",
                  "said": "When the tenant left before the end of the term and a new tenant took the flat at once, the deposit is ___ returned in full."}],
 "choice": null,
 "needed_by": [{"question": "Is the deposit to be returned in full?", "stands": "open"}]
}
```

Sometimes the piece already contains two or more readings and the owner has not said which applies. In that case `choice` lists the readings as `{"readings": [{"value", "text", "cites"}, ...]}` and the owner is asked to choose.

### Clash

A clash is the smallest set of rules, or of rules and facts, that cannot all be true together. The library and the engine do not repair a clash. They list possible repairs, and a person chooses one or writes another.

```json
{
 "form": "hole/1", "kind": "clash", "about": [],
 "in": [{"piece": "tenancy-deposit", "version": "3", "fingerprint": "sha256:11786ca277261e99e730c3fbb7de2b6bc1e4c32b28eb46a003d40d7084f917b3"}],
 "case": {"name": "Flat 4, Elm Road", "fingerprint": "sha256:a0b6521a67849d391440f2f0c18f05876efa8bdd548663525c91c19936b6f1fa"},
 "blocks": [{"question": "Is the deposit to be returned in full?", "stands": "refused"}],
 "for_whom": "holder of the case", "owner": null, "position": [0],
 "members": [
  {"what": "particular", "piece": null, "number": null, "text": "The tenant left on 3 March.",
   "owner": null, "source": "the check-out sheet", "firmness": "signed"},
  {"what": "report", "piece": null, "number": null, "text": "The tenant was still in the flat on 10 March.",
   "owner": null, "source": "a neighbour", "firmness": "said in passing"}
 ],
 "where": "in the case",
 "repairs": [{"repair": "withdraw",
              "member": {"what": "report", "piece": null, "number": null, "text": "The tenant was still in the flat on 10 March."},
              "other": null,
              "changes": {"not worked out": "the engine has not tried this repair"}}],
 "also": []
}
```

A clash made up only of rules is addressed to the owner. A clash made up only of facts and reports is addressed to the holder of the case. A clash that mixes the two is addressed to the owner, and the holder of the case is named in `also`.

### Choice

A choice is reported where more than one course is open in a case, the rules allow each, and the rules do not say which is to be taken. An order may go by road or by air; a deposit may be returned by transfer or by cheque. Nothing is missing from the rules in the sense of a missing rule, because the rules mean to leave the matter open. Someone has the say, and the hole asks that person. The library states the situation and records the answer. It does not weigh one course against another.

| Field | Contents |
|---|---|
| `matter` | What is to be chosen, in the words of the piece. It is also in `about` |
| `between` | The courses, at least two. Each has a short name (`option`), a description (`text`), what taking it would settle for the questions the hole blocks (`leads_to`), and anything else the engine holds about it, such as a cost or a time (`bears_on`) |
| `allowed_by` | The statements that leave the courses open |
| `decider` | The name of the person who has the say, where the piece or the case records one, or `null` |

```json
{
 "form": "hole/1", "kind": "choice", "about": ["the carrier"],
 "in": [{"piece": "order-rules", "version": "1", "fingerprint": "sha256:11786ca277261e99e730c3fbb7de2b6bc1e4c32b28eb46a003d40d7084f917b3"}],
 "case": {"name": "order 1042", "fingerprint": "sha256:a0b6521a67849d391440f2f0c18f05876efa8bdd548663525c91c19936b6f1fa"},
 "blocks": [{"question": "May the order be invoiced?", "stands": "open"}],
 "for_whom": "decider", "owner": "Dana Levi", "position": [3],
 "matter": "the carrier",
 "between": [
  {"option": "road", "text": "The order goes by road.",
   "leads_to": [{"question": "May the order be invoiced?", "outcome": "yes, by road", "holds": "firmly"}],
   "bears_on": [{"what": "cost", "value": "400"}, {"what": "days on the way", "value": "5"}]},
  {"option": "air", "text": "The order goes by air.",
   "leads_to": [{"question": "May the order be invoiced?", "outcome": "yes, by air", "holds": "firmly"}],
   "bears_on": [{"what": "cost", "value": "1,900"}, {"what": "days on the way", "value": "1"}]}
 ],
 "allowed_by": [{"piece": "order-rules", "number": 2, "text": "An order goes by road or by air."}],
 "decider": "Yael Cohen"
}
```

A choice is addressed to the decider. It has four paragraphs in `said`, and every other kind keeps three. It sorts after a missing rule and before a missing computation, because making it can remove the need for what only the other courses wanted. A choice between courses differs from the `choice` of a missing rule, which asks the owner which of two written readings is meant for every case. A rule that always makes the choice belongs in the piece as a statement, and an engine that holds one reports no hole. [Making a choice](#making-a-choice) shows how one is proposed and confirmed.

## Time in a hole

Many gaps have time in them. A credit check may be wanted within the week, and if none comes the offer lapses. A fact may be asked about one day and not another. An answer may stay good for a month and then go stale. The optional field `time` of a hole states these things in three members, any of which may be null.

| Member | Contents |
|---|---|
| `wanted` | The span in which a filling is wanted, `from` and `until`, either of which may be open. `at_close` says what happens when `until` passes with no filling: `"stays wanted"` (the hole is then late) or `"lapses"` (it is no longer to be filled). With `"lapses"`, `if_unfilled` says what the lapse settles, as rows over the questions the hole blocks |
| `true_of` | The time the fact asked for is about: `{"at": instant}`, `{"within": {"from", "until"}}` (some moment of the span, which the answer names) or `{"throughout": {"from", "until"}}` (the whole span). A missing fact only |
| `good_for` | How long an answer stays good, as `{"amount": "30", "unit": "day"}`, counted from the time the answer is true of. A missing fact only |

An instant is a date, `2027-03-05`, or a date and time with its offset, `2027-03-05T17:00:00+02:00`. One hole uses one of the two notations, and the library never compares a date with a date and time, because it does not decide where a day begins. A month later is the same day of the next month, or its last day. The span and `true_of` are part of the hole's identity, so the same fact wanted by two different dates is two holes. `good_for` and `if_unfilled` are not. A hole without `time` has the bytes, the key and the sentences it had before the field existed.

The library never reads the clock. The functions that depend on the present moment take it as an argument: `times.standing(hole, at)` gives `"not yet wanted"`, `"wanted"`, `"late"` or `"lapsed"`, `Desk.offer` takes `on` (a date) for a hole in dates, and `Ledger.expire` and `Ledger.lapse` take the moment they record. A filling that has gone stale is expired in the ledger, and the keys it closed are returned to be reopened, as for a withdrawal. A hole that lapses is recorded once as lapsed.

```python
from holeform import fill, form, record, times

QUESTION = "May the loan be paid out?"
PIECE = {"piece": "loan-rules", "version": "2", "fingerprint": form.fingerprint("loan-rules 2")}

# A credit check is wanted from 1 to 5 March, is about the applicant on the day it is run, and stays good 30 days.
hole = form.finish({
    "form": "hole/1", "kind": "missing fact", "about": ["the credit check is clear"],
    "in": [PIECE], "case": {"name": "loan 77", "fingerprint": form.fingerprint("loan 77")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "holder of the case", "owner": "Dana Levi", "position": [1],
    "thing": "the credit check is clear", "takes": "so or not so", "values": ["so", "not so"],
    "unit": None, "needed_by": [],
    "each_value": [{"value": "so", "question": QUESTION, "outcome": "yes", "holds": "firmly"},
                   {"value": "not so", "question": QUESTION, "outcome": "no", "holds": "firmly"}],
    "may_be_unknown": True, "standing_wanted": ["source"],
    "time": {"wanted": {"from": "2027-03-01", "until": "2027-03-05", "at_close": "lapses",
                        "if_unfilled": [{"question": QUESTION, "outcome": "no", "holds": "by the offer's terms"}]},
             "true_of": {"within": {"from": "2027-03-01", "until": "2027-03-05"}},
             "good_for": {"amount": "30", "unit": "day"}},
})
print(hole["said"]["holder of the case"])
print()
for day in ("2027-02-28", "2027-03-03", "2027-03-06"):
    print(day, times.standing(hole, day))
print("Good until:", times.good_until(hole, "2027-03-03"))
print("A month after 31 January 2027:", times.later("2027-01-31", "1", "month"))
print()


class Engine:
    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "loan engine", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
desk = fill.Desk(Engine(), ledger)
proposal = {"form": "proposal/1", "for": hole["key"], "returns": "value",
            "content": {"value": "so", "source": "the credit bureau", "at": "2027-03-03"},
            "by": {"role": "holder of the case", "what": "source", "name": "the credit bureau", "version": None},
            "cost": None}
early = desk.offer(proposal, hole, [hole["key"]], "2027-02-28T09:00:00Z", on="2027-02-28")
print("On 28 February:", early.state + ",", early.reason)
taken = desk.offer(proposal, hole, [hole["key"]], "2027-03-03T09:00:00Z", on="2027-03-03")
taken.use("2027-03-03T09:00:00Z")
print("On 3 March:", taken.state + ", good until", ledger.good_until(taken.filling))
print("Expired on 2 April:", len(ledger.expire("2027-04-02", when="2027-04-02T09:00:00Z")), "holes to reopen")
print("Expired on 3 April:", len(ledger.expire("2027-04-03", when="2027-04-03T09:00:00Z")), "hole to reopen")
print("In force:", ledger.standing())
```

It prints:

```
Is it so or not so that the credit check is clear? This concerns the case "loan 77" under loan-rules. It is needed for the question "May the loan be paid out?" If it is "so", the answer to "May the loan be paid out?" is "yes" (firmly). If it is "not so", the answer to "May the loan be paid out?" is "no" (firmly). You may answer that it is not known. The hole then stays open. Please say where the answer comes from. An answer is wanted from 2027-03-01 until 2027-03-05, both included. If none has come by 2027-03-05, the hole lapses and is no longer to be filled. Then the answer to "May the loan be paid out?" is "no" (by the offer's terms). The answer is to be true on some day from 2027-03-01 until 2027-03-05. Please say with it the day it is true of. An answer stays good for 30 days from the time it is true of. After that the hole opens again.

2027-02-28 not yet wanted
2027-03-03 wanted
2027-03-06 lapsed
Good until: 2027-04-02
A month after 31 January 2027: 2027-02-28

On 28 February: refused, the hole is not yet wanted: it is wanted from 2027-03-01
On 3 March: in use, good until 2027-04-02
Expired on 2 April: 0 holes to reopen
Expired on 3 April: 1 hole to reopen
In force: []
```

The library records what a lapse settles and passes it on. The engine decides what follows. Passing a hole to another party when its span closes, and the capacity of the people asked, are not part of the format.

### The day an answer is true of

`true_of` asks about a time in one of three ways: at a moment, within a span, or throughout one. The answer says with it which time it is true of, and an answer about another time is not taken. Use it where the fact may have changed since, such as who held the keys on the last day. *Limitation:* the library checks the time that the answer states. It cannot check that the statement is right.

**Question:** Three facts are asked about February, each in its own way. Which answers are taken?

```python
from holeform import fill, find, record

SPAN = {"from": "2027-02-01", "until": "2027-02-28"}
ASKED = {"the keys were handed back": {"at": "2027-02-28"}, "the meter was read": {"within": SPAN},
         "the flat was let": {"throughout": SPAN}}


def settle(facts):
    values = [facts.get(name) for name in ASKED]
    return "no" if "not so" in values else "yes" if values == ["so"] * 3 else None


class Engine:
    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "lettings", "version": "1", "internal_patterns": [], "statement_form": "words"}


holes = find.facts(settle, [{"name": name, "takes": "so or not so"} for name in ASKED], "Is February settled?",
                   piece="lettings", case="flat 9",
                   time={name: {"wanted": None, "true_of": t, "good_for": None} for name, t in ASKED.items()})
desk = fill.Desk(Engine(), record.Ledger(), isolate=False)
for hole, times_given in zip(holes["holes"], (({"at": "2027-03-01"}, {"at": "2027-02-28"}),
                                              ({"at": "2027-03-01"}, {"at": "2027-02-14"}),
                                              ({"from": "2027-02-10", "until": "2027-02-28"}, SPAN))):
    for given in times_given:
        life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "value", "cost": None,
                           "content": dict({"value": "so", "source": "the inventory"}, **given),
                           "by": {"role": "holder of the case", "what": "source", "name": "the inventory",
                                  "version": None}}, hole, [hole["key"]], "2027-03-02T09:00:00Z", on="2027-03-02")
        print("%s: %s" % (hole["thing"], life.reason or life.state))
```

It prints:

```
the keys were handed back: the value is true of 2027-03-01, and the hole asks for 2027-02-28
the keys were handed back: accepted
the meter was read: the value is true of 2027-03-01, outside the span from 2027-02-01 until 2027-02-28
the meter was read: accepted
the flat was let: the value is true from 2027-02-10 until 2027-02-28, which does not cover the span from 2027-02-01 until 2027-02-28
the flat was let: accepted
```

**Answer:** The keys are asked about on the last day only. The meter may be read on any day of the month, which the answer names. The letting must cover every day, so an answer from 10 February is not enough.

### What is due, late and lapsed

With the present day given, `views.readiness` says where each hole stands and lists in `due` the holes with an end date, soonest first. Give `on` for holes in dates and `at` for holes in dates and times. Use it for a daily list of what to chase. *Limitation:* it lists what has an end date. A hole with none is in the rest of the report only.

**Question:** An order waits for a licence, for picking and for a discount code. What has to be chased on 4 March?

```python
from holeform import find, views

SPANS = {"the licence is held": ("2027-03-01", "2027-03-10", "stays wanted"),
         "the goods are picked": (None, "2027-03-03", "stays wanted"),
         "the discount code is given": (None, "2027-03-02", "lapses")}


def send(facts):
    values = [facts.get(name) for name in SPANS]
    return "no" if "not so" in values else "yes" if values == ["so"] * 3 else None


time = {name: {"wanted": {"from": start, "until": until, "at_close": close,
                          "if_unfilled": [] if close == "lapses" else None}, "true_of": None, "good_for": None}
        for name, (start, until, close) in SPANS.items()}
holes = find.facts(send, [{"name": name, "takes": "so or not so"} for name in SPANS], "May the order be sent?",
                   piece="dispatch", case="order 1042", time=time)
for day in ("2027-02-28", "2027-03-04"):
    report = views.readiness(holes, on=day)
    print(day, report["counts"]["in time"])
    for row in report["due"]:
        print("  by %s, %s: %s" % (row["until"], row["stands"], row["hole"].split(": ")[1]))
```

It prints:

```
2027-02-28 {'not yet wanted': 1, 'late': 0, 'lapsed': 0}
  by 2027-03-02, wanted: "the discount code is given"
  by 2027-03-03, wanted: "the goods are picked"
  by 2027-03-10, not yet wanted: "the licence is held"
2027-03-04 {'not yet wanted': 0, 'late': 1, 'lapsed': 1}
  by 2027-03-02, lapsed: "the discount code is given"
  by 2027-03-03, late: "the goods are picked"
  by 2027-03-10, wanted: "the licence is held"
```

**Answer:** The picking, which is late, and the licence, which is wanted by the 10th. The discount code has lapsed and is no longer asked for. On 28 February nothing was late, and the licence was not yet wanted.

### Time on a found hole

`find.facts` takes an argument `time`, a mapping from the name of a declared fact to the field `time` of its hole. The finder puts it on the missing fact of that name and on no other. This is of use where a decision function already exists and the date by which one of its facts is wanted is known to the host. *Limitation:* the finder does not work the time out, and a time given for a fact that turns out not to matter appears nowhere, because that fact has no hole.

**Question:** A loan needs a clear credit check and a signed form. The credit check is wanted by 5 March. Which of the two holes carries the date?

```python
from holeform import find, times

QUESTION = "May the loan be paid out?"
FACTS = [{"name": "the credit check is clear", "takes": "so or not so"},
         {"name": "the form is signed", "takes": "so or not so"}]


def pay_out(facts):
    values = [facts.get(f["name"]) for f in FACTS]
    if "not so" in values:
        return "no"
    return "yes" if values == ["so", "so"] else None


wanted = {"from": None, "until": "2027-03-05", "at_close": "stays wanted", "if_unfilled": None}
holes = find.facts(pay_out, FACTS, QUESTION, piece="loan-rules", case="loan 77",
                   time={"the credit check is clear": {"wanted": wanted, "true_of": None, "good_for": None}})
for hole in holes["holes"]:
    until = hole["time"]["wanted"]["until"] if "time" in hole else "no date"
    print("%s: %s, on 6 March %s" % (hole["thing"], until, times.standing(hole, "2027-03-06")))
```

It prints:

```
the credit check is clear: 2027-03-05, on 6 March late
the form is signed: no date, on 6 March wanted
```

**Answer:** Only the credit check. On 6 March it is late, and the signed form is wanted with no date.

### Comparing two instants

`times.compare(a, b)` gives -1, 0 or 1 as `a` is before, at or after `b`. Two dates with times are compared as moments, whatever their offsets. This is of use to a host that has to tell which of two answers came first. *Limitation:* both instants have to be in one notation. A date and a date with a time are refused with `times.TimeError`.

**Question:** An answer is wanted by 17:00 in Jerusalem, and one arrives at 15:30 in London. Is it in time?

```python
from holeform import times

print(times.compare("2027-03-05T15:30:00Z", "2027-03-05T17:00:00+02:00"))
try:
    times.compare("2027-03-05", "2027-03-05T17:00:00+02:00")
except times.TimeError as e:
    print("Refused:", e)
```

It prints:

```
1
Refused: The instants 2027-03-05 and 2027-03-05T17:00:00+02:00 are in two notations, a date and a date with a time, which are not compared.
```

**Answer:** No. The result 1 says that it came after the close, since 17:00 in Jerusalem is 15:00 in London. The second call shows a date refused beside a date with a time.

### Reading an instant

`times.parse(instant)` gives three things: the notation (`"date"` or `"date-time"`), a whole number that orders the instants of that notation, and its parts: the year, month and day, with the time and the offset where there is one. This is of use for sorting a list of instants or for refusing a wrong date on entry. *Limitation:* the numbers of the two notations are not on one scale, so a list that holds both is sorted within each notation. Where only the notation is wanted, `times.check(instant)` gives it or refuses the instant, and `times.notation(instant)` gives it or `None`.

**Question:** Which of three dates typed by hand are real, and in what order do they fall?

```python
from holeform import times

real = []
for text in ("2027-03-05", "2027-02-30", "2027-02-28"):
    try:
        notation, number, parts = times.parse(text)
        real.append((number, text))
        print(text, notation, parts)
    except times.TimeError as e:
        print("Refused:", e)
print("In order:", ", ".join(text for number, text in sorted(real)))
```

It prints:

```
2027-03-05 date (2027, 3, 5)
Refused: The instant 2027-02-30 is not a real date.
2027-02-28 date (2027, 2, 28)
In order: 2027-02-28, 2027-03-05
```

**Answer:** Two are real, and 28 February falls before 5 March. 30 February is refused.

## What stands meanwhile

While a matter is open, something stands all the same. A deposit lies with somebody while the report that would settle it is missing, and "not settled" does not say with whom. Often nobody has written down that it should lie there. The optional field `meanwhile`, on a hole of any kind, says what stands while the hole is open and on what ground.

| Member | Contents |
|---|---|
| `what_stands` | What stands, in words: "the agent holds the deposit" |
| `kept_by` | Who keeps it so, or `null` |
| `ground` | `"stated rule"`: a statement speaks of this unknown by name, or an order was given in the case. `"general rule"`: a statement covers it as one of a kind. `"bare fact"`: the case shows it, and no statement says that it should |
| `stated_in` | The statements, or the orders of the case, in which what is to stand is stated. Empty for bare fact |
| `in_fact` | Whether the case shows it standing: `"so"`, `"not so"` or `"not known"` |
| `instead` | With `"not so"`, what the case shows in its place, or `null` |
| `bears_on` | What else is held about it, such as a cost or a harm, as `{"what", "value"}` |

An engine that looked and found nothing says so with `what_stands` and `ground` null, `in_fact` `"not known"` and the rest null or empty. An engine that could not work it out gives `{"not worked out": reason}`. An engine that does not look leaves the field out. The library never fills it in.

The field is outside the hole's key, so the same gap keeps its key when the deposit is moved. *Limitation:* the library carries what stands and the ground it is given. It does not find either, and it passes no judgement on them.

### What stands on a hole

The sentences of the field come at the end of each paragraph of `said`. The hole's own addressee and the owner are told all of it. Anyone else is told only what stands.

**Question:** Can a deduction be made from the deposit for flat 9, and what stands while that is not settled?

```python
from holeform import form

QUESTION = "Can a deduction be made from the deposit?"
hole = form.finish({
    "form": "hole/1", "kind": "missing fact", "about": ["the check-out report shows damage"],
    "in": [{"piece": "deposits", "version": "1", "fingerprint": form.fingerprint("deposits 1")}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "holder of the case", "owner": None, "position": [1],
    "thing": "the check-out report shows damage", "takes": "so or not so", "values": ["so", "not so"],
    "unit": None, "needed_by": [], "each_value": [],
    "may_be_unknown": True, "standing_wanted": [],
    "meanwhile": {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "bare fact",
                  "stated_in": [], "in_fact": "so", "instead": None, "bears_on": []},
})
for who in ("holder of the case", "owner", "developer"):
    print("To the %s: %s" % (who, hole["said"][who]))
```

It prints:

```
To the holder of the case: Is it so or not so that the check-out report shows damage? This concerns the case "flat 9" under deposits. It is needed for the question "Can a deduction be made from the deposit?" You may answer that it is not known. The hole then stays open. While this is open, the agent holds the deposit. The agent keeps it so. No statement of deposits says that it is to stand. It stands on bare fact. No date is set, so it stands for as long as this is open.
To the owner: This asks nothing of you. The holder of the case has been asked for a fact: the check-out report shows damage. It is needed for the question "Can a deduction be made from the deposit?" While this is open, the agent holds the deposit. The agent keeps it so. No statement of deposits says that it is to stand. It stands on bare fact. No date is set, so it stands for as long as this is open.
To the developer: This asks nothing of you. The holder of the case has been asked for a fact: the check-out report shows damage. While this is open, the agent holds the deposit.
```

**Answer:** It is not settled, and the check-out report would settle it. Meanwhile the agent holds the deposit, on bare fact: no statement of the agency's rules says who holds it while the report is missing. That tells the owner of the rules that the agency has been following a rule nobody wrote. An engine may also report it to the owner as a missing rule.

### The five shapes

A field says one of five things: a stated rule, a general rule, bare fact, that nothing held says what stands, or that it was not worked out. Under a rule, `in_fact` says apart from the rule whether the case shows it kept, and `instead` says what the case shows in its place. `bears_on` carries a cost or a harm. Use the last two shapes to tell an engine that looked and found nothing from one that could not look. *Limitation:* `bears_on` is passed on and never weighed.

**Question:** What does the owner of the rules read for each of the five?

```python
from holeform import form, words


def field(**given):
    return dict({"what_stands": None, "kept_by": None, "ground": None, "stated_in": [], "in_fact": "not known",
                 "instead": None, "bears_on": []}, **given)


def rule(number, text):
    return [{"what": "statement", "piece": "deposits", "number": number, "text": text}]


HELD = "the agent holds the deposit"
fields = [
    field(what_stands=HELD, ground="stated rule", in_fact="so",
          stated_in=rule(3, "Until the report comes, the agent holds the deposit.")),
    field(what_stands=HELD, ground="general rule", in_fact="not so", instead="the landlord holds it",
          stated_in=rule(5, "While anything about a deposit is open, the agent holds it.")),
    field(what_stands=HELD, ground="bare fact", in_fact="so",
          bears_on=[{"what": "interest", "value": "none is earned"}]),
    field(),
    {"not worked out": "the account cannot be read"},
]
for meanwhile in fields:
    assert form.meanwhile_faults(meanwhile, ["deposits"]) == []
    print("-", words.meanwhile_said(meanwhile, True, pieces=["deposits"]))
```

It prints:

```
- While this is open, the agent holds the deposit. It is to stand by statement 3 of deposits: "Until the report comes, the agent holds the deposit." The case shows that it does stand so. No date is set, so it stands for as long as this is open.
- While this is open, this is to stand: the agent holds the deposit. No statement speaks of this by name. It is to stand by statement 5 of deposits, which covers it as one of a kind: "While anything about a deposit is open, the agent holds it." The case shows otherwise: the landlord holds it. No date is set, so this is to stand for as long as the matter is open, and the case shows that it does not.
- While this is open, the agent holds the deposit. No statement of deposits says that it is to stand. It stands on bare fact. Held about it: interest: none is earned. No date is set, so it stands for as long as this is open.
- Nothing held says what stands while this is open: no statement of deposits speaks of it, and the case does not say.
- What stands while this is open is not worked out: the account cannot be read.
```

**Answer:** The first names the rule and says it is kept. The second says what is to stand and that the case shows otherwise. The third says that no statement speaks of it, with what else is held about it. The last two say that nothing is held, and that nothing was worked out.

### Checking the field outside a hole

`form.meanwhile_faults(meanwhile, pieces)` returns the faults of the field alone, each as a sentence, and an empty list where it is sound. `pieces` lists the names of the pieces that a statement may be of. This is of use to an engine that reports what stands in an answer of its own and wants to keep one form for both. *Limitation:* it does not know the engine's internal patterns, which are checked on a hole.

**Question:** An engine reports that the deposit stays with the agent under a rule and names no rule. Is the field sound?

```python
from holeform import form

meanwhile = {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "stated rule",
             "stated_in": [], "in_fact": "not known", "instead": None, "bears_on": []}
print(form.meanwhile_faults(meanwhile, ["deposits"]))
meanwhile["stated_in"] = [{"what": "statement", "piece": "deposits", "number": 3,
                          "text": "While the check-out report is missing, the agent holds the deposit."}]
print(form.meanwhile_faults(meanwhile, ["deposits"]))
```

It prints:

```
['The field meanwhile gives the ground "stated rule" and names nothing it rests on.']
[]
```

**Answer:** No, until it names the statement the rule is in.

### The sentences outside a hole

`words.meanwhile_said(meanwhile, own, time=None, pieces=())` returns the sentences of the field alone. `own` is true for the person the matter is put to and for the owner of the rules, and false for anyone else. `time` is the field `time` of the matter, which decides what is said of the ending. `pieces` names the rules that were looked through. *Limitation:* without `pieces` the sentences say "no statement held", because the field on bare fact names no piece.

**Question:** The agency's rules say that the agent holds the deposit, and the account shows that the landlord has it. What is each person told?

```python
from holeform import words

meanwhile = {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "stated rule",
             "stated_in": [{"what": "statement", "piece": "deposits", "number": 3,
                           "text": "While the check-out report is missing, the agent holds the deposit."}],
             "in_fact": "not so", "instead": "the landlord holds the deposit", "bears_on": []}
time = {"wanted": {"from": None, "until": "2027-03-05", "at_close": "stays wanted", "if_unfilled": None},
        "true_of": None, "good_for": None}
print("The owner:", words.meanwhile_said(meanwhile, True, time, ["deposits"]))
print("Anyone else:", words.meanwhile_said(meanwhile, False, time, ["deposits"]))
```

It prints:

```
The owner: While this is open, this is to stand: the agent holds the deposit. The agent is to keep it so. It is to stand by statement 3 of deposits: "While the check-out report is missing, the agent holds the deposit." The case shows otherwise: the landlord holds the deposit. This is to stand while the hole is late as well, and the case shows that it does not.
Anyone else: While this is open, this is to stand: the agent holds the deposit.
```

**Answer:** The owner is told what is to stand, by which statement and until when, and that the case shows otherwise. Anyone else is told only what is to stand.

### What stands on a found hole

`find.facts` takes an argument `meanwhile`, a mapping from the name of a declared fact to the field of its hole, as it takes `time`. *Limitation:* a decision function does not say what stands, so the finder cannot work it out. The host gives it.

**Question:** An order needs an export licence and a carrier. While the licence is not known, the goods stay on the shelf. Which hole says so, and does its key change?

```python
from holeform import find

QUESTION = "May the order be sent?"
FACTS = [{"name": "an export licence is held", "takes": "so or not so"},
         {"name": "a carrier is booked", "takes": "so or not so"}]


def send(facts):
    values = [facts.get(f["name"]) for f in FACTS]
    if "not so" in values:
        return "no"
    return "yes" if values == ["so", "so"] else None


on_the_shelf = {"what_stands": "the goods stay on the shelf", "kept_by": "the warehouse", "ground": "general rule",
                "stated_in": [{"what": "statement", "piece": "dispatch", "number": 4,
                              "text": "Goods stay on the shelf while anything about their order is open."}],
                "in_fact": "so", "instead": None, "bears_on": []}
before = find.facts(send, FACTS, QUESTION, piece="dispatch", case="order 1042")
after = find.facts(send, FACTS, QUESTION, piece="dispatch", case="order 1042",
                   meanwhile={"an export licence is held": on_the_shelf})
for old, new in zip(before["holes"], after["holes"]):
    print("%s: %s; same key: %s" % (new["thing"], new.get("meanwhile", {}).get("what_stands", "nothing said"),
                                    old["key"] == new["key"]))
```

It prints:

```
an export licence is held: the goods stay on the shelf; same key: True
a carrier is booked: nothing said; same key: True
```

**Answer:** Only the hole of the licence says so, and both keys are as they were.

### What stands in the readiness report

Where a hole of the set carries the field, `views.readiness` counts the holes by ground and gains a part `meanwhile`, which lists what stands. The holes whose case shows otherwise come first, then those where nothing is held, then bare fact, general rule and stated rule, and last those not worked out. *Limitation:* the listing does not say which hole to attend to first, and the next filling is worked out as it was.

**Question:** Two facts are missing for one flat. In which of them does what stands need somebody's eye?

```python
from holeform import find, views

QUESTION = "Can a deduction be made from the deposit?"
FACTS = [{"name": "the check-out report shows damage", "takes": "so or not so"},
         {"name": "the tenant's new address is known", "takes": "so or not so"}]


def deduct(facts):
    values = [facts.get(f["name"]) for f in FACTS]
    if "not so" in values:
        return "no"
    return "yes" if values == ["so", "so"] else None


held = {"what_stands": "the agent holds the deposit", "kept_by": "the agent", "ground": "stated rule",
        "stated_in": [{"what": "statement", "piece": "deposits", "number": 3,
                      "text": "While the check-out report is missing, the agent holds the deposit."}],
        "in_fact": "so", "instead": None, "bears_on": []}
letters = {"what_stands": "letters go to the flat", "kept_by": "the agent", "ground": "bare fact", "stated_in": [],
           "in_fact": "so", "instead": None, "bears_on": []}
holes = find.facts(deduct, FACTS, QUESTION, piece="deposits", case="flat 9",
                   meanwhile={"the check-out report shows damage": held, "the tenant's new address is known": letters})
report = views.readiness(holes)
print(report["counts"]["meanwhile"])
for row in report["meanwhile"]:
    print("%s: %s, on a ground of %s" % (row["hole"], row["what_stands"], row["ground"]))
```

It prints:

```
{'stated rule': 1, 'general rule': 0, 'bare fact': 1, 'nothing held': 0, 'not worked out': 0, 'not so in fact': 0}
the second of two, missing fact: "the tenant's new address is known": letters go to the flat, on a ground of bare fact
the first of two, missing fact: "the check-out report shows damage": the agent holds the deposit, on a ground of stated rule
```

**Answer:** The second. Letters go to a flat the tenant has left, and no statement says that they should.

### What stood, in the ledger

The `accepted` entry of a filling, and the `lapsed` entry of a hole that lapsed, keep a copy of the hole's field. The record then shows what stood when the matter was settled. *Limitation:* the copy is of what the engine reported at that time. The ledger does not follow later moves of the thing.

**Question:** A dispute over a card payment lapses because the merchant sent nothing. Where was the money until then?

```python
from holeform import form, record

QUESTION = "Was the sale good?"
hole = form.finish({
    "form": "hole/1", "kind": "missing fact", "about": ["the goods were delivered"],
    "in": [{"piece": "card disputes", "version": "1", "fingerprint": form.fingerprint("card disputes 1")}],
    "case": {"name": "dispute 31", "fingerprint": form.fingerprint("dispute 31")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "holder of the case", "owner": None, "position": [1],
    "thing": "the goods were delivered", "takes": "so or not so", "values": ["so", "not so"],
    "unit": None, "needed_by": [], "each_value": [],
    "may_be_unknown": True, "standing_wanted": ["source"],
    "time": {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses",
                        "if_unfilled": [{"question": QUESTION, "outcome": "no", "holds": "by the scheme's rules"}]},
             "true_of": None, "good_for": None},
    "meanwhile": {"what_stands": "the sum is held back from the merchant", "kept_by": "the card issuer",
                  "ground": "stated rule",
                  "stated_in": [{"what": "statement", "piece": "card disputes", "number": 2,
                                "text": "While a sale is in dispute, the sum is held back from the merchant."}],
                  "in_fact": "so", "instead": None, "bears_on": []},
})
ledger = record.Ledger()
ledger.lapse(hole, "2027-03-06", when="2027-03-06T09:00:00Z")
entry = ledger.entries[-1]
print(entry["entry"], entry["when"])
print(entry["meanwhile"]["what_stands"] + ", kept so by " + entry["meanwhile"]["kept_by"])
```

It prints:

```
lapsed 2027-03-06T09:00:00Z
the sum is held back from the merchant, kept so by the card issuer
```

**Answer:** It was held back from the merchant by the card issuer, under statement 2 of the scheme's rules. What stood ended when the hole lapsed.

## Hole sets and limit notices

An engine hands over its holes as a **hole set** (`"hole-set/1"`). A hole set covers either one answer (`"of": {"answer": question}`) or a piece and a list of questions (`"of": {"questions": [...]}`).

The library sorts the holes in a fixed order: clashes first, then missing rules, then each choice, then missing computations and missing facts. Within a kind they are sorted by `position` and then by `key`. The same input always produces the same bytes whatever the hash seed.

For each waiting question, the hole set lists the **ways** of settling it. A way is a smallest group of holes which, once all are filled, settles the question. A question can have several ways. Each entry also says whether the engine's search for ways was `complete`.

An engine sometimes stops searching because it has reached a limit on time or steps. It reports this as a **limit notice** (`"limit/1"`), which is a separate object from a hole. The notice names the limit, says how far the work got and what remains and suggests what would allow it to go further.

```json
{
 "form": "limit/1",
 "limit": "The search for the smallest sets of facts that settle the question stopped at its limit of 10,000 steps.",
 "how_far": {"steps": 10000, "sets tried": 412, "ways found": 1},
 "remains": "Sets of three or more facts were not tried.",
 "next_steps": [{"step": "Run the search again with a limit of 100,000 steps.", "cost": "about forty seconds"}],
 "threshold": null, "ends": null, "width": null,
 "blocks": [{"question": "May the landlord keep part of the deposit?", "stands": "open"}]
}
```

The library keeps holes and limit notices separate because they say different things. A hole says the engine finished looking and found something missing. A limit notice says the engine stopped before it had finished. Three rules follow from this:

- A hole is refused if it contains a limit notice or if one of its "not worked out" reasons says the engine reached a limit.
- A hole set that reports an unfinished search has to carry a limit notice and say `"complete": false`.
- A hole set that says it is complete cannot carry a limit notice.

## Proposals and fillings

A proposal is written like this:

```json
{"form": "proposal/1", "for": "<the hole's key>", "returns": "value",
 "content": {"value": "damaged", "source": "the check-out photographs"},
 "by": {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": null},
 "cost": null}
```

The library reads three fields when it decides on a proposal: `for`, `returns` and `content`. It copies `by` and `cost` into the record as the proposer's own statements. Any other field is listed as ignored and is never read. A proposal that includes, say, a `verdict` field therefore has no effect on the outcome.

Each kind of hole accepts certain kinds of proposal:

| Hole | A proposal may return |
|---|---|
| Missing fact | `value` |
| Missing computation, grade 2 | `function` |
| Missing computation, grade 3 | `definition` |
| Missing rule | `statement`, or `choice` among the listed readings |
| Clash | `repair` |
| Choice | `choice`, as `{"option": the name of a listed course, "why": words or null}` |
| Any hole | `cannot tell` |

The specification gives the full table of who may propose for each kind. For example, nobody proposes for a grade 1 computation, and a language model may only point to one of the repairs already listed for a clash. Anyone may propose a course for a choice, and only a listed course is taken.

A value for a hole with `true_of` or `good_for` says the time it is true of, as `"at"`, or `"from"` and `"until"` for a span it holds throughout. A value without it, or true of another time, is recorded as "cannot tell". A proposal for a hole not yet wanted, or lapsed, is refused, and one for a late hole is taken and recorded as late.

A proposal that breaks these terms is recorded as "cannot tell" with the reason kept. This covers an exception, a function that runs past its time limit, no return value, a value the hole does not list, a floating-point value and a proposal for a hole that is not open. In each case the engine receives no value and the hole stays open.

A proposal moves through these steps:

- `proposed`, then `checked`, then `refused`; or
- `proposed`, `checked`, `accepted`, `confirmed`, `in use`, and later `withdrawn`.

A filling that needs no confirmation goes from `accepted` straight to `in use`. Every other move is refused.

The following always need confirmation by a named person:

- every rule;
- every choice between readings;
- every choice between courses, unless the decider proposed it as a named person;
- every repair;
- every definition for a grade 3 computation;
- the registration of every function;
- every fact that did not come from the holder of the case as a named person or from a named source.

Facts are confirmed by the holder of the case and functions by a developer. A repair to a fact or a report is confirmed by the holder of the case. A choice between courses is confirmed by the decider. Everything else is confirmed by the owner. A confirmation with no name, or from the wrong person, is refused.

When the engine accepts a proposal, it is saying that the proposal closes the hole and conflicts with nothing else it holds. Whether the proposal is what the owner intended is a separate matter, which is why confirmation is required. Every acceptance message carries a reminder of this.

### Making a choice

A choice between courses is proposed as the name of a listed course. A course that is not listed is recorded as "cannot tell", whoever offers it. The decider's own choice, made as a named person, is used at once. A choice from a program, a model or anybody else waits for the decider's confirmation. Use it where a program may suggest and a person must decide. *Limitation:* the library states the choice and records it. It does not weigh one course against another.

**Question:** A program offers two courses for a boiler, and the landlord offers one. Which is in force?

```python
from holeform import fill, form, record

QUESTION = "What happens to the boiler?"
hole = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the boiler"],
    "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint("repairs 1")}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "decider", "owner": None, "position": [1], "matter": "the boiler",
    "between": [{"option": "repair", "text": "It is repaired.", "leads_to": [], "bears_on": []},
                {"option": "replace", "text": "It is replaced.", "leads_to": [], "bears_on": []}],
    "allowed_by": [], "decider": "Dana Levi",
})


class Engine:
    def check_statement(self, hole, statement):
        return {"closes": True, "clashes": [], "why": "the rules allow it"}

    def describe(self):
        return {"name": "repairs", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
desk = fill.Desk(Engine(), ledger, isolate=False)
PROGRAM = {"role": "proposer", "what": "model", "name": "a program", "version": "1"}
DANA = {"role": "decider", "what": "person", "name": "Dana Levi", "version": None}
for by, option in ((PROGRAM, "sell the flat"), (PROGRAM, "repair"), (DANA, "replace")):
    life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "choice",
                       "content": {"option": option, "why": None}, "by": by, "cost": None},
                      hole, [hole["key"]], "2027-03-01T09:00:00Z")
    print("%s, %s: %s, in force: %s" % (by["name"], option, ledger.entries[-1]["entry"], life.in_force))
```

It prints:

```
a program, sell the flat: cannot tell, in force: False
a program, repair: accepted, in force: False
Dana Levi, replace: accepted, in force: True
```

**Answer:** Only the landlord's. The first was not a listed course. The second was accepted and waits until the landlord confirms it by name, with `life.confirm(...)`.

### A choice that nobody makes

A choice can carry a date like any other hole. With `"lapses"`, the hole says beforehand what follows if nobody chooses. A proposal after the date is refused. `Ledger.lapse` records the lapse once and gives its line in the ledger. Use it where a rule sets a default. *Limitation:* the library records the lapse. The engine applies what follows.

**Question:** The landlord chooses a day late. What happens?

```python
from holeform import fill, form, record

QUESTION = "What happens to the boiler?"
hole = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the boiler"],
    "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint("repairs 1")}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "decider", "owner": None, "position": [1], "matter": "the boiler",
    "between": [{"option": "repair", "text": "It is repaired.", "leads_to": [], "bears_on": []},
                {"option": "replace", "text": "It is replaced.", "leads_to": [], "bears_on": []}],
    "allowed_by": [], "decider": "Dana Levi",
    "time": {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses",
                        "if_unfilled": [{"question": QUESTION, "outcome": "repair", "holds": "by statement 5"}]},
             "true_of": None, "good_for": None},
})


class Engine:
    def check_statement(self, hole, statement):
        return {"closes": True, "clashes": [], "why": "the rules allow it"}

    def describe(self):
        return {"name": "repairs", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
life = fill.Desk(Engine(), ledger, isolate=False).offer(
    {"form": "proposal/1", "for": hole["key"], "returns": "choice", "content": {"option": "replace", "why": None},
     "by": {"role": "decider", "what": "person", "name": "Dana Levi", "version": None}, "cost": None},
    hole, [hole["key"]], "2027-03-06T09:00:00Z", on="2027-03-06")
print("Offered on 6 March:", life.state + ",", life.reason)
for attempt in (1, 2):
    print("Line of the lapse, call %d:" % attempt, ledger.lapse(hole, "2027-03-06", when="2027-03-06T10:00:00Z"))
row = hole["time"]["wanted"]["if_unfilled"][0]
print("What follows:", row["outcome"] + ",", row["holds"])
```

It prints:

```
Offered on 6 March: refused, the hole lapsed when its span closed at 2027-03-05
Line of the lapse, call 1: 3
Line of the lapse, call 2: None
What follows: repair, by statement 5
```

**Answer:** The choice is refused, because the hole lapsed on 5 March. The lapse is written once, on line 3, and a second call writes nothing. The rules' own course follows: a repair.

## Testing a proposed function

When a developer proposes a function for a grade 2 missing computation, the library runs it against the hole's test cases and checks. This part of the library is called the **harness**, and it is the only part that runs code supplied from outside.

A function takes one argument: a read-only mapping from the name of each input to its value, which is always a string. It returns either `{"value": one of the returns, "grounds": [the inputs it used]}` or `{"cannot tell": [what is missing]}`.

For each test case the harness calls the function and checks the result against the contract. Where the piece fixes the expected value, the harness compares the result with it. It also asks the engine whether the result conflicts with anything. It then runs the six checks named in the hole:

| Check | What it tests |
|---|---|
| `same again` | Called twice on the same case, the function returns the same result |
| `inputs only` | The function reads only the declared inputs, and an undeclared input changes nothing |
| `missing input` | With each input withheld in turn, the function returns "cannot tell" and names that input |
| `threshold side` | The cases nearest each threshold fall on the side the rule names |
| `one change` | As one input varies, the result changes only where a declared threshold is crossed |
| `no clash` | No case's result conflicts with anything the engine holds |

The example below runs two functions against the fixture `tests/fixtures/computation-two-years.json`, which has five cases around a threshold of 730 days. The first function is correct and the second treats exactly 730 days wrongly. Run it from the root of the repository.

```python
import json
from decimal import Decimal

from holeform import form, harness


def two_years(inputs):
    days = inputs.get("the length of the tenancy")
    if days is None:
        return {"cannot tell": ["the length of the tenancy"]}
    value = "so" if Decimal(days.replace(",", "")) >= 730 else "not so"
    return {"value": value, "grounds": ["the length of the tenancy"]}


def off_by_one(inputs):
    days = inputs.get("the length of the tenancy")
    if days is None:
        return {"cannot tell": ["the length of the tenancy"]}
    value = "so" if Decimal(days.replace(",", "")) > 730 else "not so"
    return {"value": value, "grounds": ["the length of the tenancy"]}


class Engine:
    def clashes(self, hole, inputs, value):
        return None  # the engine's decision: this value clashes with nothing it holds


if __name__ == "__main__":
    with open("tests/fixtures/computation-two-years.json", encoding="utf-8") as f:
        hole = form.finish(json.load(f)["hole"])
    for fn in (two_years, off_by_one):
        report = harness.run(hole, {"callable": fn, "name": fn.__name__, "version": "1"}, Engine())
        print(fn.__name__, "passed" if report["passed"] else "refused")
        print("  ", [(c["check"], c["result"]) for c in report["checks"]])
        if report["first_failure"]:
            print("  ", report["first_failure"]["said"])
```

```
two_years passed
   [('same again', 'passed'), ('inputs only', 'passed'), ('missing input', 'passed'), ('threshold side', 'passed'), ('one change', 'passed'), ('no clash', 'passed')]
off_by_one refused
   [('same again', 'passed'), ('inputs only', 'passed'), ('missing input', 'passed'), ('threshold side', 'failed'), ('one change', 'failed'), ('no clash', 'passed')]
   At the case "exactly two years", the function returned "not so" where the piece fixes "so".
```

Each call runs under a time limit. The harness uses a separate worker process where the function can be sent to one and a watching thread otherwise. A function that runs past the limit is not called again during that run.

The harness tests whether a function meets the contract. It does not isolate the function from the machine: the function runs with the same rights as the program that calls it, so it should be code that a named developer has written or reviewed.

A function that has passed and been registered by a named developer (`harness.Registered`) can then supply values in live cases, through the same guarded call. Each value it supplies is marked "computed by" with the function's name and version and the inputs it used. If the function gives no value for a live case, the library reports "cannot tell" together with a missing-fact hole.

## Record of fillings

`record.Ledger` is an append-only record of what happened to each proposal. There is one ledger for each piece or for each piece and case where the fillings belong to a case. It can be kept in memory or written as a file with one JSON entry per line.

Each entry (`"filling/1"`) records:

- the step reached: `proposed`, `refused`, `cannot tell`, `accepted`, `confirmed`, `in use`, `withdrawn` or `expired`, or `lapsed` for a hole whose span closed with no filling;
- the hole's key and fingerprint and the content of the proposal;
- who proposed it, what the engine checked, who confirmed it and who withdrew it;
- the versions of the pieces, of this library and of the engine;
- the fingerprint of the harness report, where there was one;
- the keys of the holes that the filling closed and opened;
- for a hole with `time`, on the accepted entry, where the hole stood, the time the value is true of and until when it is good;
- for a hole with `meanwhile`, on the accepted entry and on the entry of a lapse, a copy of what stood.

The caller passes in every timestamp and the library never reads the clock, so a ledger can be reproduced exactly. Entries that arrive out of order are refused.

The library works out what a filling closed by comparing two hole sets from the engine, one from before the filling and one from after. When a filling is withdrawn, the ledger states which holes should reopen: every hole the filling closed that no other current filling also closes. `record.check_reopening()` compares that list with what the engine then finds and names any hole that differs.

`Ledger.expire(at)` closes the fillings whose `good_until` is before `at` and returns the keys to reopen, as a withdrawal does. `Ledger.lapse(hole, at)` records once that a hole's span closed with no filling. An entry of a hole without `time` has the fields it always had, so a ledger written by an earlier release reads and can be added to.

If a piece changes, a filling recorded against the earlier version is listed as "to be carried over". It is not used for the new version until it has been checked again. Refused proposals are kept and are shown to whoever next proposes for the same hole.

## Views

A view is a report built from a hole set, and for the readiness report also from a ledger. Views do not call the engine.

- **Host interface** (`views.interface`). Given a hole set for a piece and its questions with no case, this view lists the facts that a host system has to supply. It gives the list in three forms: a table, a JSON Schema (Draft 2020-12) with one property for each fact, and a list of tool descriptions for an agent that has to fetch each fact. The three forms are generated from one list of rows, so they always agree. No fact is marked as required since the holder of the case may not know it.
- **Readiness report** (`views.readiness`). This view counts the holes by kind and by the person who has to act, with limit notices counted separately. It lists each question as ready, blocked (with the holes that block it) or not reached. It names the one filling that would unblock the most, and it shows the trail of what was closed, by whom and when. A piece is reported as ready only when it has no holes, no limit notices and nothing unmapped, and the hole set is complete. Given the present moment (`at` for holes in dates and times, `on` for holes in dates), it also says where each hole stands in time, counts the holes not yet wanted, late and lapsed, and lists in `due` the holes with an `until`, soonest first, with the person each is for. Where a hole says what stands meanwhile, it counts the grounds and lists what stands.
- **Sentences for the person asked** (`hole["said"]`). Each hole carries a sentence for each of the three people it might be addressed to, and a choice a fourth, for the decider. A hole with `time` says by when an answer is wanted, what follows if none comes, what time the answer is to be true of and how long it stays good. A hole with `meanwhile` says what stands while it is open. The holder of the case is asked for a value and told what each value would decide. The developer is given the function's contract, inputs, thresholds, cases and checks. The owner is asked what the rule should be, which reading is meant or which side of a clash should give way. The sentences never contain a key, a position or anything the engine has registered as an internal identifier.

## Finder

The finder is for a program that can answer a question from a set of facts and cannot say what it is missing. It finds that program's holes by calling its decision function with different facts filled in and reports what the answers show. A hole found by calling a function is as reliable as that function. The finder reports what the function does, so a fault in the function becomes a fault in the holes.

To use the finder, declare each fact that the function reads and call `find.facts(decide, facts, question, known)`. Each fact is declared with its name, what it takes and its values. An amount is declared in one of three ways:

- **With the thresholds that its rules use.** For each threshold the finder tries the amount one step under it, the threshold itself and one step over it. A step is one unit in the last declared decimal place.
- **With sample amounts.** The finder tries those amounts.
- **With a range and a step.** The finder finds, in each state, the amounts at which the answer changes and tries the amounts either side of each, as the section "Boundaries" describes.

It tries *no amount that the declaration does not allow*.

The decision function receives a read-only mapping of the facts supplied so far. It may return `None` or `"cannot tell"` when the question is not settled. It may return an answer in words, or `True` or `False` for "yes" or "no", when the answer holds firmly. It may also return `{"settled": True, "answer": ..., "holds": ...}`. The finder refuses any other return because it does not guess what a function meant.

`find.facts` returns a finished hole set, which contains the following:

- a missing fact for each unknown fact whose value can change the outcome, together with what each of its values would decide;
- the ways of settling the question, each a smallest group of facts that settles it for every combination of their values;
- a missing rule, where the question stays open whatever facts are supplied;
- a limit notice, where the finder reached its limit of calls. The set then says that it is not complete.

The finder has three methods of finding the ways.

| Method | For | How it works |
|---|---|---|
| `"size"` | Any function | Tries groups of facts in order of size |
| `"proofs"` | A function that keeps its answers when more facts are supplied | Starts from the cases in which the question stays open and needs far fewer calls when there are many facts |
| `"bound"` | A function whose settled answers can change back | Narrows the groups with a function the caller supplies, then tests them by the definition |

**The method `"proofs"`.** Each case in which the question stays open shows that a settling group must include at least one of certain facts. The candidates are the smallest groups that meet every such condition. When the finder sees the function change a settled answer, it uses the method `"size"`.

**The method `"bound"`.** Some programs conclude things that hold in the normal course and withdraw them when more is known, so a question settled by three facts can be open again with a fourth. For such a function the method `"size"` is correct and slow, and the method `"proofs"` does not apply. The method `"bound"` asks the caller for a function `unsettled(assignment)` with two properties:

- it returns true only where the question is open;
- where it returns true for an assignment, it returns true for every assignment with fewer facts.

The finder then works in two steps:

1. From `unsettled` alone, it works out the smallest groups of facts for which `unsettled` never shows the question open. Every way contains one of these groups.
2. It tests the groups that contain one of them by the definition, smallest first. Where each such group is itself a way, the search ends there.

`find.ways` reports the method it used and the calls of `unsettled` it made. Where the method cannot be used, the finder uses `"size"` and says so.

An engine that has its own quick tests can pass two shortcuts. `settled(assignment)` returns true when the engine already knows that the assignment settles the question. `unsettled(assignment)` returns true when the engine can prove that it does not.

`find.clashes(consistent, statements)` finds the smallest sets of statements that cannot stand together. `consistent(subset)` says whether a list of statements can stand together. Each clash lists one repair for each member, which is to withdraw it, and says whether the remaining statements would then stand together.

In this example a decision function decides whether a delivery charge is owed. The finder reports the facts it lacks and the one way of settling the question. With the delivery zone known to be near, two facts settle it. With a limit of four calls, the finder stops and says so. Run the example from the root of the repository.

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


holes = find.facts(charge, FACTS, QUESTION, piece="delivery-charges")
names = {h["key"]: h["thing"] for h in holes["holes"]}
for h in holes["holes"]:
    print(h["thing"] + ":", "; ".join("%s gives %s" % (r.get("value") or r["range"], r["outcome"])
                                      for r in h["each_value"]))
for entry in holes["ways"]:
    print("Ways:", " or ".join(" and ".join(names[k] for k in way) for way in entry["ways"]))
print("Complete:", holes["complete"])
print()
near = find.ways(charge, FACTS, QUESTION, known={"the delivery zone": "near"}, method="proofs")
print("With the zone near, the ways are %s, found in %d calls." % (near["ways"], near["calls"]))
print(find.facts(charge, FACTS, QUESTION, limit=4, piece="delivery-charges")["limits"][0]["limit"])
```

It prints:

```
the delivery zone: near gives not settled; far gives yes
the customer is a member: so gives not settled; not so gives not settled
the order total: exactly 49.99 gives not settled; exactly 50.00 gives not settled; exactly 50.01 gives not settled
Ways: the delivery zone and the customer is a member and the order total
Complete: True

With the zone near, the ways are [['the customer is a member', 'the order total']], found in 10 calls.
The search for missing facts reached its limit of 4 calls of the decision function.
```

No single fact is certain to settle the question here. Learning that the delivery zone is far settles it at once, and learning that it is near does not. A way is a group of facts that settles the question *whatever values they take*, so the one way holds all three. This does not mean that an interview has to collect all three: for a far delivery the first answer is enough. Each of the three can change the answer once the others are known, which is why all three are reported as missing. The file `examples/delivery-holes.json` holds the hole set that this example builds for use with the command line.

Each missing fact carries, in its field `shown_by`, two cases that show it: two sets of facts that differ only in that fact, each with the outcome the decision function gave for it. A missing rule carries the cases in which the question stays open. Calling the decision function with the facts of a case gives the outcome the case records. Each hole set made by the finder also records its search in the field `search`: the number of calls, how an answer was counted as settled and the method that found the ways of each question.

### Stability check

Some decision functions answer before every fact that matters is known. They assume a value for each fact not yet stated, often "no", and answer as soon as a few required facts are given. A fact supplied later can then change the answer. The finder takes an answer as settled, so it reports no hole for such a function once it has answered.

`find.stable(decide, facts, question, known)` checks an answer of this kind. The answer is **stable** when every state reached by supplying further facts, each fact absent or given any of its values, gives the same answer.

- **Where the answer is not stable,** the check returns the smallest groups of further facts, with their values, that change it. Each group comes with the answer it gives and a case: what is known with the group added.
- **The order of the check.** It tries single facts first, then pairs and stops after the size at which it finds the first change.
- **The cost of showing an answer stable.** The check has to try every state, which takes one call for each state.
- **The reach of "stable".** The check tries the values that the declaration gives it. For a fact with a fixed list of values, an answer shown stable is stable across every declared value. For an amount with thresholds or samples, it is stable across the representative amounts tried. For an amount with a range and a step, it is stable across the amounts that the boundary search explored. The library cannot establish that the declared thresholds mark every point at which the function changes, so a function that changes its answer at an amount nobody declared may be reported stable. Where a decision is consequential, declare every threshold that the rules state, or give a range with a fine spread of starting amounts.

In this example a screen answers once the income and the size of the household are known, and it counts an age that is not stated as "not so". With an income of 2,000 for a household of one, it says "not eligible". The check finds that stating the age as "so" changes the answer. Once the age is known, no further fact is left to change it. Run the example from the root of the repository.

```python
from holeform import find

QUESTION = "Is the household eligible?"
FACTS = [
    {"name": "the monthly income", "takes": "an amount", "unit": "dollar",
     "thresholds": [{"comparison": "at most", "amount": "1800"}, {"comparison": "at most", "amount": "2400"}]},
    {"name": "the household size", "takes": "one of", "values": ["1", "2"]},
    {"name": "someone in the household is 60 or over", "takes": "so or not so"},
]
OLDER = "someone in the household is 60 or over"


def screen(facts):
    """Answers once the income and the size are known. An age that is not stated counts as "not so"."""
    income, size = facts.get("the monthly income"), facts.get("the household size")
    if income is None or size is None:
        return None
    limit = 2400 if facts.get(OLDER, "not so") == "so" or size == "2" else 1800
    return "eligible" if int(income) <= limit else "not eligible"


known = {"the monthly income": "2000", "the household size": "1"}
r = find.stable(screen, FACTS, QUESTION, known)
print("Answer:", r["outcome"].answer, "| stable:", r["stable"], "| calls:", r["calls"])
for c in r["changes"]:
    print("Changed by", c["facts"], "to", c["outcome"].answer)
    print("  case:", c["case"])
print("Stable once the age is known:", find.stable(screen, FACTS, QUESTION, {**known, OLDER: "not so"})["stable"])
```

It prints:

```
Answer: not eligible | stable: False | calls: 3
Changed by {'someone in the household is 60 or over': 'so'} to eligible
  case: {'facts': {'the monthly income': '2000', 'the household size': '1', 'someone in the household is 60 or over': 'so'}, 'outcome': 'eligible', 'holds': 'firmly'}
Stable once the age is known: True
```

### Answers that are stable

`find.facts`, `find.ways` and `wrap.wrap` take the option `settle`. With `settle="answered"`, the default, an answer the decision function gives settles the question. With `settle="stable"`, an answer settles the question only when it is stable. A function that assumes values for unstated facts is then questioned until no unstated fact can change its answer. An interview that asks for a missing fact at each step and stops when no hole is left ends with the answer the function gives for every fact the applicant holds.

The option costs calls wherever an answer is stable because each such answer is shown stable by trying every state reached from it. On a function with many facts and many values, the stability check alone is cheaper where the answer changes because it stops at the first size with a change.

In this example the screen of the stability check is questioned with and without the option. As answered, the question is settled and nothing is missing. With the option, the age of the household's members is a missing fact, and its two cases show the answer change. Run the example from the root of the repository.

```python
from holeform import find

QUESTION = "Is the household eligible?"
FACTS = [
    {"name": "the monthly income", "takes": "an amount", "unit": "dollar",
     "thresholds": [{"comparison": "at most", "amount": "1800"}, {"comparison": "at most", "amount": "2400"}]},
    {"name": "the household size", "takes": "one of", "values": ["1", "2"]},
    {"name": "someone in the household is 60 or over", "takes": "so or not so"},
]
OLDER = "someone in the household is 60 or over"


def screen(facts):
    income, size = facts.get("the monthly income"), facts.get("the household size")
    if income is None or size is None:
        return None
    limit = 2400 if facts.get(OLDER, "not so") == "so" or size == "2" else 1800
    return "eligible" if int(income) <= limit else "not eligible"


known = {"the monthly income": "2000", "the household size": "1"}
plain = find.facts(screen, FACTS, QUESTION, known, piece="eligibility")
firm = find.facts(screen, FACTS, QUESTION, known, piece="eligibility", settle="stable")
print("Holes as answered:", len(plain["holes"]), "| holes with settle=\"stable\":", [h["thing"] for h in firm["holes"]])
for c in firm["holes"][0]["shown_by"]:
    print("  shown by:", c["facts"], "gives", c["outcome"])
print("Search:", firm["search"])
```

It prints:

```
Holes as answered: 0 | holes with settle="stable": ['someone in the household is 60 or over']
  shown by: {'the monthly income': '2000', 'the household size': '1'} gives not eligible
  shown by: {'the monthly income': '2000', 'the household size': '1', 'someone in the household is 60 or over': 'so'} gives eligible
Search: {'calls': 3, 'settle': 'stable', 'questions': [{'question': 'Is the household eligible?', 'method': 'size'}]}
```

### Cost of the search

Each call of the search is one call of the decision function. Some results take one call for each state they speak of whatever the order of the search:

- that a fact never changes the answer;
- that an answer is stable;
- for a function that changes a settled answer as facts are added, that every way has been found.

The search orders its calls so that the facts and values that matter are found early:

- it reuses every call already made;
- it tries single facts first;
- it tries one value of each group of values that behaved alike before the rest;
- it looks through the cases already seen for facts that change the outcome.

**Every result is confirmed by calls before it is reported.** Where the limit is reached first, the set reports what was confirmed and carries a limit notice.

## Threshold cases

Threshold cases are the test cases that a developer's function must get right: the amounts just under, at and just over each threshold that a rule uses. They go into the cases of a grade 2 missing computation where the harness runs a proposed function against them.

To use them, describe the rule with `cases.threshold_cases(rule)`. A rule names its inputs and its thresholds.

- **Comparisons.** Each threshold is one of the comparisons at least, more than, at most, less than and equal to against an amount or against another input.
- **Amounts.** Every amount is a decimal string, and *no floating-point number is used*.
- **The step.** The step under and over a threshold is one unit in the last decimal place that the input declares with `places`. Where the input declares no places, the step is one unit in the last decimal place written in the threshold's own amount.
- **Several inputs.** In a rule with several inputs, each case holds the other inputs at a value that makes their thresholds decisive.

`cases.hole_thresholds(rule)` gives the thresholds in the form of a hole. The format has no comparison "equal to", so it is given as "at least" and "at most" at the same amount.

In this example a rule needs an order total of at least 50.00 and a weight of at most 20 with the weight declared to one decimal place. Run it from the root of the repository.

```python
from holeform import cases

RULE = {"inputs": [{"thing": "the order total", "unit": "euro"}, {"thing": "the weight", "places": 1}],
        "combine": "all",
        "thresholds": [{"input": "the order total", "comparison": "at least", "amount": "50.00"},
                       {"input": "the weight", "comparison": "at most", "amount": "20"}]}
for c in cases.threshold_cases(RULE):
    print("%s: %s" % (c["name"], c["expected"]))
print(cases.samples(["730"]), cases.samples(["12.5"], places=2))
print([(t["comparison"], t["amount"]) for t in cases.hole_thresholds(
    {"inputs": [{"thing": "the number of nights"}],
     "thresholds": [{"input": "the number of nights", "comparison": "equal to", "amount": "7"}]})])
```

It prints:

```
the order total at 49.99, just under 50.00, with the weight at 20.0: not so
the order total at 50.00, on the threshold, with the weight at 20.0: so
the order total at 50.01, just over 50.00, with the weight at 20.0: so
the weight at 19.9, just under 20, with the order total at 50.00: so
the weight at 20.1, just over 20, with the order total at 50.00: not so
['729', '730', '731'] ['12.49', '12.50', '12.51']
[('at least', '7'), ('at most', '7')]
```

The case with the weight at 20.0 and the total at 50.00 is made once, although both thresholds produce it.

## Boundaries

A decision function changes its answer at certain amounts. Some of them are thresholds that its rules state, such as "an order of 50.00 or more". Others are worked out. The function compares an amount that it computes from several inputs, and the amount of any one input at which the answer changes is written nowhere. In a trial on a public benefits screener, a household's answer changed at medical costs of 216 dollars, an amount that appears in none of that screener's tables. The functions below find such amounts by calling the decision function and use what they find to test decision code.

| Function | What it does |
|---|---|
| `cases.boundaries(decide, facts, question, known, amount_name, low=None, high=None, step=None, starts=None)` | Finds where the answer changes along one amount with the other facts held. Without limits and a step, it takes the amount's declared range |
| `cases.derived_cases(work_out, inputs, thresholds, along, held, low, high, step, starts=None)` | Finds input amounts that put an amount worked out from several inputs just under, at and just over each threshold on it |
| `cases.boundary_map(decide, facts, question, states, amounts=None)` | Finds the boundaries along every amount declared by range, in each of a list of states, as a table and as a list of cases |
| `cases.regression_cases(m)`, `cases.stored_bytes(stored)`, `cases.rerun_cases(stored, decide)` | Store the cases of a map as plain JSON and run them again against the function as it now is |
| `cases.differences(first, second, facts, question, states)` | Finds the cases, among the boundary cases of two functions, where the two give different answers |

`cases.boundaries` works in three steps:

1. **Starting amounts.** It calls the function at the two limits of the range and at an even spread between them. The spread has 9 amounts unless the caller gives another size or names the amounts.
2. **Halving.** Where two neighbouring starting amounts give different answers, it calls the function at the midpoint between them. It goes on halving each half whose ends give different answers until the ends are *one step apart*.
3. **The result.** Each boundary comes back as the last amount with the first answer and the first amount with the second, with the two cases and the answers the function gave for them.

"Cannot tell" counts as an answer, so a boundary between an answer and "cannot tell" is found. Amounts are positions on a grid of steps, so every midpoint is exact. The result lists every amount tried, the number of calls and a sentence that says what it claims.

`cases.derived_cases` is for a threshold on an amount that the function works out. The developer passes the function that works the amount out, its inputs, the thresholds on the worked-out amount and the input to vary with the others held. The worked-out amounts are compared as fractions. Where the worked-out amount does not cross a threshold along that input, the result says that the threshold is not reached, with the least and greatest values the worked-out amount took.

A fact declared as `{"name": ..., "takes": "an amount", "range": [low, high], "step": ...}`, with `"starts"` where the spread is not the default, can be given to the finder. In each state the finder visits, it finds the boundaries along that amount with the other facts of the state held, and tries the amounts either side of each. The boundaries depend on the other facts, so they are found again in each state and their calls count against the limit.

In this example delivery is free once the customer pays 50.00 or more, and what the customer pays is the order total less a voucher. The example does five things:

1. it finds the boundary along the order total with a voucher of 7.50;
2. it finds the same amount from the worked-out amount;
3. it maps the boundaries in two states;
4. it stores the cases of the map;
5. it runs them against a version of the function in which "at least" was coded as "more than". Run it from the root of the repository.

```python
from decimal import Decimal

from holeform import cases

QUESTION = "Is a delivery charge owed?"
FACTS = [
    {"name": "the order total", "takes": "an amount", "unit": "euro", "range": ["0.00", "200.00"], "step": "0.01"},
    {"name": "the voucher", "takes": "an amount", "unit": "euro", "range": ["0.00", "40.00"], "step": "0.01"},
]


def paid(inputs):
    """What the customer pays: the order total less the voucher."""
    return Decimal(inputs["the order total"]) - Decimal(inputs["the voucher"])


def charge(facts):
    """Delivery is free once the customer pays 50.00 or more. No voucher counts as 0.00."""
    if facts.get("the order total") is None:
        return None
    amount = paid({"the order total": facts["the order total"], "the voucher": facts.get("the voucher", "0.00")})
    return "no" if amount >= 50 else "yes"


def charge_recoded(facts):
    """The same rule, coded with "more than" by mistake."""
    if facts.get("the order total") is None:
        return None
    amount = paid({"the order total": facts["the order total"], "the voucher": facts.get("the voucher", "0.00")})
    return "no" if amount > 50 else "yes"


r = cases.boundaries(charge, FACTS, QUESTION, {"the voucher": "7.50"}, "the order total")
for b in r["boundaries"]:
    print("Boundary: %s gives %s, %s gives %s" % (b["below"], b["cases"][0]["outcome"], b["above"],
                                                  b["cases"][1]["outcome"]))
print("Starting amounts:", ", ".join(r["starts"]))
print("Calls: %d. Gaps not examined: %d." % (r["calls"], len(r["unexamined"])))

d = cases.derived_cases(paid, ["the order total", "the voucher"], [{"comparison": "at least", "amount": "50.00"}],
                        "the order total", {"the voucher": "7.50"}, "0.00", "200.00", "0.01")
for c in d["thresholds"][0]["cases"]:
    print("Worked out, %s: %s" % (c["side"], c["name"]))

m = cases.boundary_map(charge, FACTS, QUESTION, [{}, {"the order total": "60.00"}])
print(cases.map_text(m))
stored = cases.regression_cases(m)
print(cases.rerun_cases(stored, charge_recoded)["said"])
```

It prints:

```
Boundary: 57.49 gives yes, 57.50 gives no
Starting amounts: 0.00, 25.00, 50.00, 75.00, 100.00, 125.00, 150.00, 175.00, 200.00
Calls: 21. Gaps not examined: 17.
Worked out, under: the order total at 57.49: the worked-out amount is 49.99, just under 50.00
Worked out, at: the order total at 57.50: the worked-out amount is 50.00, on the threshold 50.00
Worked out, over: the order total at 57.51: the worked-out amount is 50.01, just over 50.00
Boundaries of "Is a delivery charge owed?": 2 boundaries in 2 states, found in 47 calls.
With no other fact stated:
  the order total: 49.99 gives yes, 50.00 gives no
With the order total at 60.00:
  the voucher: 10.00 gives no, 10.01 gives yes
2 cases of 4 now give another answer.
```

The stored cases catch the recoded version at 50.00 and at a voucher of 10.00, where the customer pays exactly 50.00.

These limits apply to every result:

- **Gaps whose ends agree are not examined.** Between two amounts tried that give the same answer, the answer may change and change back. Halving cannot show that no further boundary lies there. The result lists such gaps under `unexamined` and says that it makes no claim about them. A finer spread of starting amounts examines more of the range.
- **A gap whose ends differ may hold more boundaries than are found.** Each halving keeps the halves whose ends differ and does not look inside a half whose ends agree.
- **One amount is varied at a time with the others held.** A change that needs two amounts to move together is not seen where neither moves the answer while the other is unstated.
- **Each boundary costs calls.** A search makes at most the starting amounts plus one call for each halving that the range and step imply for each boundary found. A range of a million steps takes 20 halvings.
- **A comparison of two functions tries only the boundary cases of their maps.** Two functions that differ only away from both functions' boundaries are not told apart.

## Wrapper

The wrapper turns a plain decision function into an engine so that the rest of the library can use it: the views, the gates for proposals, the ledger and `conform()`.

To use it, call `wrap.wrap(decide, facts, name=..., version=..., question=...)`. The result has the seven calls of the engine interface. The options `method`, `limit` and `settle` are passed to the finder.

| Call | What the wrapper does |
|---|---|
| `holes_over`, `holes_of` | Call the finder |
| `check_value` | Supplies the value, finds the holes again and reports that the value closes the hole when the hole is gone |
| `check_statement` | Says that the engine cannot tell whether a statement closes a hole, so a proposed rule is refused with that reason |
| `clashes` | Returns `None` because a decision function holds nothing that a computed value could clash with |

A case is given as `{"name": ..., "facts": {...}}`. A named case keeps its identity, and so its keys, as facts are added to it.

Some calls ask for more than a decision function can answer, and these return a documented "cannot tell". Given `statements` and a `consistent` function as well, the wrapper also reports clashes and checks a listed repair by calling `consistent` again.

In this example the delivery charge function is wrapped and checked with `conform()`. The holder of the case is asked whether the customer is a member, the membership list supplies the answer and the question is settled. Run it from the root of the repository.

```python
from decimal import Decimal

from holeform import conform, fill, record, wrap

QUESTION = "Is a delivery charge owed?"
FACTS = [
    {"name": "the delivery zone", "takes": "one of", "values": ["near", "far"]},
    {"name": "the customer is a member", "takes": "so or not so"},
    {"name": "the order total", "takes": "an amount", "unit": "euro",
     "thresholds": [{"comparison": "at least", "amount": "50.00"}]},
]


def charge(facts):
    zone, member, total = (facts.get(k) for k in ("the delivery zone", "the customer is a member",
                                                  "the order total"))
    if zone == "far":
        return "yes"
    if zone == "near" and (member == "so" or (total is not None and Decimal(total) >= 50)):
        return "no"
    if zone == "near" and member == "not so" and total is not None:
        return "yes"
    return None


engine = wrap.wrap(charge, FACTS, name="delivery-charges", version="2", question=QUESTION)
case = {"name": "order 1187", "facts": {"the delivery zone": "near"}}
print(conform(engine, [{"piece": "delivery-charges", "questions": [QUESTION], "case": case}]))
before = engine.holes_over("delivery-charges", [QUESTION], case)
hole = before["holes"][0]
print("Asked for:", hole["thing"])
after = engine.holes_over("delivery-charges", [QUESTION],
                          {"name": "order 1187", "facts": {"the delivery zone": "near",
                                                           "the customer is a member": "so"}})
life = fill.Desk(engine, record.Ledger()).offer(
    {"form": "proposal/1", "for": hole["key"], "returns": "value",
     "content": {"value": "so", "source": "the membership list"},
     "by": {"role": "holder of the case", "what": "source", "name": "the membership list", "version": None},
     "cost": None}, hole, {h["key"] for h in before["holes"]}, "2026-12-14T12:00:00Z", before=before, after=after)
print(life.state, "| holes before:", len(before["holes"]), "| holes after:", len(after["holes"]))
print(engine.check_statement(hole, "Members never pay for delivery.")["why"])
```

It prints:

```
{'passed': True, 'faults': [], 'sets': 1}
Asked for: the customer is a member
accepted | holes before: 2 | holes after: 0
The engine cannot tell whether this closes the hole. It is a decision function, which answers from facts and cannot take a new statement.
```

## Command line

The command line is for checking and reading hole sets kept in files without writing a program. It has three commands, and each prints exactly what the library's own function returns.

| Command | Output |
|---|---|
| `python -m holeform validate FILE` | Whether the file holds a valid hole, hole set or limit notice, or each fault found. A hole without its key and sentences is checked as an engine gives it |
| `python -m holeform interface FILE` | The host interface of a hole set made with no case (`views.interface_text`) |
| `python -m holeform readiness FILE [LEDGER]` | The readiness report of a hole set, with the trail of a ledger file where one is given (`views.readiness_text`) |

Each command exits with 0 on good input. On bad input it exits with 1 and prints sentences that name the fault. A command used wrongly exits with 2 and prints its usage.

In this example the three commands read the hole set of the finder's example. Run them from the root of the repository.

```
python -m holeform validate examples/delivery-holes.json
python -m holeform interface examples/delivery-holes.json
python -m holeform readiness examples/delivery-holes.json
```

They print:

```
The file holds a valid hole set.
A host must supply 3 facts.

1. the delivery zone
   Takes: one of "near" or "far".
   For the questions: Is a delivery charge owed?
   Needed for every question.
   Supplied by: the holder of the case.
2. the customer is a member
   Takes: so or not so.
   For the questions: Is a delivery charge owed?
   Needed for every question.
   Supplied by: the holder of the case.
3. the order total
   Takes: an amount in euros.
   For the questions: Is a delivery charge owed?
   Needed for every question.
   Supplied by: the holder of the case.

Limitations
- Holes depend on what was written and what was asked. An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
- A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has not been closed. A named person has to confirm that a rule says what its owner meant.
Readiness: not ready.

Holes by kind: clash 0; missing rule 0; missing computation 0; missing fact 3.
Holes by party: the owner 0; the holder of the case 3; the developer 0.
Limit notices: 0. Not mapped: 0.

Blocked: Is a delivery charge owed?
   Blocked by the first of three, missing fact: "the delivery zone".
   Blocked by the second of three, missing fact: "the customer is a member".
   Blocked by the third of three, missing fact: "the order total".

Next filling: the first of three, missing fact: "the delivery zone", from the holder of the case. No other single filling would settle more questions.

Limitations
- Holes depend on what was written and what was asked. An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
- A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has not been closed. A named person has to confirm that a rule says what its owner meant.
```

## Engine interface

An engine that uses the library implements seven calls. Finding holes and deciding whether a proposal closes a hole or conflicts with something are the engine's work.

| Call | Returns |
|---|---|
| `holes_of(answer)` | A hole set for one answer |
| `holes_over(piece, questions, case=None)` | A hole set for a piece and a list of questions |
| `check_value(hole, value)` | `{"closes": bool, "clash": hole or None}` |
| `clashes(hole, inputs, value)` | A clash hole, or `None` |
| `check_statement(hole, statement)` | `{"closes": bool, "clashes": [hole], "why": words}` |
| `check_repair(hole, repair)` | `{"resolved": bool, "clashes": [hole], "changes": [...]}` |
| `describe()` | `{"name", "version", "internal_patterns": [regular expression], "statement_form": words}` |

The engine builds each hole with the fields described above and passes it to `form.finish()`, which validates it and adds the key and the sentences. The engine then builds the set with `form.make_set()`.

`holeform.conform(engine, fixtures)` checks that an engine uses the format correctly. It confirms that every hole and set validates, that the holes are in the fixed order, that a second call returns the same bytes, and that a set with an unfinished search carries a limit notice.

A program that has only a decision function can be made into an engine with `wrap.wrap()`, as the section on the wrapper describes.

## Example

In this example an engine reports a missing fact for one question. The library writes the sentence for the holder of the case, builds the hole set and the host interface and takes a language model's proposal through the checks. The proposal is accepted by the engine and then waits until the holder of the case confirms it. Run the example from the root of the repository or with the package installed.

```python
from holeform import form, views, fill, record

QUESTION = "Is the deposit to be returned in full?"
STATEMENT = {"piece": "tenancy-deposit", "number": 2,
             "text": "A tenant who gave written notice and left the flat as let is owed the deposit in full."}
PIECE = {"piece": "tenancy-deposit", "version": "3", "fingerprint": form.fingerprint([STATEMENT])}

# 1. The engine gives a hole: a fact that one question needs, reported before any case exists.
hole = form.finish({
    "form": "hole/1", "kind": "missing fact", "about": ["the tenant gave written notice"],
    "in": [PIECE], "case": None,
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "holder of the case", "owner": "Dana Levi", "position": [3],
    "thing": "the tenant gave written notice", "takes": "so or not so", "values": ["so", "not so"],
    "unit": None, "needed_by": [STATEMENT],
    "each_value": [{"value": "so", "question": QUESTION, "outcome": "yes", "holds": "firmly"},
                   {"value": "not so", "question": QUESTION, "outcome": "no", "holds": "firmly"}],
    "may_be_unknown": True, "standing_wanted": ["source"],
})
print(hole["said"]["holder of the case"])
print()

# 2. The hole set, with its one way, and the interface a host must meet.
before = form.make_set(of={"questions": [QUESTION]}, holes=[hole],
                       ways=[{"question": QUESTION, "ways": [[hole["key"]]], "complete": True}],
                       limits=[], not_mapped=[], complete=True, engine={"name": "example", "version": "1"})
print(views.interface_text(before))


# 3. A proposal from a language model goes through the gates. The engine decides; a person confirms.
class Engine:
    def describe(self):
        return {"name": "example", "version": "1", "internal_patterns": [], "statement_form": "a sentence"}

    def check_value(self, hole, value):
        return {"closes": True, "clash": None}


ledger = record.Ledger()
desk = fill.Desk(Engine(), ledger)
life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "value",
                   "content": {"value": "so", "source": "the signed notice of 1 February"},
                   "by": {"role": "proposer", "what": "model", "name": "a language model", "version": "m-1"},
                   "cost": None, "verdict": "this closes it"},
                  hole, open_keys={hole["key"]}, when="2026-12-14T10:00:00Z")
print(life.state, "| in force:", life.in_force, "| ignored:", ledger.entries[0]["ignored"])
life.confirm({"role": "holder of the case", "name": "Noa Levi"}, when="2026-12-14T10:05:00Z")
life.use(when="2026-12-14T10:05:00Z")
print(life.state, "| in force:", life.in_force)
print()

# 4. Readiness, once the engine finds no hole left.
after = form.make_set(of={"questions": [QUESTION]}, holes=[], ways=[], limits=[], not_mapped=[],
                      complete=True, engine={"name": "example", "version": "1"})
print(views.readiness_text(after, ledger))
```

It prints:

```
Is it so or not so that the tenant gave written notice? This concerns any case put to tenancy-deposit. It is needed for the question "Is the deposit to be returned in full?" If it is "so", the answer to "Is the deposit to be returned in full?" is "yes" (firmly). If it is "not so", the answer to "Is the deposit to be returned in full?" is "no" (firmly). You may answer that it is not known. The hole then stays open. Please say where the answer comes from.

A host must supply 1 fact.

1. the tenant gave written notice
   Takes: so or not so.
   Needed by: statement 2 of tenancy-deposit: A tenant who gave written notice and left the flat as let is owed the deposit in full.
   For the questions: Is the deposit to be returned in full?
   Needed for every question.
   Supplied by: the holder of the case.

Limitations
- Holes depend on what was written and what was asked. An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
- A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has not been closed. A named person has to confirm that a rule says what its owner meant.

accepted | in force: False | ignored: ['verdict']
in use | in force: True

Readiness: ready.

Holes by kind: clash 0; missing rule 0; missing computation 0; missing fact 0.
Holes by party: the owner 0; the holder of the case 0; the developer 0.
Limit notices: 0. Not mapped: 0.

Ready: Is the deposit to be returned in full?

At 2026-12-14T10:00:00Z the accepted entry for a missing fact from a language model closed 1 hole and opened 0 holes.

Limitations
- Holes depend on what was written and what was asked. An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
- A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has not been closed. A named person has to confirm that a rule says what its owner meant.

```

The engine accepted the model's value, and the value came into use only after the holder of the case confirmed it. The extra `verdict` field in the proposal was listed as ignored.

## Example programs

The folder `examples/` holds six short programs that show the library at work on ordinary rules. Each runs from the root of the repository with `python examples/NAME.py` and prints the same text on every run.

The subfolder [`examples/qa/`](../examples/qa/README.md) holds a longer example with a guide of its own. It is called Checking Decision Code. It runs seven checks on a small program that makes a decision, confirms each result by calling that program directly and shows how the results are written up. The method serves for your own code and for code that other people maintain.

Four more subfolders each hold a program and a page that explains it: time in a hole, a choice between courses, what stands meanwhile, and one deposit that uses all three. The [index](../examples/README.md) lists every example.

The first program is an intake interview driven by missing facts. A decision function decides whether a landlord may keep part of a tenancy deposit. The interview asks the holder of the case for the fact that the readiness ranking puts first, takes the answer from a script in place of a person and asks again until the question is settled.

`examples/intake.py` prints:

```
Holes: 4. Asking for the kitchen was damaged.
  Is it so or not so that the kitchen was damaged? This concerns the case "Flat 4, Elm Road" under tenancy-deposit. It is needed for the question "May the landlord keep part of the deposit?" If it is "so", the answer to "May the landlord keep part of the deposit?" is "yes" (firmly). If it is "not so", the answer to "May the landlord keep part of the deposit?" is "not settled" (still open). You may answer that it is not known. The hole then stays open. Please say where the answer comes from.
  The answer: not so.

Holes: 3. Asking for the rent was paid in full.
  Is it so or not so that the rent was paid in full? This concerns the case "Flat 4, Elm Road" under tenancy-deposit. It is needed for the question "May the landlord keep part of the deposit?" If it is "so", the answer to "May the landlord keep part of the deposit?" is "not settled" (still open). If it is "not so", the answer to "May the landlord keep part of the deposit?" is "yes" (firmly). You may answer that it is not known. The hole then stays open. Please say where the answer comes from.
  The answer: so.

Holes: 2. Asking for the condition of the garden.
  Which of these holds for the condition of the garden: "as let", "overgrown" or "ruined"? This concerns the case "Flat 4, Elm Road" under tenancy-deposit. It is needed for the question "May the landlord keep part of the deposit?" If it is "as let", the answer to "May the landlord keep part of the deposit?" is "no" (firmly). If it is "overgrown", the answer to "May the landlord keep part of the deposit?" is "not settled" (still open). If it is "ruined", the answer to "May the landlord keep part of the deposit?" is "yes" (firmly). You may answer that it is not known. The hole then stays open. Please say where the answer comes from.
  The answer: overgrown.

Holes: 1. Asking for the length of the tenancy.
  What is the length of the tenancy in days? Please give it as an exact number written out. This concerns the case "Flat 4, Elm Road" under tenancy-deposit. It is needed for the question "May the landlord keep part of the deposit?" If it is exactly 729 days, the answer to "May the landlord keep part of the deposit?" is "yes" (firmly). If it is exactly 730 days, the answer to "May the landlord keep part of the deposit?" is "no" (firmly). If it is exactly 731 days, the answer to "May the landlord keep part of the deposit?" is "no" (firmly). You may answer that it is not known. The hole then stays open. Please say where the answer comes from.
  The answer: 731.

Settled with 4 facts: no
```

The second program shows a function proposed by a stand-in for a language model and tested by the harness. A shop's rules say that an order of 50.00 or more is delivered free, and no code works this out yet. The cases of the missing computation come from `cases.py`. The stand-in's first function treats exactly 50.00 wrongly and is refused. It reads the reason, proposes again, and its second function passes. A named developer then registers the function, and it supplies a value in a live case.

`examples/proposed_function.py` prints:

```
Cases: the order total at 49.99, just under 50.00 (not so), the order total at 50.00, on the threshold (so), the order total at 50.01, just over 50.00 (so)
Attempt 1: refused. At the case "the order total at 50.00, on the threshold", the function returned "not so" where the piece fixes "so".
Attempt 2: accepted.
Registered by Avi Cohen. For an order of 62.40: so
```

The third program checks a rule set for conflicts. The rules of a leave policy and the particulars of one leave request are checked with a consistency function, which tries every way the matters of the request could fall. Two clashes are found: two rules with two particulars, and two accounts of how many days the request covers. Each clash is put to the person who can resolve it. Withdrawing one rule leaves the second clash standing, which is why no repair changes the answer on its own.

`examples/rule_conflicts.py` prints:

```
Clashes: 2.
A clash between the case and the piece, put to the owner.
  These cannot stand together: statement 1 of leave-policy: "Leave in December is refused.", statement 2 of leave-policy: "Leave that a manager approved is granted.", the particular "The manager approved the request." from the approval email and the particular "The request is for December." from the request form. Which is to give way? Four repairs can be listed. The first repair would withdraw statement 1 of leave-policy: "Leave in December is refused." It changes no answer. The second repair would withdraw statement 2 of leave-policy: "Leave that a manager approved is granted." It changes no answer. The third repair would withdraw the particular "The request is for December." It changes no answer. The fourth repair would withdraw the particular "The manager approved the request." It changes no answer. You may also write another repair. No repair is made until you choose one. This concerns one case under leave-policy. It is needed for the question "Can these statements all stand together?"
A clash in the case, put to the holder of the case.
  These cannot stand together: the particular "The request covers six days." from the request form and the report "The request covers two days." from the team calendar. Which is to give way? Two repairs can be listed. The first repair would withdraw the particular "The request covers six days." It changes no answer. The second repair would withdraw the report "The request covers two days." It changes no answer. You may also write another repair. No repair is made until you choose one. This concerns one case under leave-policy. It is needed for the question "Can these statements all stand together?"

The owner withdraws statement 1. Clashes left: 1.
```

The fourth program tests a delivery charge by its boundaries. The shop delivers free once the customer pays 50.00 near or 100.00 far, where a member pays 10 per cent less after any voucher. The program finds the boundary on what a member pays, maps the boundaries of the charge in five states, stores the cases of the map and runs them against a version in which "at least" was coded as "more than". The stored cases name the cases that the second version answers differently, and `cases.differences` finds the same cases.

`examples/boundaries.py` prints:

```
under: the order total at 60.55: the worked-out amount is 49.995, just under 50.00
over: the order total at 60.56: the worked-out amount is 50.004, just over 50.00
The threshold at least 50.00 on the worked-out amount is reached along the order total, with a case just under it and a case just over it. No amount tried puts the worked-out amount exactly on it.
Calls of the quantity: 20

Boundaries of "What is the delivery charge?": 5 boundaries in 5 states, found in 128 calls.
With the delivery zone at near:
  the order total: 49.99 gives 4.95, 50.00 gives free
With the delivery zone at far:
  the order total: 99.99 gives 9.95, 100.00 gives free
With the delivery zone at near and the customer is a member at so:
  the order total: 55.55 gives 4.95, 55.56 gives free
With the delivery zone at near and the voucher at 10.00:
  the order total: 59.99 gives 4.95, 60.00 gives free
With the delivery zone at near and the order total at 62.40:
  the voucher: 12.40 gives free, 12.41 gives 4.95

Stored: 10 cases in 1639 bytes.
Each of the 10 cases gives the answer stored for it.
4 cases of 10 now give another answer.
  {'the delivery zone': 'near', 'the order total': '50.00'}: was free, now 4.95
  {'the delivery zone': 'far', 'the order total': '100.00'}: was free, now 9.95
  {'the delivery zone': 'near', 'the order total': '60.00', 'the voucher': '10.00'}: was free, now 4.95
  {'the delivery zone': 'near', 'the order total': '62.40', 'the voucher': '12.40'}: was free, now 4.95
The two functions give different answers in 4 cases of the 14 tried. Only the boundary cases of the two maps were tried.
  {'the delivery zone': 'near', 'the order total': '50.00'}: free, then 4.95
  {'the delivery zone': 'far', 'the order total': '100.00'}: free, then 9.95
  {'the delivery zone': 'near', 'the order total': '60.00', 'the voucher': '10.00'}: free, then 4.95
  {'the delivery zone': 'near', 'the order total': '62.40', 'the voucher': '12.40'}: free, then 4.95
```

The fifth program follows an order through time. The order may be invoiced when its goods are picked, an export licence is held (a fact good for 30 days) and a carrier is chosen (a choice wanted by a date, which goes to road if nobody chooses). The program prints who is asked for what and by when, takes the fillings on three dates, shows the licence going stale and its hole opening again, and in a second run shows the choice lapsing.

`examples/order_in_time.py` prints:

```
First run
On 2027-03-01, the order is waiting for:
  the second of three, missing fact: "the goods are picked", from the holder of the case, by 2027-03-05 (wanted).
  the third of three, missing fact: "an export licence is held", from the holder of the case, by 2027-03-06 (wanted).
  the first of three, choice: "the carrier", from the decider, by 2027-03-07 (wanted).

The decider is told:
  Which course is to be taken for "the carrier": "road" or "air"? The piece allows each of these courses and does not say which is to be taken. They are left open by statement 2 of order-rules: "An order goes by road or by air." The first course is "road": "The order goes by road." Taking it, the answer to "May the order be invoiced?" is "yes, by road, once the goods are picked and the licence is held" (firmly). What is also held about it: cost, "400"; days on the way, "5". The second course is "air": "The order goes by air." Taking it, the answer to "May the order be invoiced?" is "yes, by air, once the goods are picked and the licence is held" (firmly). What is also held about it: cost, "1,900"; days on the way, "1". This concerns the case "order 1042" under order-rules. It is needed for the question "May the order be invoiced?" The piece records Yael Cohen as the one who has the say. A choice you make yourself is used without a further confirmation. A choice proposed by anyone else waits for your confirmation. An answer is wanted by 2027-03-07. If none has come by 2027-03-07, the hole lapses and is no longer to be filled. Then the answer to "May the order be invoiced?" is "yes, by road, once the goods are picked and the licence is held" (by statement 3).

  the goods are picked: in use.
  an export licence is held: in use.
  the carrier: in use.
On 2027-03-04, the order may be invoiced.
  The licence is good until 2027-04-02.

On 2027-04-03 the licence has gone stale. Holes to reopen: 1.
On 2027-04-03, the order is waiting for:
  the first of one, missing fact: "an export licence is held", from the holder of the case, by 2027-03-06 (late).

Second run
  the goods are picked: in use.
  an export licence is held: in use.
On 2027-03-08, the order is waiting for:
  the first of one, choice: "the carrier", from the decider, by 2027-03-07 (lapsed).
  the carrier: refused, the hole lapsed when its span closed at 2027-03-07.
  The lapse is recorded on line 9 of the ledger: the span closed at 2027-03-07 with no filling in force.
  The decider had been told: If none has come by 2027-03-07, the hole lapses and is no longer to be filled. Then the answer to "May the order be invoiced?" is "yes, by road, once the goods are picked and the licence is held" (by statement 3).
On 2027-03-08, the order may be invoiced.
```

The sixth program shows what stands while a matter is open. The same report is missing for four flats of a letting agency. For flat 8 nothing held says who has the deposit. For flat 9 the agent holds it on bare fact. For flat 10 the manager has written the rule down. For flat 11 the rule is written and the account shows the landlord holding the money. A pump whose level cannot be read then runs on until its hole lapses, and the ledger keeps what stood.

`examples/deposit_meanwhile.py` prints:

```
In flat 8
  the owner of the rules is told: Nothing held says what stands while this is open: no statement of deposits speaks of it, and the case does not say.
  the developer is told: Nothing held says what stands while this is open.
In flat 9
  the owner of the rules is told: While this is open, the agent holds the deposit. The agent keeps it so. No statement of deposits says that it is to stand. It stands on bare fact. No date is set, so it stands for as long as this is open.
  the developer is told: While this is open, the agent holds the deposit.
In flat 10
  the owner of the rules is told: While this is open, the agent holds the deposit. The agent keeps it so. It is to stand by statement 3 of deposits: "While the check-out report is missing, the agent holds the deposit." The case shows that it does stand so. No date is set, so it stands for as long as this is open.
  the developer is told: While this is open, the agent holds the deposit.
In flat 11
  the owner of the rules is told: While this is open, this is to stand: the agent holds the deposit. The agent is to keep it so. It is to stand by statement 3 of deposits: "While the check-out report is missing, the agent holds the deposit." The case shows otherwise: the landlord holds the deposit. No date is set, so this is to stand for as long as the matter is open, and the case shows that it does not.
  the developer is told: While this is open, this is to stand: the agent holds the deposit.
The hole of flat 9 has the key it has with nothing said of what stands: True.

At the pump, the holder of the case is told:
  Is it so or not so that the water is below the top mark? This concerns the case "tank 2" under pump rules. It is needed for the question "May the pump run?" If it is "so", the answer to "May the pump run?" is "yes" (always). If it is "not so", the answer to "May the pump run?" is "no" (always). You may answer that it is not known. The hole then stays open. Please say where the answer comes from. An answer is wanted by 2027-03-03T14:40:00Z. If none has come by 2027-03-03T14:40:00Z, the hole lapses and is no longer to be filled. Then the answer to "May the pump run?" is "no" (always). While this is open, the pump is running. The pump controller keeps it so. No statement of pump rules says that it is to stand. It stands on bare fact. Held about it: the tank: full in about 40 minutes at the present rate. What stands ends when the hole lapses.

The ledger records at 2027-03-03T14:41:00Z: lapsed, the span closed at 2027-03-03T14:40:00Z with no filling in force.
What stood until then: the pump is running, on bare fact.
```

## Release manifests and pins

A release manifest lists every file of `holeform/` with the sha256 of its bytes. There is one manifest for each release, named after the release. In the repository the manifests are in `releases/`, as `releases/hole-form-1.8.json`. The installed package carries the manifest of its own release in the package `holeform_releases`, beside `holeform`.

A program that depends on a particular release can keep a pin: a small JSON file that names the release and the sha256 of its manifest, and optionally a folder that holds the library. For release hole-form-1.8 a pin reads:

```
{"release": "hole-form-1.8", "release_sha256": "83e789310125929845f439d08302e4f9a936fa045a477dba083811b52d93b31e", "home": "../hole-form"}
```

The field `home` may be left out. A relative `home` is read from the folder that contains the pin file.

The library is read from one of three places, in this order:

1. the folder named by the environment variable `HOLE_FORM_HOME`, and no other place when it is set;
2. the folder named by the pin's `home`, when the pin has one and the folder is there;
3. the installed package, when `holeform_releases` is beside it. The package is found without being imported, so none of its code runs before its files have been checked.

A folder of the first two kinds holds `holeform/` and `releases/`. The check is the same in each place: the manifest must have the sha256 that the pin names, and every file that the manifest names must be there with the bytes that it names.

To check a pin from the command line:

```
python -B tools/check_pin.py path/to/pin.json
```

From code, `tools/check_pin.py` provides two functions. `verify(pin_path)` returns the place that holds the library when the pin holds. `load(pin_path)` checks the pin and imports `holeform` from that place. For a folder, the folder is put first on `sys.path` for the import and taken off again. For the installed package, `sys.path` is left as it is.

A check that fails raises `PinError` with a sentence that names the cause:

- the pin cannot be read;
- the library is in none of the three places;
- the manifest is absent or has another sha256;
- a file is missing;
- a file's bytes differ. `load` also refuses a `holeform` that has already been imported from somewhere else, and a package that does not say it is the release that the pin names.

A release that has been made is never rewritten. A change to any file under `holeform/` goes out as a new release with its own manifest, made with `python -B tools/make_release.py <name>`.
