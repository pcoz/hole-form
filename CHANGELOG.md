# Changelog

## 1.8

One addition to the format of a hole: what stands while it is open.

- **What stands meanwhile** lets a hole say how things lie while a matter is not settled, who keeps them so, and on what ground: a stated rule, a general rule, or bare fact, which means that no statement says it should be so. It serves a deposit held while a report is missing, a pump that runs while its level cannot be read, or goods kept on the shelf until a licence is known. It also shows the owner of the rules a rule that was followed and never written. *Limitation:* the library carries what stands and the ground it is given. It does not find them, and it passes no judgement on them.

In detail (the guide shows each of these with a program that runs, under [What stands meanwhile](docs/guide.md#what-stands-meanwhile)):

- An optional field `meanwhile` on a hole of any kind, with `what_stands`, `kept_by`, `ground`, `stated_in`, `in_fact`, `instead` and `bears_on`, or not worked out with a reason. What is to stand is kept apart from whether the case shows it standing. There is a form for "nothing held", so that an engine that looked and found nothing can be told from one that does not look. The library never supplies a value of its own.
- The field is outside a hole's identity, so no key changes when an engine starts to report it.
- The hole's own addressee and the owner of the rules read what stands, its ground, whether the case shows it and when it ends. Any other addressee is told only what stands. No sentence says that a thing stands where the case shows otherwise or does not say.
- Two new functions for a program that reports what stands outside a hole: `form.meanwhile_faults` checks the field alone, and `words.meanwhile_said` gives its sentences.
- `views.readiness` and `views.readiness_text` count the holes by ground and list what stands, with what departs from its rule first. The next filling is worked out as before. `find.facts` takes `meanwhile` for the missing fact of a named fact.
- The accepted and the lapsed entry of the ledger keep a copy of what stood. Ledgers written by 1.7 read and can be added to, and their lines keep their bytes.
- New examples: `examples/deposit_meanwhile.py`, and four in folders of their own with a page each: `time_in_a_hole`, `choice_between_courses`, `what_stands_meanwhile` and `one_deposit`, which uses all three on one case. `examples/README.md` is an index of every example.
- Every document now shows how the additions of 1.7 and 1.8 are used, with programs that run, and so does `help()` on the functions.
- A hole, hole set, report or ledger entry without the field has the bytes, the key and the sentences it had, apart from the name of the release that a ledger entry and a result of the finder record.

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

## 1.7

Two additions to the format of a hole: time, and a choice between courses.

- **Time** lets a hole say by when an answer is wanted, what follows if none comes, and how long an answer stays good. It serves an offer that lapses, or a licence that has to be held on the day. *Limitation:* the library works from the moment the caller gives, and never compares a date with a date and time.
- **A choice** lets a hole say that the rules leave several courses open, and ask the person who has the say. It serves an order that may go by road or by air. *Limitation:* the library states the situation and records the choice. It does not weigh one course against another.

In detail (the guide shows each of these with a program that runs, under [Time in a hole](docs/guide.md#time-in-a-hole) and [Making a choice](docs/guide.md#making-a-choice)):

- A new example, `examples/qa/`: Checking Decision Code, with seven checks of a program that makes a decision, a guide to the method and a form for writing up the results.
- Time in a hole. An optional field `time` on a hole states the span in which a filling is wanted (`wanted`, with what happens at its close: the hole `"stays wanted"` and is late, or `"lapses"`, with what the lapse settles in `if_unfilled`), the time the fact asked for is true of (`true_of`) and how long an answer stays good (`good_for`). Instants are dates or dates and times with their offsets, and the two are not compared. The span and `true_of` are part of a hole's identity; `good_for` and `if_unfilled` are not.
- A new module, `holeform/times.py`: `standing`, `good_until`, `later`, `compare` and `parse`. The library does not read the clock, and every function that depends on the present moment takes it from the caller.
- Proposals in time: a value says the time it is true of; `Desk.offer` takes the present date (`on`) for a hole in dates; a proposal for a hole not yet wanted, or lapsed, is refused, one for a late hole is taken and recorded as late, and a value past its `good_until` is refused.
- The ledger in time: the accepted entry of a hole with time records the time its value is true of and its `good_until`; `Ledger.expire` closes the fillings that have gone stale and returns the keys to reopen; `Ledger.lapse` records once that a hole's span closed with no filling. Ledgers written by 1.6.1 read and can be added to, and their lines keep their bytes.
- A fifth kind of hole, `"choice"`: more than one course is open in a case, the rules allow each, and the rules do not say which. It is addressed to a fourth party, the `"decider"`, sorts after a missing rule and before a missing computation, and has four paragraphs in `said`. A choice made by the decider as a named person needs no further confirmation; any other is confirmed by the decider.
- `views.readiness` and `views.readiness_text` take the present moment (`at`, `on`) and then report where each hole stands in time and what is due, soonest first. `find.facts` takes `time` for the missing fact of a named fact.
- A new example, `examples/order_in_time.py`.
- A hole, hole set or ledger entry without time and of the four earlier kinds has the bytes, the key and the sentences it had, apart from the name of the release that a ledger entry and a result of the finder record.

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

## 1.6.1

- `search.minimal_hitting_sets` is much faster on families with many hitting sets: about eighty times on one with 4,731 of them. The searches built on it, `paired_minimal_sets` and the finder's method `"proofs"`, gain with it. The sets found are the same.
- It now returns its sets in a fixed order, smallest first. Before, the order could change from run to run.

The format of a hole is unchanged.

## 1.6

The first release on the Python Package Index.

- The format of a hole, in four kinds: a missing fact, a missing computation, a missing rule and a clash. Hole sets group the holes of an answer into the ways of settling it, and a limit notice records a search that stopped before it finished.
- Proposals and fillings, with the checks a proposal passes before it is used and the people who confirm it.
- A harness that runs a proposed function against the cases of a missing computation.
- A ledger of fillings, with withdrawal and the check for holes that reopen.
- Views for a host system: the facts to collect as a JSON Schema and as tool descriptions, and a readiness report.
- A finder that reports the holes of any decision function by calling it: the missing facts, what each value decides, the ways of settling a question, missing rules, and whether an answer already given is stable.
- Threshold cases, boundaries found by halving, boundary maps, and the comparison of two functions on stored cases.
- A wrapper that turns a decision function into an engine, and a command line.
- A manifest of the release, carried in the package, that names every file of the library with its sha256.
