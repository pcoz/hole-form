# 7. The library

The earlier chapters described an idea. This chapter describes the library that implements it: what it does, the part that finds holes in a program that was never written to report them and the program it works for.

## Functions

The library does five things with holes. The first four serve a program that already knows what it is missing, and the fifth serves a program that does not.

1. **It defines the format** of a hole and checks that each one is well formed.
2. **It writes the sentence** that asks a person for what is missing.
3. **It tests a proposed answer.** For proposed code this means running it against test cases taken from the rules.
4. **It keeps a record** of each answer that was accepted, who proposed it and who confirmed it.
5. **It finds the holes** of a program that can answer a question from a set of facts.

## Finder

The fifth function is for a common situation. Many programs can answer a question when they are given the facts and *cannot say which facts they lack*. Given a decision function and a declaration of its possible inputs, the finder investigates which missing inputs can affect its answers and identifies the cases in which the function cannot reach a decision. It calls the function many times with different facts filled in and reports:

- each fact that could change the answer;
- what each value of that fact would decide;
- the smallest groups of facts that would settle the question whatever values they take.

It can also:

- check whether an answer the program has already given could still change once the remaining facts are supplied;
- find the amounts at which the program's answer changes, including amounts the program works out from several inputs.

A hole found by calling a function is as reliable as that function.

![The finder calls a decision function many times and reports missing facts, ways, missing rules and a limit notice](../../docs/images/finder.svg)

## Engine

The library does not apply rules or answer questions itself. The program that uses it does that and also decides whether a proposed answer is acceptable. In this document that program is called **the engine**. A program that has only a decision function becomes an engine with one call, `wrap.wrap()`.

## Holes that wait

Chapter 4 showed a hole with a date and a hole addressed to one person, and chapter 5 showed what stands while a case waits. Two longer programs show the rest.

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

## Limitations

It is as important to know what holes cannot report as what they can. Two limitations apply to any use of holes, and the library prints both with every view and every acceptance (`holeform.LIMITS`).

1. **Holes depend on what was written and what was asked.** An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
2. **A filling can pass every test and still be the wrong rule.** The tests detect a conflict and a gap that has not been closed. They cannot tell whether a rule says what its owner meant, which is why a named person has to confirm it.

Six more apply to particular parts of the library.

- **The finder reports what the function as written is missing.** If a requirement was never implemented, the function holds no trace of it, and the finder cannot report it. A function that always answers "eligible" has no holes whatever the policy says about age.
- **"Stable" means stable over what was declared.** The library tries the values that the declaration gives it, and how far the result reaches depends on the declaration:

  | Declaration of a fact | An answer shown stable is stable across |
  |---|---|
  | A fixed list of values | Every declared value |
  | An amount with thresholds or samples | The representative amounts tried: one step under, at and one step over each threshold, or the samples |
  | An amount with a range and a step | The amounts that the boundary search explored |

  Where the declared thresholds mark every point at which the function's behaviour changes, the amounts tried are enough. The library cannot establish that for itself. A function that changes its answer at an amount nobody declared may be reported stable.
- **A check does not establish truth.** An answer that fits its hole and conflicts with nothing can still be false.
- **What stands meanwhile is what the engine reports.** The library carries what stands while a hole is open and the ground it is given. It does not find them, it never supplies one of its own, and it passes no judgement on them. "On bare fact" says that no statement looked at speaks of it, and does not say that no rule exists.
- **Time is as of the moment the caller gives.** The library never reads the clock, so where a hole stands in time, and whether an answer has gone stale, is worked out at the moment passed in. A date and a date with a time are never compared, because the library does not decide where a day begins.
- **The harness tests a function and does not isolate it.** A proposed function runs with the rights of the program that calls it, so code from a language model or any outside source should be reviewed before it is run.

## Further reading

The library is installed with `pip install hole-form`, and the [README](../../README.md) has a first example that runs.

| Document | Contents |
|---|---|
| **[Guide](../../docs/guide.md)** | Each part of the library with an example that runs |
| **[Examples](../../examples/README.md)** | Programs that run, among them one each for a date, a choice and what stands meanwhile, and one deposit that uses all three |
| **[Specification](../../docs/specification.md)** | The format, field by field, and the behaviour of the package around it |
| **[Use cases](../../docs/use-cases.md)** | The situations in which the library is used and what a trial on outside code showed |

---

Previous: [Architectures](06_architectures.md) | [Contents](../index.md)
