# hole-form

**hole-form is a standardised representation of a system's knowledge deficits, together with the means of discovering them, communicating them, resolving them and recording them.**

A program that decides things by rule is often short of something it needs: a fact about the case, a calculation or a rule. Most programs treat that as an error, an empty value or a silent default. hole-form treats it as a structured object, called a **hole**, which says what is missing, which questions are waiting for it, who can supply it and how an answer will be tested. The object can be passed between systems, answered by whoever is able to answer it, checked and recorded.

In conventional software, interfaces are defined through which systems communicate *what they know*. With holes, interfaces can be derived through which systems communicate **what they do not know**.

## Where to start

| If you are | Start with | Then |
|---|---|---|
| **A developer** who wants to try it | The [Quickstart](https://github.com/pcoz/hole-form/blob/main/docs/quickstart.md), five minutes | The [Guide](https://github.com/pcoz/hole-form/blob/main/docs/guide.md) |
| **An architect** weighing the idea | The book, [Holes as Values](https://github.com/pcoz/hole-form/blob/main/ebook/index.md) | The [Specification](https://github.com/pcoz/hole-form/blob/main/docs/specification.md) |
| **An analyst** asking what it is good for | The [Use cases](https://github.com/pcoz/hole-form/blob/main/docs/use-cases.md) | The programs in `examples/` |

## New in 1.7 and 1.8

A hole can now say three more things. Each is optional, and a hole without them is as it was.

### By when an answer is wanted (1.7)

A hole can carry a date. When it passes, the hole is late and still wanted, or it lapses. An answer can be good for a time only. This serves an offer that runs out, or a licence that has to be held on the day. *Limitation:* the library does not read the clock. You pass the present day in.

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

### Who has to choose (1.7)

Sometimes the rules allow two courses and leave the choice to somebody. The hole names the courses and the person who has the say. A program may only point to a listed course. *Limitation:* the library states the choice and records it. It does not weigh one course against another.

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

### What stands meanwhile (1.8)

While a matter is open, somebody holds the money or the goods. A hole can say what stands, who keeps it so, and on what ground: a rule that speaks of this matter, a general rule, or bare fact, which means that no rule looked at says it should be so. *Limitation:* the library carries what stands and the ground it is given. It does not find either, and it passes no judgement on them.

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

[`examples/`](https://github.com/pcoz/hole-form/blob/main/examples/README.md) has a program for each and one that uses all three on a single deposit. The guide shows every part with its output:

| To do this | Use | Shown in the guide |
|---|---|---|
| Ask about a moment, some day of a span, or the whole of it | `true_of` with `at`, `within` or `throughout` | [The day an answer is true of](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#the-day-an-answer-is-true-of) |
| Offer an answer on a given day | `Desk.offer(on=)` | [The day an answer is true of](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#the-day-an-answer-is-true-of) |
| List what is due, late or lapsed | `views.readiness(on=)` | [What is due, late and lapsed](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#what-is-due-late-and-lapsed) |
| Close answers that have gone stale | `Ledger.expire`, `Ledger.good_until` | [Time in a hole](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#time-in-a-hole) |
| Record that nobody answered in time | `Ledger.lapse` | [A choice that nobody makes](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#a-choice-that-nobody-makes) |
| Work with dates from elsewhere | `times.compare`, `times.parse`, `times.later` | [Comparing two instants](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#comparing-two-instants) |
| Tell a stated rule from a general rule, bare fact, nothing held and not worked out | `ground` | [The five shapes](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#the-five-shapes) |
| Check what stands before you report it | `form.meanwhile_faults` | [Checking the field outside a hole](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#checking-the-field-outside-a-hole) |
| See what stood when a matter was settled | the ledger's copy of what stood | [What stood, in the ledger](https://github.com/pcoz/hole-form/blob/main/docs/guide.md#what-stood-in-the-ledger) |

## Installation

```
pip install hole-form
```

The package is imported as `holeform`. It needs Python 3.10 or later and uses only the standard library.

## Example

The quickest thing to try needs only a function you already have. A shop's delivery charge depends on three facts:

- **the delivery zone**;
- **whether the customer is a member**;
- **the order total**.

The function `charge` below decides whether a charge is owed and returns `None` when it cannot tell. It was not written to say what it is missing. The finder works that out by calling it, and the list of what is missing shrinks as the facts of an order arrive.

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

Four things are worth noticing:

- **The function was not changed.** The finder called it with different facts filled in and worked out which of them could still change the answer.
- **"Cannot tell" is an answer.** At each step the program knows that it does not yet know, and it knows what it is waiting for.
- **The case has a name.** `case="Order 123"` gives each hole the same identity as the order develops. Without a name the library identifies the case by the facts known so far, and a hole's key then changes as facts arrive.
- **Each missing fact is a hole.** Besides its name, each one carries the sentence that asks a person for it, what each of its values would decide, and the cases that show it matters. The [Quickstart](https://github.com/pcoz/hole-form/blob/main/docs/quickstart.md) goes through them.

**An answer already given is taken as settled by default.** Here `charge` says "cannot tell" until it has what it needs. A function that answers early, on an assumption about a fact nobody stated, is a different matter, and it is where the library is most useful: `find.stable`, or the option `settle="stable"`, investigates whether supplying further facts could change an answer the function has already given.

## Introduction

Some programs answer questions by applying written rules to the facts of a case:

- a tenancy system decides whether a landlord may keep part of a deposit;
- a claims system decides whether a claim is covered;
- a benefits screener decides whether a household is likely to be eligible.

Sooner or later such a program meets a question it **cannot answer**, usually for one of five reasons:

1. **A fact is missing.** Something about the case was never supplied.
2. **A calculation is missing.** The rules call for a calculation that was never written.
3. **A rule is missing.** The rules do not cover the situation.
4. **Two rules clash.** They contradict each other.
5. **A choice is open.** The rules allow more than one course in the case and leave it to someone to choose.

Most programs handle this badly. They return an error or a vague "unable to determine", and somebody has to work out what went wrong. The person who could have fixed the problem in a minute, such as the tenant who knows when the notice was given, is *never asked*.

A second kind of program is worse off. It gives an answer every time, and nobody can tell which of its answers rest on a fact that was never asked for.

> **A short book, [Holes as Values](https://github.com/pcoz/hole-form/blob/main/ebook/index.md), explains the idea in full:** where it comes from, what a standard form for missing knowledge provides, and the kinds of system that can be built on it. The sections below are a summary.

## Holes

In several programming languages a programmer can leave part of a program unwritten and mark the place. The compiler calls the gap a **hole**, says what would fit there and checks whatever is put in it.

**hole-form applies the same idea to a program that makes decisions.** When such a program meets a gap in what it knows while answering a question, it writes a short report of it. That report is a hole, and it states:

- **what is missing** in the words of the rules;
- **which questions are waiting** for it;
- **who is able to supply it**;
- **how a proposed answer will be tested**;
- where it matters, **by when it is wanted**, what follows if nothing comes, and how long an answer stays good;
- where it is known, **what stands while it is open**, who keeps it so, and whether anyone ever said that it should.

A hole is kept apart from a search that has not finished. A program that ran out of time before it could tell whether something is missing reports a **limit notice**, so that an unfinished search is never read as missing knowledge or as a complete answer.

![The life of a hole: a question the engine cannot answer becomes a hole, a proposal is checked, and the filling is recorded](https://raw.githubusercontent.com/pcoz/hole-form/main/docs/images/life-of-a-hole.svg)

## Capabilities

Missing knowledge can be represented in any language, with empty values, errors, result types, validated forms and workflow tickets. What a conventional system lacks is **one abstraction centred on what is missing**. Each team assembles the pieces for itself, and they rarely fit together across systems. A standardised hole supplies that abstraction.

### A request for knowledge as one unit

**A hole is a request for knowledge that can be passed from one system to another.** When an answer comes back it is recorded against the same hole, so the request and the information supplied for it **form one logical unit under one key**.

The key identifies *the missing knowledge itself*. It is worked out from the content of the hole, so it means the same to every system that handles it, and the same gap raised twice has the same key. This holds where the host gives each case a consistent name. A case that is not named is identified by the facts known so far. No correlation identifier has to be invented for each exchange of messages, and the reason for a request does not have to be rebuilt afterwards from logs, because the hole lists the questions that are waiting for it.

![A request and a reply sent as separate messages, beside a hole that carries the request and what was supplied for it as one unit](https://raw.githubusercontent.com/pcoz/hole-form/main/docs/images/passing-a-hole.svg)

### Self-routing

Every message between systems raises the question **"who can answer this?"** A hole carries the information needed to decide that: what kind of thing is missing, who is able to supply it, and the rules and the case concerned. The engine that raises a hole therefore *does not need to know* which particular system or person will supply the answer.

- A hole can be **sent** by a host to the party it names: the holder of the facts, the owner of the rules, a developer, or for a choice the person who has the say.
- A hole can be **claimed** by a party that asks itself *"ought I to be able to furnish this?"* and offers an answer.

The hole settles **who should answer in kind**. Where that party is found, whether it holds the particular case and whether it may disclose the answer are for the host and the suppliers to settle, and a host keeps a short table for the purpose.

### Loose routing between systems

The systems that raise holes and the systems that answer them are joined by the format of a hole:

- the engine addresses nobody;
- the answer may come from more than one place, and several parties can be asked at once;
- a new source of answers can be added without changing the engines that raise holes;
- nothing has to be running at the same time, because a hole is data and can wait.

The library supplies the unit and leaves the carrying to the host. Any queue, bus, database or inbox can carry a hole.

### Hard-coded decisioning and workflow

A business rule is usually one line. The system around it is long, because the rule is surrounded by code that exists only to cope with not knowing something: presence checks, defaults, lists of required fields, the order of questions, handling of "unable to determine", routing and escalation, state kept while waiting, workflow charts, boundary tests and audit logging.

Every one of these is a hand-written answer to a single question: **what do we still need, from whom, and what do we do until we have it?** It is answered by hand, in advance and for every path, because the program cannot answer it.

**Once a program can say what it lacks, that question is answered by the program for each case as it arises.** The surrounding structure reduces to one loop: answer what can be answered, report holes for the rest, send each hole to who can fill it, and try again until the question is settled or the program reports why it cannot proceed.

Much of what is implemented as workflow is *not inherently procedural*. It is the management of incomplete knowledge, expressed procedurally because the system has no other means of representing what it lacks.

![Ten kinds of code written by hand around a rule, beside a loop in which the rule reports what is missing and each hole goes to who can fill it](https://raw.githubusercontent.com/pcoz/hole-form/main/docs/images/code-around-a-decision.svg)

- **The rule is stated once.** The parts of forms, question orders and behavioural tests that depend on the decision are derived from it.
- **Each case takes its own path.** A case nobody foresaw is asked only for what it needs.
- **A change to a rule is a change to a rule.** The structure around it follows.

Structure that exists because *the order of events matters* remains: an order the law requires, a payment that cannot be undone, a deadline, what to do when nobody answers. A hole can state part of this, the span in which a filling is wanted and what a lapse settles, and the library records a lapse and an answer that has gone stale. What follows from them is still decided by the engine and the host. Tests of whether the rule is the right rule also remain. The book's chapter [Hard-coded decisioning and workflow](https://github.com/pcoz/hole-form/blob/main/ebook/chapters/05_hard_coded_decisioning_and_workflow.md) sets out the argument and its limits.

### What a check establishes

Every answer is checked against its hole, and it matters what that check does and does not establish.

| Property of an answer | Established by hole-form? |
|---|---|
| It has the right form and an allowed value | Yes |
| It closes the gap | Yes, by the engine's own check |
| It is consistent with what the engine already holds | Yes, by the engine's own check |
| Where it came from | Recorded as the source states it |
| That the source is who it says it is | No. This is for the host |
| That an externally supplied fact is **true** | No |

A value from a named source or from the holder of the case is accepted without a second person's confirmation. A rule, a repair or a piece of code always needs a named person to confirm it. A host therefore decides *which sources it accepts for which facts*.

The book's chapters [Holes as values](https://github.com/pcoz/hole-form/blob/main/ebook/chapters/03_holes_as_values.md) and [Passing a hole](https://github.com/pcoz/hole-form/blob/main/ebook/chapters/04_passing_a_hole.md) set all of this out in full.

## Functions

The library does five things with holes:

1. **It defines the format** of a hole and checks that each one is well formed.
2. **It writes the sentence** that asks a person for what is missing.
3. **It tests a proposed answer.** For proposed code this means running it against test cases taken from the rules.
4. **It keeps a record** of each answer that was accepted, who proposed it and who confirmed it.
5. **It finds the holes** of a program that can answer a question from a set of facts.

### Finder

The fifth function is for a common situation. Many programs can answer a question when they are given the facts and *cannot say which facts they lack*. Given a decision function and a declaration of its possible inputs, the finder investigates which missing inputs can affect its answers and identifies the cases in which the function cannot reach a decision. It reports:

- each fact that could change the answer;
- what each value of that fact would decide;
- the smallest groups of facts that would settle the question whatever values they take.

It can also:

- check whether an answer the program has already given could still change once the remaining facts are supplied;
- find the amounts at which the program's answer changes, including amounts the program works out from several inputs.

A hole found by calling a function is as reliable as that function.

![The finder calls a decision function many times and reports missing facts, ways, missing rules and a limit notice](https://raw.githubusercontent.com/pcoz/hole-form/main/docs/images/finder.svg)

### Engine

The library does not apply rules or answer questions itself. The program that uses it does that and also decides whether a proposed answer is acceptable. In this document that program is called **the engine**. A program that has only a decision function becomes an engine with one call, `wrap.wrap()`.

### Dates in full

The program below puts the parts of time together. `true_of` asks about a moment, some day of a span or the whole of it. `Desk.offer(on=)` takes an answer on a day, and `views.readiness(on=)` lists what is due. `Ledger.expire` closes answers that have run out, and `Ledger.lapse` records that a hole's time passed. `times.later`, `times.compare` and `times.parse` work with dates from elsewhere. *Limitation:* you pass every day in, and a date is never compared with a date and time.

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

### What stands meanwhile in full

The program below shows the five things a hole can say of what stands: a stated rule, a general rule, bare fact, that nothing held says, and that it was not worked out. `in_fact` and `instead` say whether the case shows it. `bears_on` carries a cost or a harm. `form.meanwhile_faults` checks the field, and `words.meanwhile_said` gives its sentences. *Limitation:* the library passes these on. It does not find or judge them.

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

## Architectures

Once every gap is reported in the same form, several kinds of system can be built around it.

![hole-form sits between engines and the people, host systems, agents, language models, developers and auditors that deal with what is missing](https://raw.githubusercontent.com/pcoz/hole-form/main/docs/images/architecture.svg)

| Architecture | What a hole does in it |
|---|---|
| **Interviews** | The interview asks only for facts that could still change the outcome, and stops when the question is settled |
| **Language models and agents** | A model drafts a rule or a function and never decides. An agent fetches only the facts a question needs |
| **Forms, schemas and tools** | The facts a host system has to collect are generated from the rules, as a JSON Schema or as tool descriptions |
| **Existing decision code** | A program is examined from outside as it stands: the facts it lacks, the boundaries nobody wrote down, tests for code that has none |
| **Briefs for developers** | A missing calculation becomes a brief with inputs, thresholds and test cases |
| **Readiness and audit** | What still blocks each question, who has to act, and who proposed and confirmed each answer |
| **Several engines** | Different engines report what they are missing in one format |

The book's chapter [Architectures](https://github.com/pcoz/hole-form/blob/main/ebook/chapters/06_architectures.md) describes each of these, and the [use cases](https://github.com/pcoz/hole-form/blob/main/docs/use-cases.md) give the functions that do the work.

## Limitations

Two limitations apply to any use of holes, and the library prints both with every view and every acceptance (`holeform.LIMITS`).

1. **Holes depend on what was written and what was asked.** An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
2. **A filling can pass every test and still be the wrong rule.** The tests detect a conflict and a gap that has not been closed. They cannot tell whether a rule says what its owner meant, which is why a named person has to confirm it.

Six more apply to particular parts of the library.

- **The finder reports what the function as written is missing.** If a requirement was never implemented, the function holds no trace of it, and the finder cannot report it. A function that always answers "eligible" has no holes, whatever the policy says about age.
- **"Stable" means stable over what was declared.** The library tries the values that the declaration gives it, and how far the result reaches depends on the declaration:

  | Declaration of a fact | An answer shown stable is stable across |
  |---|---|
  | A fixed list of values | Every declared value |
  | An amount with thresholds or samples | The representative amounts tried: one step under, at and one step over each threshold, or the samples |
  | An amount with a range and a step | The amounts that the boundary search explored |

  Where the declared thresholds mark every point at which the function's behaviour changes, the amounts tried are enough. The library cannot establish that for itself. A function that changes its answer at an amount nobody declared may be reported stable.
- **A check does not establish truth.** An answer that fits its hole and conflicts with nothing can still be false.
- **Time is as of the moment the caller gives.** The library never reads the clock, so where a hole stands in time, and whether an answer has gone stale, is worked out at the moment passed in. A date and a date with a time are never compared, because the library does not decide where a day begins.
- **What stands meanwhile is what the engine reports.** The library carries what stands while a hole is open and the ground it is given. It does not find them, it never supplies one of its own, and it passes no judgement on them. "On bare fact" says that no statement looked at speaks of it, and does not say that no rule exists.
- **The harness tests a function and does not isolate it.** A proposed function runs with the rights of the program that calls it, so code from a language model or any outside source should be reviewed before it is run.

## Documentation

| Document | Contents |
|---|---|
| **[Quickstart](https://github.com/pcoz/hole-form/blob/main/docs/quickstart.md)** | Five minutes: a function, what it is missing, the facts supplied and the answer |
| **[Holes as Values](https://github.com/pcoz/hole-form/blob/main/ebook/index.md)** | A short book in seven chapters on the idea and what is built with it |
| **[Guide](https://github.com/pcoz/hole-form/blob/main/docs/guide.md)** | Each part of the library with an example that runs |
| **[Specification](https://github.com/pcoz/hole-form/blob/main/docs/specification.md)** | The format, field by field, and the behaviour of the package around it |
| **[Use cases](https://github.com/pcoz/hole-form/blob/main/docs/use-cases.md)** | The situations in which the library is used, and what a trial on outside code showed |

The folder [`examples/`](https://github.com/pcoz/hole-form/blob/main/examples/README.md) holds short programs that run as they stand, with an index that says what each one shows. The subfolder [`examples/qa/`](https://github.com/pcoz/hole-form/blob/main/examples/qa/README.md) shows how to check a program that makes a decision, whether it is your own or one that other people maintain, and how to write up the results.

## Tests

From the root of the repository:

```
python -B -m unittest discover -s tests
```

The tests take a few minutes because many of them start Python processes of their own. The finder's tests compare its results with an oracle that tries every possibility on several hundred generated decision functions.

## Licence

hole-form is released under the MIT licence. Copyright © 2026 Edward Chalk. See [LICENSE](https://github.com/pcoz/hole-form/blob/main/LICENSE).
