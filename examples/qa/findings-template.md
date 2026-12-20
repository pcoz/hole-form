# Observations on [program], [part checked]

Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see [LICENSE](../../LICENSE).

This is a form for writing up what the checks found. It is laid out as a report to the people who maintain the
program. If you maintain it yourself, the same form serves as your record. Replace each part in square brackets. The
entries below are filled in for the screen of this folder, as an example.

## Summary

We ran [seven] checks on [the food-grant screen] with the hole-form library. [Four] of them gave observations, which
are listed below with the cases that show them. [One] check found every case correct. Each case below was run against
your code directly, and the status and reason quoted are the ones your code returned.

## What was run

| Item | Value |
|---|---|
| Repository and commit | [address], [commit], [date of the commit] |
| Function called | [`screener.screen(profile)`] |
| Environment | Python [3.13], [dependencies and their versions] |
| Date of the run | [date] |
| What was not run | [install scripts, web server, network calls] |

## Observations

Give each observation the same four parts: the cases, what they show, what the documentation says, and the question.

### 1. [The field `has_disability` does not change the status]

**Cases.**

```
[region=north, household_size=1, monthly_income=2000, has_disability=so
   -> likely_ineligible: Monthly income 2000 is above the 1700 gross limit.
 region=north, household_size=1, monthly_income=2000, elderly_or_disabled=so
   -> likely_ineligible: Net income 1800 is above the 1600 net limit.]
```

**What they show.** [In 3,240 cases the status was the same with `has_disability` left out, set and not set. The
screen reads `elderly_or_disabled`.]

**Documentation.** [The intake describes `has_disability` as a separate question. It does not say whether the intake
sets `elderly_or_disabled` when a disability is reported.]

**Question.** [Is `elderly_or_disabled` filled from `has_disability` before the screen is called?]

### 2. [An answer changes when `elderly_or_disabled` is supplied after the required fields]

**Cases.**

```
[region=north, household_size=1, monthly_income=1750
   -> likely_ineligible: Monthly income 1750 is above the 1700 gross limit.
 region=north, household_size=1, monthly_income=1750, elderly_or_disabled=so
   -> likely_eligible: Net income 1550 is within the 1600 net limit.]
```

**What they show.** [With the three required fields the screen answers, and a flag that was not stated counts as
false.]

**Documentation.** [The three fields are listed as required. The others are optional.]

**Question.** [Should the intake ask for this flag when the income lies between the two limits?]

### 3. [Next observation]

## Checks that found every case correct

- [Limits: 12 cases at the 4 limits of `GROSS_LIMIT` and `NET_LIMIT`, each one dollar under, at and one dollar over.
  All 12 statuses were correct. For a household of one, 1700 gives `likely_eligible` and 1701 gives
  `likely_ineligible`.]

## Confirmed limits that the project documents

- [The region `islands` returns `undetermined` for every household tried, with the reason "The islands use separate
  tables that this screen does not include yet."]

## Method

[One paragraph. We listed the ten fields the intake collects, with the values to try. The limits on amounts were read
from your tables. hole-form called `screen` with different fields filled in and reported the fields that could change
the status, the cases with no answer and the amounts at which the status changes. We then ran each reported case
ourselves. A result that held only for the sample values we had chosen was left out.]

## Scripts and stored cases

[Where the scripts are. The six stored cases of check 7 are attached as JSON and can be added to your tests.]
