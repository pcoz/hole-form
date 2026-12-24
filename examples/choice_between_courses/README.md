# A choice between courses

Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see [LICENSE](../../LICENSE).

## Problem

A boiler is past ten years old. The rules say that it is repaired or replaced, and leave it to the landlord. A program that knows the costs may suggest one.

**Question:** Who decides, what may the program do, and what happens if nobody decides?

## Run

From the root of the repository:

```
python examples/choice_between_courses/example.py
```

`example.py` prints:

```
1. What the landlord is asked
  Which course is to be taken for "the boiler": "repair" or "replace"? The piece allows each of these courses and does not say which is to be taken. They are left open by statement 4 of repairs: "A boiler past ten years is repaired or replaced." The first course is "repair": "The old boiler is repaired." Taking it, the answer to "What happens to the boiler?" is "repair" (always). What is also held about it: cost in pounds, "300". The second course is "replace": "A new boiler is fitted." Taking it, the answer to "What happens to the boiler?" is "replace" (always). What is also held about it: cost in pounds, "2,400". This concerns the case "flat 9" under repairs. It is needed for the question "What happens to the boiler?" The piece records Dana Levi as the one who has the say. A choice you make yourself is used without a further confirmation. A choice proposed by anyone else waits for your confirmation. An answer is wanted by 2027-03-05. If none has come by 2027-03-05, the hole lapses and is no longer to be filled. Then the answer to "What happens to the boiler?" is "repair" (by statement 5).
2. A program offers a course
  a cost program offers 'sell the flat': cannot tell, the option is not one of the listed courses
  a cost program offers 'repair': accepted
  waits for the landlord: True; in force: False
  confirmed by the landlord; in force: True
3. The landlord chooses in person
  Dana Levi offers 'replace': accepted
  waits for the landlord: False; in force: True
4. Nobody chooses
  Dana Levi offers 'replace': refused, the hole lapsed when its span closed at 2027-03-05
  the ledger says: lapsed. Then: repair, by statement 5.
```

**Answer:** The landlord decides. The program may point to a listed course, and its suggestion waits for the landlord. If nobody chooses by 5 March, the rules' own course follows: a repair.

## Steps

1. **Write the hole.** `between` lists the courses with what each leads to and what else is held about it. `decider` names the landlord. `allowed_by` names the rule that leaves the choice open.
2. **Read what the landlord is asked.** `said` has a paragraph for the decider.
3. **Let the program offer.** A course that is not listed is recorded as "cannot tell". A listed one is accepted and is not yet in force. `life.confirm` with the landlord's name puts it in force.
4. **Let the landlord choose.** A choice made in person needs no confirmation.
5. **Let the date pass.** The offer is refused, the ledger records the lapse, and `if_unfilled` says what follows.

## Limits

- The library does not weigh the costs in `bears_on`. It passes them on.
- It records what a lapse settles. Your program applies it.
- A rule that always makes the choice belongs in the rules, and then there is no hole.

The [guide](../../docs/guide.md) explains each call. The other examples are in the [index](../README.md).
