# hole-form use cases

This document lists the situations in which the library is useful and says for each one which part of the library does the work and what the developer has to supply. The [guide](guide.md) explains the library itself, and the [specification](specification.md) gives the format in full.

## Summary

The use cases fall into three groups.

| Group | Use case | Main functions |
|---|---|---|
| Finding gaps in a decision function | An adaptive interview that avoids unnecessary questions | `find.facts`, `wrap.wrap` |
| | Existing decision code used as it is | `wrap.wrap`, `views.interface` |
| | An agent that fetches only the facts it needs | `find.facts`, `views.interface` |
| | A check on decision code for incompleteness | `find.facts`, `find.clashes` |
| | Test cases at thresholds | `cases.threshold_cases` |
| | Boundaries nobody declared | `cases.boundaries`, `cases.derived_cases` |
| | Tests for decision code that has none | `cases.boundary_map`, `cases.regression_cases`, `cases.rerun_cases` |
| | Two versions compared | `cases.differences` |
| | Other kinds of decision | `find.facts`, `wrap.wrap` |
| Filling gaps safely | A brief for a developer | missing computation, `harness.run` |
| | A language model that drafts answers | `fill.Desk`, `harness.run` |
| | Each gap sent to the person who can fill it | `hole["said"]`, `for_whom` |
| | A choice left to the person who has the say | choice, `fill.Desk` |
| | A deadline, and what follows if nobody answers | `time.wanted`, `times.standing`, `record.Ledger.lapse` |
| | An answer that goes stale | `time.good_for`, `record.Ledger.expire` |
| | Facts about a day or a month, chased by a date | `time.true_of`, `fill.Desk.offer`, `views.readiness` |
| | What holds while a matter is open | `meanwhile`, `views.readiness` |
| | Rules that are followed and never written, or written and not followed | `meanwhile`, `form.meanwhile_faults`, `words.meanwhile_said` |
| Managing a set of rules | An intake form, an API schema and agent tools generated from the rules | `views.interface` |
| | A measure of readiness before going live | `views.readiness` |
| | A record for audit | `record.Ledger` |
| | Rules built up from the questions actually asked | `views.readiness`, `find.facts` |
| | A common format for several engines | `form`, `engine.conform` |

We tried these use cases on a program that other people wrote without the library in mind: the SNAP screen of [OpenHand](https://github.com/fsecada01/openhand), an open-source benefits screener. Each use case below says what that trial showed. The folder [`examples/qa/`](../examples/qa/README.md) explains the method step by step on a small program of our own.

## Requirements

The use cases in the first group need a **decision function**. This is a function that takes the facts known so far and returns either an answer or "cannot tell". Three conditions apply:

- The facts are declared in advance, each with its name and the values it can take. An amount is declared with the thresholds that the rules use, with sample amounts or with a range and a step within which the library finds the amounts that change the answer.
- The function returns the same answer whenever it is given the same facts.
- The function accepts a set of facts in which some are absent.

The use cases in the second and third groups need an **engine**: a program that can say whether a proposed value, rule or repair closes a gap and whether it conflicts with anything. `wrap.wrap` makes a simple engine from a decision function. A program with its own reasoning implements the seven calls listed in the guide.

## Finding gaps in a decision function

The use cases in this group need only a decision function. The library questions the function from outside and reports what it finds.

### A live interview

**Situation.** A form, a chatbot or a call-centre script collects facts from a person in order to reach a decision. Most such scripts ask every question, including questions whose answers can no longer affect the outcome.

**Use.** After each answer, call `find.facts` with the facts known so far. It returns the facts that can still change the outcome, what each value of each would decide and the smallest groups of facts that settle the question. Ask for a fact from the smallest group and stop when the question is settled.

**What it does not claim.** A smallest group of facts that settles a question is not the same as the best order of asking. Facts differ in what they cost to obtain and in how likely each value is, and the library knows neither. `views.rank` orders the missing facts by the questions each would settle and by the groups it belongs to. That avoids questions that can no longer matter, and it is no proof that an interview is the shortest possible. A host that knows the cost of each fact can reorder the list.

**Speed.** The method `"proofs"` finds the groups from the cases in which the question is still open. In tests on generated functions with five deciding facts, it finished in a few hundredths of a second at 20, 40 and 80 unknown facts, using between 50 and 270 calls of the decision function. The method `"size"` did not finish within 200,000 calls at 20 unknown facts. The time for a real function depends on how long that function takes to run.

**What a trial on outside code showed.** The library was tried on OpenHand's SNAP screen. The screen answers as soon as three required facts are known and treats every fact not yet stated as "no".

- **An answer taken as final stops the interview too early.** The interview stopped after three questions, and for one of three invented applicants a fact *never asked* would have changed the answer.
- **The stability check asks on.** `find.stable` checks whether an answer would change if further facts were supplied, and an interview that uses it asks on until no group of further facts changes the answer.
- **Some amounts cannot be declared as thresholds.** For that applicant the amount at which the medical costs change the answer (216 dollars) is worked out by the screen from several inputs.
- **Ranges find them.** Each amount of the screen but the size of the household was declared by a range and a step with no threshold or sample of its own. The search found the amounts at which the answer changes in each state it visited.

The interview for that applicant then asked 11 questions and ended with the answer the screen gives for every fact the applicant holds, `likely_eligible`.

| Check | Calls |
|---|---|
| The last stability check for that applicant, stable over the amounts found | 408 |
| The last stability check for a second applicant, a parent in Ohio | 82,872 |
| Each check that found a change | 121 to 1,516, in under a fifth of a second |

**Limits met in the trial.**

- **Cost before the first answer.** Before the screen answers, each step of the interview uses the whole limit of 100,000 calls, which took 5 to 18 seconds a step. Showing that a fact never changes the answer takes one call for each state of the other facts, and the screen has one such fact.
- **"Stable" means stable over the amounts that halving found** in each state. Halving cannot show that no further change lies between two amounts that give the same answer.
- **One amount is varied at a time.** A change that needs two amounts to move together, where neither moves the answer while the other is unstated, is not seen.

This use case suits a decision function whose amounts can each be given a range and a step with a spread of starting amounts fine enough for the stretches in which its answers differ.

### Existing decision code

**Situation.** A team has decision code that works: an eligibility check, a pricing rule, an approval policy. The code answers when it has all the facts, and nobody has written down which facts it needs or when.

**Use.** Write a short adapter that calls the existing function and returns its result, mapping "unknown" to "cannot tell". Declare the facts it reads. `wrap.wrap` then gives the missing facts for any case, and `views.interface` gives the list of facts as a schema. The rules stay in the language and form they were written in.

### An agent that fetches only what it needs

**Situation.** An agent built on a language model has tools that fetch facts: a customer record, an order history, a credit check. Without guidance it either calls every tool or guesses.

**Use.** `views.interface` gives one tool description for each fact. `find.facts` says which few facts settle the question in hand. The agent is told to fetch those facts, and the decision is then made by the decision function with the facts fetched.

### A check on decision code for incompleteness

**Situation.** Decision code often has cases its authors did not think of. Such a case usually shows up in production when a real person meets it.

**Use.** The search reports three things about the code itself:

- **Cases the code cannot decide.** A question that stays open whatever facts are supplied is reported as a missing rule with the class of cases concerned. This is a branch the code does not handle.
- **Inputs that never matter.** A declared fact that cannot change any outcome is not reported as missing in any state. Comparing the declared facts with the facts ever reported shows inputs the code reads and ignores.
- **Rules that conflict.** Given a function that says whether a set of statements can all hold, `find.clashes` returns the smallest conflicting sets and, for each, what withdrawing each member would leave.

These checks can run in a test suite so that a change to the rules which opens a gap fails before release.

### Test cases at thresholds

**Situation.** Rules with amounts go wrong most often at the boundary: "at least 730 days" coded as "more than 730 days".

**Use.** `cases.threshold_cases` takes the thresholds a rule uses and returns the cases just under, at and just over each, with the value the rule's own comparison fixes for each case. The cases can be used to test any function, with or without the rest of the library.

### Boundaries nobody declared

**Situation.** Decision code often compares an amount that it works out from several inputs: a net income after deductions, a price after a discount and a voucher. The amount of each input at which the answer changes depends on the other inputs, and it is written in no table. Nobody can declare it in advance, and a search that tries only declared amounts never meets it.

**Use.**

- `cases.boundaries` takes the decision function, the facts held and one amount with a range and a step. It calls the function at starting amounts spread over the range and halves every gap whose ends give different answers until the two amounts of each boundary are *one step apart*. Each boundary comes with its two cases and the answers the function gave.
- `cases.derived_cases` does the same for a threshold on the worked-out amount itself, given the developer's function that works it out.
- An amount declared to the search by a range and a step has its boundaries found in each state the search visits, so an interview asks for it where it can change the answer.

**What the trial showed.** On the benefits screener, `cases.boundaries` found the change for the applicant at medical costs of 216 dollars, from the declared range of 0 to 10,000 dollars, in 19 calls and 0.14 s. No amount was supplied by hand.

### Tests for decision code that has none

**Situation.** Much decision code has no tests, or tests written at round amounts that miss the points where the code changes its answer. Nobody notices when a later edit moves one of those points.

**Use.** `cases.boundary_map` finds the boundaries along each amount declared by range in each of a list of states chosen by the developer. `cases.regression_cases` turns the cases either side of each boundary into a stored set of plain JSON, the same bytes on every run, which can be kept beside the code. `cases.rerun_cases` runs the stored set against the function as it now is and names each case whose answer has changed. On generated functions, a boundary moved by one step was caught by the cases either side of it and by no others.

**What the trial showed.** The map of the screener along income, for household sizes 1 to 9 in Ohio, in 27 states, found 36 boundaries in 848 calls and under a second. It holds every gross income limit of the screener's own table to the cent. It also holds 18 boundaries at amounts that appear in none of the screener's tables, such as the income at which a household of one with an elderly member passes from `likely_eligible` to `undetermined` (1,933.75 to 1,933.76 dollars).

### Two versions compared

**Situation.** A rule is rewritten, or code is ported to another language or framework, and the new version should give the same answers as the old one.

**Use.** `cases.differences` makes a boundary map of each version over the same facts and states, puts every case of either map to both and returns the cases where the two give different answers. Each case it returns can be checked by calling both versions directly. It was tested on generated pairs of functions that differed in one planted respect: a boundary moved, "at least" changed to "more than", or an input ignored. It returned at least one such case for every pair. It returned none for pairs that were the same function written two ways.

### Other kinds of decision

The search does not depend on what the decision is about. It applies wherever a function goes from facts to a decision:

| Setting | Question asked | Facts |
|---|---|---|
| Triage | Which queue does this case go to? | Symptoms, history, urgency |
| Access control | May this user perform this action? | Role, resource, context. The missing facts are what must still be established |
| Pricing and discounts | Which price applies? | Customer type, quantity, dates |
| Diagnosis | Which fault is this? | Observations and test results. The search gives the next test worth running |
| Deployment gates | May this release go out? | Test results, approvals, change windows |
| Compliance checks | Does this transaction need review? | Amount, parties, jurisdiction |
| Configuration | Is this configuration valid? | Settings. A conflict is reported as a clash |

## Filling gaps safely

The use cases in this group concern what happens once a gap is known: who is asked, what they are sent and how their answer is checked before it is used.

### A brief for a developer

**Situation.** A rule calls for a calculation that nobody has written, such as whether a tenancy ran two years or more.

**Use.** The gap is reported as a missing computation. It states what the function returns, its inputs, the thresholds the rules use, the test cases around those thresholds and the checks the function must pass. A developer writes the function against that brief. `harness.run` tests the function against the same cases and checks, and the function supplies values only after a named developer has registered it.

### A language model that drafts answers

**Situation.** A language model can draft a missing rule or write a missing function quickly. Its output cannot be used unchecked.

**Use.** The model is given the hole, the sentence addressed to the relevant person and the earlier proposals that were refused with the reasons. Its reply is read for three fields only. The engine checks whether the proposal closes the gap and whether it conflicts with anything. A rule, a repair or a function then waits until a named person confirms it. The test cases for a function come from the rules, so the model does not write its own tests.

### Each gap sent to the person who can fill it

**Situation.** When a system cannot decide, the person who notices is rarely the person who can fix it.

**Use.** Each hole names who can fill it: the holder of the case for a missing fact, the developer for a missing calculation and the owner of the rules for a missing rule or a conflict between rules. `hole["said"]` holds a sentence written for each of them. The holder is told what each possible answer would decide. The developer is given the contract and the test cases. The owner is asked what the rule should be or which of two readings is meant.

### A choice left to the person who has the say

**Situation.** The rules allow more than one course in a case, such as sending an order by road or by air, and leave the choice to someone. Systems usually pick one silently, or stop with nothing said about who should decide.

**Use.** The engine reports a choice. It names the courses, what each would settle, anything it holds about each such as a cost, the statements that leave them open and the person who has the say. A choice made by that person is used at once, and a choice proposed by anyone else, a model or a program among them, waits for that person's confirmation. The library states the choice and records it. It does not weigh one course against another.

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

### A deadline, and what follows if nobody answers

**Situation.** A fact or a decision is wanted by a date, and the rules say what happens if it does not come: an offer lapses, a default applies, or the matter is simply late.

**Use.** The hole carries the span in which a filling is wanted and says whether, at its close, the hole stays wanted or lapses, with what a lapse settles. `views.readiness` given the present date lists what is due, soonest first, and which holes are late or lapsed. A proposal after a lapse is refused, and `record.Ledger.lapse` records the lapse once. The present date is always given by the host.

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

### An answer that goes stale

**Situation.** Some answers are good for a time only, such as a credit check valid for 30 days or a licence held on a given day.

**Use.** The hole says which time the fact is to be true of and how long an answer stays good. Each value says the time it is true of, and the ledger records until when it is good. `record.Ledger.expire` closes the answers that have gone stale and returns the holes to reopen, as a withdrawal does.

**Question:** A credit check of 3 March is good for 30 days. When does the loan have to ask for a new one?

```python
from holeform import fill, find, record

FACT = "the credit check is clear"
hole = find.facts(lambda facts: {"so": "yes", "not so": "no"}.get(facts.get(FACT)),
                  [{"name": FACT, "takes": "so or not so"}], "May the loan be paid out?", piece="loans",
                  case="loan 77", time={FACT: {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses",
                                                          "if_unfilled": []},
                                               "true_of": None,
                                               "good_for": {"amount": "30", "unit": "day"}}})["holes"][0]


class Engine:
    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "loans", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
life = fill.Desk(Engine(), ledger, isolate=False).offer(
    {"form": "proposal/1", "for": hole["key"], "returns": "value", "cost": None,
     "content": {"value": "so", "source": "the bureau", "at": "2027-03-03"},
     "by": {"role": "holder of the case", "what": "source", "name": "the bureau", "version": None}},
    hole, [hole["key"]], "2027-03-03T09:00:00Z", on="2027-03-03")
print("Good until", ledger.good_until(life.filling))
for day in ("2027-04-02", "2027-04-03"):
    print("Holes to reopen on %s: %d" % (day, len(ledger.expire(day, when=day + "T09:00:00Z"))))
print("A lapse is recorded:", record.Ledger().lapse(hole, "2027-03-06", when="2027-03-06T09:00:00Z") == 1)
```

It prints:

```
Good until 2027-04-02
Holes to reopen on 2027-04-02: 0
Holes to reopen on 2027-04-03: 1
A lapse is recorded: True
```

**Answer:** On 3 April. The check is still good on the 2nd, and expiring the ledger the day after gives back the hole to ask again.

### Facts about a day or a month, chased by a date

**Situation.** Some facts are about one day, such as who held the keys on the last of the month. Some are about every day of a month. Somebody has to chase them, notice an answer about the wrong day, and ask again when an old answer has run out.

**Use.** The program below puts the parts of time together. `true_of` asks about a moment, some day of a span or the whole of it. `Desk.offer(on=)` takes an answer on a day, and `views.readiness(on=)` lists what is due. `Ledger.expire` closes answers that have run out, and `Ledger.lapse` records that a hole's time passed. `times.later`, `times.compare` and `times.parse` work with dates from elsewhere. *Limitation:* you pass every day in, and a date is never compared with a date and time.

**Question:** Three facts are asked about March: on its last day, on some day, and on every day. On 3 April, what is late, which answers count, and when do they run out?

```python
from holeform import fill, find, record, times, views

MARCH = {"from": "2027-03-01", "until": "2027-03-31"}
FACTS = {"the keys were handed back": {"at": "2027-03-31"}, "the meter was read": {"within": MARCH},
         "the flat was insured": {"throughout": MARCH}}
LATE = {"from": None, "until": "2027-04-02", "at_close": "stays wanted", "if_unfilled": None}
LAPSES = {"from": None, "until": "2027-04-05", "at_close": "lapses", "if_unfilled": []}
TIME = {name: {"wanted": LATE if name == "the meter was read" else LAPSES, "true_of": true_of,
               "good_for": {"amount": "30", "unit": "day"}} for name, true_of in FACTS.items()}


def settled(facts):
    values = [facts.get(name) for name in FACTS]
    return "no" if "not so" in values else "yes" if values == ["so"] * 3 else None


class Engine:
    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "lettings", "version": "1", "internal_patterns": [], "statement_form": "words"}


holes = find.facts(settled, [{"name": name, "takes": "so or not so"} for name in FACTS], "Is March settled?",
                   piece="lettings", case="flat 9", time=TIME)
for row in views.readiness(holes, on="2027-04-03")["due"]:
    print("On 3 April, %s: %s" % (row["stands"], row["hole"].split(": ")[1]))

ledger = record.Ledger()
desk = fill.Desk(Engine(), ledger, isolate=False)
for hole, days in zip(holes["holes"], ({"at": "2027-03-30"}, {"at": "2027-03-12"}, MARCH)):
    life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "value", "cost": None,
                       "content": dict({"value": "so", "source": "the file"}, **days),
                       "by": {"role": "holder of the case", "what": "source", "name": "the file", "version": None}},
                      hole, [hole["key"]], "2027-04-03T09:00:00Z", on="2027-04-03")
    print("%s: %s" % (hole["thing"], life.reason or "good until " + ledger.good_until(life.filling)))
print("To reopen on 12 April:", len(ledger.expire("2027-04-12", when="2027-04-12T09:00:00Z")))
print("Lapsed, on line:", ledger.lapse(holes["holes"][0], "2027-04-06", when="2027-04-06T09:00:00Z"))
print("30 days after 12 March:", times.later("2027-03-12", "30", "day"), times.parse("2027-04-11")[2])
print("15:30 in London is after 17:00 in Jerusalem:",
      times.compare("2027-04-05T15:30:00+01:00", "2027-04-05T17:00:00+03:00") == 1)
```

It prints:

```
On 3 April, late: "the meter was read"
On 3 April, wanted: "the keys were handed back"
On 3 April, wanted: "the flat was insured"
the keys were handed back: the value is true of 2027-03-30, and the hole asks for 2027-03-31
the meter was read: good until 2027-04-11
the flat was insured: good until 2027-04-30
To reopen on 12 April: 1
Lapsed, on line: 8
30 days after 12 March: 2027-04-11 (2027, 4, 11)
15:30 in London is after 17:00 in Jerusalem: True
```

**Answer:** On 3 April the reading is late and still wanted, and the other two are wanted until the 5th. The answer about the keys is of the wrong day and is not taken, so its hole lapses. The reading of 12 March is good until 11 April, and its hole opens again the day after.

### What holds while a matter is open

**Situation.** A matter is "not settled", and meanwhile somebody has the money, the pump is running or the licence is being honoured. Often no rule says so, and nobody notices that a rule is being followed.

**Use.** The hole carries `meanwhile`: what stands, who keeps it so, on which of three grounds (a stated rule, a general rule or bare fact), and whether the case shows it. The person asked and the owner of the rules read it in the hole's sentences. `views.readiness` counts the grounds and lists first what departs from its rule. A meanwhile on bare fact shows the owner a rule that was never written. `record.Ledger` keeps what stood when the matter was settled or lapsed. The library does not work out what stands and does not judge it.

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

### Rules that are followed and never written, or written and not followed

**Situation.** An owner of rules wants to know what is really done while matters are open: which practices have a rule, which have none, and which rules are being broken.

**Use.** The program below shows the five things a hole can say of what stands: a stated rule, a general rule, bare fact, that nothing held says, and that it was not worked out. `in_fact` and `instead` say whether the case shows it. `bears_on` carries a cost or a harm. `form.meanwhile_faults` checks the field, and `words.meanwhile_said` gives its sentences. *Limitation:* the library passes these on. It does not find or judge them.

**Question:** Five facts are missing for one flat. While each is, what stands, and by whose rule?

```python
from holeform import find, form, record, views, words


def field(**given):
    return dict({"what_stands": None, "kept_by": None, "ground": None, "stated_in": [], "in_fact": "not known",
                 "instead": None, "bears_on": []}, **given)


def rule(number, text):
    return [{"what": "statement", "piece": "deposits", "number": number, "text": text}]


HELD = "the agent holds the deposit"
MEANWHILE = {
    "the report shows damage": field(what_stands=HELD, ground="stated rule", in_fact="so",
                                     stated_in=rule(3, "Until the report comes, the agent holds the deposit.")),
    "the rent is paid": field(what_stands=HELD, ground="general rule", in_fact="not so",
                              instead="the landlord has it",
                              stated_in=rule(5, "While anything is open, the agent holds the deposit.")),
    "the new address is known": field(what_stands="letters go to the flat", ground="bare fact", in_fact="so",
                                      bears_on=[{"what": "letters returned", "value": "3 a week"}]),
    "the keys are back": field(),
    "the meter is read": {"not worked out": "the supplier does not say"},
}


def settled(facts):
    values = [facts.get(name) for name in MEANWHILE]
    return "no" if "not so" in values else "yes" if values == ["so"] * 5 else None


assert not any(form.meanwhile_faults(m, ["deposits"]) for m in MEANWHILE.values())
for m in MEANWHILE.values():
    print("-", words.meanwhile_said(m, True, pieces=["deposits"]))
holes = find.facts(settled, [{"name": name, "takes": "so or not so"} for name in MEANWHILE], "Is it settled?",
                   piece="deposits", case="flat 9", meanwhile=MEANWHILE)
report = views.readiness(holes)
print("Listed first:", report["meanwhile"][0]["hole"].split(": ")[1])

ledger = record.Ledger()
hole = holes["holes"][0]
n = ledger.append("proposed", hole, "2027-03-02T09:00:00Z", content={}, proposed_by={"role": "owner", "name": "Dana"})
ledger.append("accepted", hole, "2027-03-02T09:00:00Z", filling=n, accepted_by={"confirmation": "not required"})
print("What stood until the report came:", ledger.entries[-1]["meanwhile"]["what_stands"])
```

It prints:

```
- While this is open, the agent holds the deposit. It is to stand by statement 3 of deposits: "Until the report comes, the agent holds the deposit." The case shows that it does stand so. No date is set, so it stands for as long as this is open.
- While this is open, this is to stand: the agent holds the deposit. No statement speaks of this by name. It is to stand by statement 5 of deposits, which covers it as one of a kind: "While anything is open, the agent holds the deposit." The case shows otherwise: the landlord has it. No date is set, so this is to stand for as long as the matter is open, and the case shows that it does not.
- While this is open, letters go to the flat. No statement of deposits says that it is to stand. It stands on bare fact. Held about it: letters returned: 3 a week. No date is set, so it stands for as long as this is open.
- Nothing held says what stands while this is open: no statement of deposits speaks of it, and the case does not say.
- What stands while this is open is not worked out: the supplier does not say.
Listed first: "the rent is paid"
What stood until the report came: the agent holds the deposit
```

**Answer:** By a rule for the report, which is kept. By a general rule for the rent, which is broken, and that comes first in the list. By nobody's rule for the letters. For the keys nothing is held, and for the meter it was not worked out. The ledger keeps what stood until the report came.

## Managing a set of rules

The use cases in this group concern a set of rules as a whole: what a host has to collect for it, how near it is to being usable and what record it leaves.

### An intake form, an API schema and agent tools generated from the rules

**Situation.** The form that collects facts and the rules that use them are usually written separately, and they drift apart. The form asks for facts the rules no longer use, and the rules come to need facts the form never asks for.

**Use.** `views.interface` takes what a set of rules needs for its questions, reported with no case supplied, and returns the facts a host system must collect. It gives them as a table, as a JSON Schema for a form or an API and as tool descriptions for an agent. All three are generated from one list, and each fact is traced to the rules that need it.

### A measure of readiness before going live

**Situation.** A team has to decide whether a new set of rules is ready to be relied on.

**Use.** `views.readiness` takes the questions the rules must answer and reports how many gaps remain, of which kinds, which questions each gap blocks, who has to act and which single filling would unblock the most. The count falls as gaps are filled.

### A record for audit

**Situation.** In lending, insurance, benefits and tax, an organisation may have to show afterwards what a decision rested on, including anything that was supplied or decided along the way.

**Use.** `record.Ledger` records each proposal, what the engine checked, who confirmed it and when. Withdrawing a filling states which gaps reopen, and `record.check_reopening` compares that with what the engine then finds. A filling made against an earlier version of the rules is listed as needing to be checked again.

### Rules built up from the questions actually asked

**Situation.** Writing a complete set of rules before any use is slow, and much of the effort goes on cases that never arise.

**Use.** Start with a small set of rules and the questions that real cases raise. Each gap shows what to add next, and the readiness report shows how much remains for the questions asked so far.

### A common format for several engines

**Situation.** An organisation has more than one program that reasons with rules, and each reports what it lacks in its own way.

**Use.** Each program reports its gaps in the format this library defines. A filler written once, such as a form put to a person or a function behind the harness, then serves all of them. `engine.conform` checks that a program uses the format correctly.

## Limitations

- **An answer given early is final only by default.** With the default `settle="answered"` the search takes any answer as final. `find.stable` and the option `settle="stable"` check whether an answer would change. Showing an answer stable takes one call for each state reached from what is known, so on a large function the check can stop at its limit with the answer shown neither stable nor changed. The option `settle="stable"` has this cost for every stable answer it meets, and on OpenHand's screen it spent the whole limit before it could report a hole.
- **Some results take one call for each state.** Two results cannot be had more cheaply than one call for each state or set concerned. The first is that a fact never changes the answer. The second, for a function that changes a settled answer, is that every way has been found. The search finds the facts that matter early and reports what it confirmed. Where the limit comes first, a limit notice names what remains.
- **A gap is found only among declared facts and asked questions.** A fact the developer did not declare, or a question nobody asked, produces no report.
- **A report is as reliable as the function that was questioned.** If the decision function is wrong, the gaps found for it describe that wrong function.
- **Each call of the search costs one call of the decision function.** A few hundred calls of a slow function take a long time.
- **Amounts are tried only where the declaration allows.** An amount declared with thresholds or samples is tried at those amounts. An amount declared by a range and a step is tried at amounts on its grid, found by halving.
- **Halving cannot show that no further boundary exists between two amounts that give the same answer.** The answer may change and change back inside such a gap. A result lists the gaps it did not examine and makes no claim about them. A gap whose ends differ may also hold more boundaries than halving finds.
- **One amount is varied at a time with the others held.** A change that needs two amounts to move together is not seen where neither moves the answer while the other is unstated. On generated functions, an interview with amounts declared by range ended with the wrong answer in 1 of 600 cases for this reason.
- **Each boundary costs calls.** A search makes the starting amounts plus at most one call for each halving that the range and step imply, for each boundary found. Under the finder these searches are made again in each state visited.
- **A comparison of two versions tries only their boundary cases.** Two versions that differ only away from both versions' boundaries are not told apart.
- **The method `"proofs"` gives way to the method `"size"`** when a function's answer changes back after being settled.
- **Time is worked out at the moment the host gives.** The library does not read the clock. A date and a date with a time are not compared with each other, so a ledger that holds both is expired once in each notation.
- **What stands meanwhile is as the engine reports it.** The library does not find it, judge it or order the gaps by it.
- **A filling can pass every test and still be the wrong rule.** The tests detect a conflict and an unclosed gap. A named person has to confirm that a rule says what its owner meant.

Copyright © 2026 Edward Chalk (edward.chalk@sapientronic.ai). Released under the MIT licence; see [LICENSE](../LICENSE).
