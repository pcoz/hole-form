# One deposit, with all three

Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see [LICENSE](../../LICENSE).

## Problem

A tenant has left flat 9. The check-out report has not come. The rules let the agent claim for a worn carpet or waive the claim. Meanwhile the agent has the money.

**Question:** What is wanted, by when and from whom, who holds the deposit until then, and on what ground?

## Run

From the root of the repository:

```
python examples/one_deposit/example.py
```

`example.py` prints:

```
On 2027-03-04: 2 open
  wanted by 2027-03-05 from the holder of the case (wanted): "the report shows damage"
  wanted by 2027-03-12 from the decider (wanted): "the worn carpet"
  meanwhile the agent holds the deposit, on a ground of bare fact: "the worn carpet"
  meanwhile the agent holds the deposit, on a ground of stated rule: "the report shows damage"
On 2027-03-06: 2 open
  wanted by 2027-03-05 from the holder of the case (late): "the report shows damage"
  wanted by 2027-03-12 from the decider (wanted): "the worn carpet"
  meanwhile the agent holds the deposit, on a ground of bare fact: "the worn carpet"
  meanwhile the agent holds the deposit, on a ground of stated rule: "the report shows damage"
  the inventory clerk offers not so: accepted
  what stood until then: the agent holds the deposit, stated rule
On 2027-03-08: 1 open
  wanted by 2027-03-12 from the decider (wanted): "the worn carpet"
  meanwhile the agent holds the deposit, on a ground of bare fact: "the worn carpet"
  a program offers split the cost: cannot tell, the option is not one of the listed courses
  a program offers waive: accepted
On 2027-03-09: 1 open
  wanted by 2027-03-12 from the decider (wanted): "the worn carpet"
  meanwhile the agent holds the deposit, on a ground of bare fact: "the worn carpet"
  Noa Levi confirms
On 2027-03-10: nothing is open
```

**Answer:** The report is wanted by 5 March from the holder of the case, and the choice by 12 March from the agent, Noa Levi. The agent holds the deposit throughout. While the report is missing a rule says so. While the choice is open nobody has said so, which shows the property manager a rule that is not written.

## Steps

1. **Write two holes.** The report is a missing fact with a date. The carpet is a choice with a date, and it lapses. Each says what stands while it is open, on a ground of its own.
2. **Look on 4 and 6 March.** `views.readiness(on=)` gives what is due, from whom, and what stands meanwhile. On the 6th the report is late.
3. **Take the report.** The ledger keeps what stood until then.
4. **Let a program suggest.** A course that is not listed is not taken. "Waive" is taken, and the hole stays open.
5. **Let the agent confirm.** Only then is nothing open.

## Limits

- The small engine here accepts any value the format allows. A real one checks each against its rules.
- The library reports what stands and moves no money.
- The dates are given by the program.

The [guide](../../docs/guide.md) explains each call. The other examples are in the [index](../README.md).
