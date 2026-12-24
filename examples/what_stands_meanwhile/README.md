# What stands meanwhile

Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see [LICENSE](../../LICENSE).

## Problem

An order waits for five facts. While each is not known, something happens to the goods, the invoice or the order all the same. For some of it there is a rule. For some there is none, and nobody has noticed.

**Question:** While each fact is open, what stands, who said so, and is it so in fact?

## Run

From the root of the repository:

```
python examples/what_stands_meanwhile/example.py
```

`example.py` prints:

```
1. Each field is checked by itself
  an export licence is held: 0 faults
  the order is paid: 0 faults
  the order is urgent: 0 faults
  a carrier is booked: 0 faults
  the parcel is under two metres: 0 faults
  The field meanwhile says what stands and gives no ground. Where no statement says that it is to stand, the ground is "bare fact".
2. What the owner of the rules is told
  an export licence is held: While this is open, the goods stay on the shelf. The warehouse keeps it so. It is to stand by statement 4 of dispatch: "Without a known licence, goods stay on the shelf." The case shows that it does stand so. Held about it: storage: 12 pounds a day. No date is set, so it stands for as long as this is open.
  the order is paid: While this is open, this is to stand: the invoice stays open. Accounts is to keep it so. No statement speaks of this by name. It is to stand by statement 7 of dispatch, which covers it as one of a kind: "Papers stay open while anything about their order is not known." The case shows otherwise: the invoice was closed on Monday. No date is set, so this is to stand for as long as the matter is open, and the case shows that it does not.
  the order is urgent: While this is open, the order waits behind every other. The queue keeps it so. No statement of dispatch says that it is to stand. It stands on bare fact. No date is set, so it stands for as long as this is open.
  a carrier is booked: Nothing held says what stands while this is open: no statement of dispatch speaks of it, and the case does not say.
  the parcel is under two metres: What stands while this is open is not worked out: the measuring system does not say where parcels lie.
3. On the holes
  the keys are the same: True
  the developer is told: While this is open, the goods stay on the shelf.
4. The readiness report
  stated rule 1; general rule 1; bare fact 1; nothing held 1; not worked out 1; not so in fact 1
  "the order is paid" | general rule | not so
  "a carrier is booked" | None | not known
  "the order is urgent" | bare fact | so
  "an export licence is held" | stated rule | so
  "the parcel is under two metres" | None | None
5. The ledger
  when the licence was known: the goods stay on the shelf
```

**Answer:** The goods stay on the shelf by a stated rule. The invoice should stay open by a general rule, and was closed. The order waits last on bare fact: nobody wrote that it should. For the carrier nothing is held, and for the parcel's size it was not worked out.

## Steps

1. **Say what stands.** Each entry of `MEANWHILE` is one of the five shapes: a stated rule, a general rule, bare fact, nothing held and not worked out.
2. **Check it.** `form.meanwhile_faults` gives the faults of a field by itself, each as a sentence.
3. **Read it.** `words.meanwhile_said` gives the sentences for the owner of the rules, or the short form for anyone else.
4. **Put it on the holes.** `find.facts(meanwhile=)` does so. The keys do not change.
5. **List it.** `views.readiness` counts the grounds and lists first what the case shows otherwise.
6. **Keep it.** The accepted entry of the ledger holds a copy of what stood.

## Limits

- The library does not find what stands. The program says so.
- "On bare fact" says that no rule looked at speaks of it. A law or a contract may.
- The list has a fixed order and does not say what to attend to first.

The [guide](../../docs/guide.md) explains each call. The other examples are in the [index](../README.md).
