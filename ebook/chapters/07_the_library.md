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
