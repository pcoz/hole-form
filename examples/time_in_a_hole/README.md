# Time in a hole

Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see [LICENSE](../../LICENSE).

## Problem

An insurer offers cover on terms. A medical report must come within five days or the offer lapses, and a clear report is good for 30 days. A signed form is wanted by a date, but late is better than never. Two more facts are about the past: where the applicant lived on one day, and whether the house stood empty throughout a month.

**Question:** On a given day, which facts are still wanted, which answers count, and when does an answer run out?

## Run

From the root of the repository:

```
python examples/time_in_a_hole/example.py
```

`example.py` prints:

```
1. Where each fact stands
  2027-02-28: the report is not yet wanted, the form is wanted
  2027-03-04: the report is wanted, the form is late
  2027-03-06: the report is lapsed, the form is late
2. What is due on 4 March
  by 2027-03-03: "the form is signed" (late)
  by 2027-03-05: "the medical report is clear" (wanted)
3. The day a value is true of
  2027-03-02, the applicant lived at the address: refused, the value is true of 2027-02-01, and the hole asks for 2027-01-01
  2027-03-02, the applicant lived at the address: accepted
  2027-03-02, the house stood empty: refused, the value is true from 2027-02-10 until 2027-02-28, which does not cover the span from 2027-02-01 until 2027-02-28
  2027-03-02, the house stood empty: accepted
4. A report that goes stale
  2027-03-04, the medical report is clear: accepted
  good until 2027-04-03, which is times.later(...): 2027-04-03
  expired on 2027-04-03: 0 to reopen
  expired on 2027-04-04: 1 to reopen
5. An offer that lapses
  2027-03-06, the medical report is clear: refused, the hole lapsed when its span closed at 2027-03-05
  recorded in the ledger, call 1: 3
  recorded in the ledger, call 2: None
6. Instants
  notation: date and date-time
  15:30 in London against 17:00 in Jerusalem: 1
  the parts of a date: (2027, 3, 5)
```

**Answer:** On 6 March the form is late and still wanted, and the offer has lapsed. An answer counts only when it is true of the time asked about. A report of 4 March runs out after 3 April.

## Steps

1. **Say the times.** `TIME` gives each fact its span (`wanted`), the time it is about (`true_of`) and how long an answer lasts (`good_for`). `find.facts(time=)` puts each on its hole.
2. **Ask where things stand.** `times.standing` gives `not yet wanted`, `wanted`, `late` or `lapsed` for a day. `views.readiness(on=)` lists what is due.
3. **Offer answers.** `Desk.offer(on=)` takes the present day. An answer about another day is not taken.
4. **Let an answer go stale.** `Ledger.good_until` gives its last day, and `Ledger.expire` returns the holes to reopen. `times.later` does the counting.
5. **Let an offer lapse.** A late report is refused. `Ledger.lapse` writes the lapse once and gives its line. A second call gives `None`.
6. **Read instants.** `times.check`, `times.compare` and `times.parse` serve a program that receives dates from elsewhere.

## Limits

- The library never reads the clock. The program passes in every day.
- A date is never compared with a date and time.
- The library checks the time that an answer states. It cannot check that the statement is right.

The [guide](../../docs/guide.md) explains each call. The other examples are in the [index](../README.md).
