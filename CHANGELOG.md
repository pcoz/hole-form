# Changelog

## 1.8

One addition to the format of a hole: what stands while it is open.

- **What stands meanwhile** lets a hole say how things lie while a matter is not settled, who keeps them so, and on what ground: a stated rule, a general rule, or bare fact, which means that no statement says it should be so. It serves a deposit held while a report is missing, a pump that runs while its level cannot be read, or goods kept on the shelf until a licence is known. It also shows the owner of the rules a rule that was followed and never written. *Limitation:* the library carries what stands and the ground it is given. It does not find them, and it passes no judgement on them.

In detail:

- An optional field `meanwhile` on a hole of any kind, with `what_stands`, `kept_by`, `ground`, `stated_in`, `in_fact`, `instead` and `bears_on`, or not worked out with a reason. What is to stand is kept apart from whether the case shows it standing. There is a form for "nothing held", so that an engine that looked and found nothing can be told from one that does not look. The library never supplies a value of its own.
- The field is outside a hole's identity, so no key changes when an engine starts to report it.
- The hole's own addressee and the owner of the rules read what stands, its ground, whether the case shows it and when it ends. Any other addressee is told only what stands. No sentence says that a thing stands where the case shows otherwise or does not say.
- Two new functions for a program that reports what stands outside a hole: `form.meanwhile_faults` checks the field alone, and `words.meanwhile_said` gives its sentences.
- `views.readiness` and `views.readiness_text` count the holes by ground and list what stands, with what departs from its rule first. The next filling is worked out as before. `find.facts` takes `meanwhile` for the missing fact of a named fact.
- The accepted and the lapsed entry of the ledger keep a copy of what stood. Ledgers written by 1.7 read and can be added to, and their lines keep their bytes.
- A new example, `examples/deposit_meanwhile.py`.
- A hole, hole set, report or ledger entry without the field has the bytes, the key and the sentences it had, apart from the name of the release that a ledger entry and a result of the finder record.

## 1.7

Two additions to the format of a hole: time, and a choice between courses.

- **Time** lets a hole say by when an answer is wanted, what follows if none comes, and how long an answer stays good. It serves an offer that lapses, or a licence that has to be held on the day. *Limitation:* the library works from the moment the caller gives, and never compares a date with a date and time.
- **A choice** lets a hole say that the rules leave several courses open, and ask the person who has the say. It serves an order that may go by road or by air. *Limitation:* the library states the situation and records the choice. It does not weigh one course against another.

In detail:

- A new example, `examples/qa/`: Checking Decision Code, with seven checks of a program that makes a decision, a guide to the method and a form for writing up the results.
- Time in a hole. An optional field `time` on a hole states the span in which a filling is wanted (`wanted`, with what happens at its close: the hole `"stays wanted"` and is late, or `"lapses"`, with what the lapse settles in `if_unfilled`), the time the fact asked for is true of (`true_of`) and how long an answer stays good (`good_for`). Instants are dates or dates and times with their offsets, and the two are not compared. The span and `true_of` are part of a hole's identity; `good_for` and `if_unfilled` are not.
- A new module, `holeform/times.py`: `standing`, `good_until`, `later`, `compare` and `parse`. The library does not read the clock, and every function that depends on the present moment takes it from the caller.
- Proposals in time: a value says the time it is true of; `Desk.offer` takes the present date (`on`) for a hole in dates; a proposal for a hole not yet wanted, or lapsed, is refused, one for a late hole is taken and recorded as late, and a value past its `good_until` is refused.
- The ledger in time: the accepted entry of a hole with time records the time its value is true of and its `good_until`; `Ledger.expire` closes the fillings that have gone stale and returns the keys to reopen; `Ledger.lapse` records once that a hole's span closed with no filling. Ledgers written by 1.6.1 read and can be added to, and their lines keep their bytes.
- A fifth kind of hole, `"choice"`: more than one course is open in a case, the rules allow each, and the rules do not say which. It is addressed to a fourth party, the `"decider"`, sorts after a missing rule and before a missing computation, and has four paragraphs in `said`. A choice made by the decider as a named person needs no further confirmation; any other is confirmed by the decider.
- `views.readiness` and `views.readiness_text` take the present moment (`at`, `on`) and then report where each hole stands in time and what is due, soonest first. `find.facts` takes `time` for the missing fact of a named fact.
- A new example, `examples/order_in_time.py`.
- A hole, hole set or ledger entry without time and of the four earlier kinds has the bytes, the key and the sentences it had, apart from the name of the release that a ledger entry and a result of the finder record.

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
