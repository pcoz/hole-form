# Checking Decision Code

Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see [LICENSE](../../LICENSE).

## Introduction

It is normally assumed to be difficult to check decision code (a program that takes the facts of a case and returns
a decision, such as whether a household qualifies for a grant, what a delivery costs or whether a request is
approved) because:

- **The cases are too many to try one by one.** Ten facts with a few values each give more than a million
  combinations.
- **Tests cover the cases that somebody thought of.** A case that nobody thought of has no test.
- **The program does not say what it assumed.** Many programs answer as soon as a few facts are known and count
  every fact not yet stated as "no". Such an answer looks the same as one reached with every fact known.
- **Some limits are written nowhere.** Where the program compares an amount that it works out from several inputs,
  no table states the value of any one input at which the answer changes.

The hole-form library offers a way of checking decision code that deals with each of these difficulties. The rest of
this introduction describes it.

### Approach

Here we take a different approach, which is to call the program many times with different facts and to compare its
decisions with one another. To check a program in this way we only have to be able to call it: to give it the facts
of a case and receive its decision. hole-form makes these calls for us, many thousands of them.

- In each call the library supplies some of the facts and leaves the others out, or it changes the value of one fact
  while the others stay the same.
- It compares the decisions that come back. From the comparison it can tell that a decision changed when one fact
  changed, or that a decision stayed the same whatever value a fact took.
- It chooses the order of its calls so that the facts and values that affect the decision are found first.

This differs from ordinary testing insofar as:

- **No expected answers are written.** An ordinary test states a case and the decision that should come back. Here
  the library compares the program's decisions with each other and reports where they change. A person then judges
  whether each change is intended.
- **Facts are left out as well as varied.** An ordinary test supplies every input. Here some facts are withheld,
  which shows what the program does when a fact has not been stated.
- **The cases are generated.** An ordinary test covers the cases that its writer listed. Here the cases are built
  from a list of the facts and their values, and each search says whether it covered all of them.

The approach has relatives in software testing. Boundary-value analysis tests the amounts beside each limit, and
checks 5 and 6 of this guide automate it. Metamorphic testing compares the outputs of related inputs against a
relation that the tester states in advance, and it has been applied to tax and benefits software
([Metamorphic Debugging for Accountable Software](https://arxiv.org/abs/2409.16140)). hole-form asks for no relation
in advance. It reports which facts change the decision and which never do.

Using this approach, hole-form reports the following about a program:

- facts that the program collects and never uses;
- cases in which it never gives an answer;
- answers that it gives too early, while a fact nobody asked for would change them;
- the amounts at which its answer changes.

Each report comes with a concrete case. We run that case against the program ourselves and record only what the
program did when we ran it.

### Benefits

This allows us to check a decision program without reading every line of it. It applies equally to code that we wrote
ourselves and to code that other people maintain. In the second case the result is a short report that the
maintainers can act on, because every observation in it is a case they can run. The cases can also be kept and run
against the next version of the program.

### Example

We first worked in this way on an open-source benefits screener and sent our observations to its author. The program
checked in this folder is a small screen that was written for the folder. It shows each kind of observation that the
earlier work produced.

## Contents

| File | Contents |
|---|---|
| `README.md` | This guide |
| `screener.py` | The program that is checked: a small screen for a food grant. It makes no use of hole-form |
| `adapter.py` | The connection between the two: a list of the facts and a function that calls the screen |
| `qa_checks.py` | Seven checks. Each one prints what it found and the cases that confirm it |
| `findings-template.md` | A form for writing the observations up |

## Installation and run

```
pip install hole-form
python qa_checks.py
```

The programs import the published package by name and need nothing else. They print the same text on every run. The
text is at the end of this page.

## Scope

The method suits a program that takes the facts of a case and returns a decision, such as an eligibility screen or a
rule for pricing, approval, triage or validation. It needs the following:

- **The decision can be called as a function.** One call returns an answer, or declines to give one, when some facts
  are supplied and others are left out. A screen behind a web form qualifies once its decision code is imported on
  its own.
- **The facts can be listed.** Ten to twenty facts is a comfortable number. Each fact needs a list of values to try.
- **A call is fast.** The checks in this folder make about 80,000 calls. At one millisecond a call that takes 80
  seconds.

The method does not suit a program whose output is free text or a program whose answer depends on the time of day, a
network or a random number.

## Limitations

The checks report what the program does. They have no knowledge of what the program is meant to do, so they give you
observations and questions. Deciding which of them is a defect takes someone who knows the intention. That is you
if the program is yours, and its maintainers otherwise.

- **Only the values you list are tried.** If you give an amount three sample values, the program is called with those
  three. Behaviour that appears only at a fourth value is not seen.
- **A search can stop before it has finished.** Each search has a limit on its calls. A result says whether the
  search finished, in its field `complete`. When a search did not finish, the program in this folder stops and draws
  no conclusion from it.
- **A result may hold only for the values you listed.** If the largest rent you listed is 3,000, a result that reads
  "for every rent" means every rent up to 3,000. For this reason each reported case is run against the program
  directly before it is written down. A case that the program does not bear out is dropped.

## Method

The method has eight steps. You do steps 1 to 3 once for the program you are checking, and steps 4 to 6 once for
each check.

### Step 1. Isolation

This step applies when the program comes from outside your own project. Run such a program in a place of its own.

- Clone it into an empty folder and keep your own scripts in a different folder.
- Give it a virtual environment of its own, with its dependencies at the versions that its lock file names.
- Import only the decision code. Do not run the project's install scripts, web server, database migrations or
  network calls.
- Write down the commit, the date, the Python version and the versions of the dependencies. Anyone who wants to
  repeat what you saw needs them.

### Step 2. Entry point and tables

Read enough of the code to answer these questions.

- Which function gives the decision, and what does it take?
- What does it return, and how does it say that it cannot tell?
- Which fields does it read? The intake form or the schema usually lists them.
- Where are its limits? They are normally in tables or constants near the top of a file.

In this folder the function is `screener.screen(profile)`. It returns a status and a reason. It raises `ValueError`
when a required field is missing and returns the status `undetermined` when it declines to answer. Its limits are
the constants `GROSS_LIMIT`, `NET_LIMIT`, `SAVINGS_LIMIT`, `STANDARD_DEDUCTION` and `MEDICAL_FLOOR`.

### Step 3. Adapter

The adapter is the only code you have to write. `adapter.py` is a pattern for it. It holds a list of the facts and a
function that calls the program.

**The list of facts.** Each entry gives a fact a name that a person would use, says what kind of value it takes and
lists the values to try.

| Kind of fact | Entry | Source of the values |
|---|---|---|
| A choice | `"takes": "one of", "values": [...]` | The program's own list of choices or the keys of its tables |
| Yes or no | `"takes": "so or not so"` | None needed |
| An amount that a limit applies to | `"takes": "an amount", "thresholds": [...]` | The program's own tables |
| An amount that only enters a sum | `"takes": "an amount", "samples": [...]` | Zero and the amounts used in the project's own tests |

List every field that the intake collects, including any field that the decision code seems to ignore. Check 1
needs them.

Have the adapter read the limits from the program's tables when it runs, as `income_thresholds()` does. The list then
stays correct when the tables change.

Some limits apply to an amount that the program works out. The net limit of the screen in this folder applies to income after a
standard deduction is taken off. For such a limit, put the threshold on the input at the amount that brings the
worked-out amount to its limit, which here is the net limit plus the deduction. Check 6 finds the amounts that cannot
be placed in this way.

**The function that calls the program.** It takes the facts known so far, builds the program's own input from them,
calls the program and returns its answer.

- Pass a fact that was not supplied in the way the program itself marks an unstated fact. That is usually `None`.
- Pass every value through unchanged. Convert it only into the type that the program requires.
- Return `"cannot tell"` when the program declines to answer or refuses the input. Otherwise return the program's own
  status.

Write a second function that returns the program's whole reply, including its reason. `adapter.call` does this, and
step 5 uses it.

Keep the adapter this plain. If it applied a rule of its own, you could not say whether an observation came from the
program or from the adapter. Before you go on, work out five or six cases by hand and compare them with what the
function returns.

### Step 4. Running a check

Give each check only the facts that it needs. The screen in this folder has ten facts and more than a million combinations of
their values, and a search across all ten stops at its limit of 100,000 calls. A search across four of them finishes
in a hundredth of a second. `adapter.facts(...)` returns the entries of the facts you name.

Start each check from a situation that suits it: nothing known, the required facts known or one particular household.
The section "Checks" describes all seven.

### Step 5. Confirmation

For each case that a check reports, call the program with that case and keep its reply. Write the case with the
program's own field names. The function `direct` in `qa_checks.py` prints lines like these:

```
    region=north, household_size=1, monthly_income=1750, elderly_or_disabled=so
      -> likely_eligible: Net income 1550 is within the 1600 net limit.
```

Whoever maintains the program can paste such a case into a test and see the same reply. Leave out any observation
for which you have no such case.

### Step 6. Sorting

Put each observation into one of the groups below.

| Group | How to recognise it | Action |
|---|---|---|
| A limit that the project documents | The program's own reason or its documentation states it | Report it briefly as confirmed, or leave it out |
| A question about the intention | The program does something that its description does not settle | Decide it if the program is yours. Otherwise ask its maintainers, and give the two cases with the fact that differs between them |
| A probable defect | The program contradicts its own description or its own table | Give the case, the reply and the sentence that it contradicts |
| A result of your own list of facts | The direct case does not show it, or it holds only for the values you listed | Drop it, or correct the list and run the check again |

Most observations belong to the second group, because the checks cannot tell you what the program is meant to do.

### Step 7. Write-up

Fill in `findings-template.md`. It is laid out as a report to the program's maintainers. If you maintain the program
yourself, it serves as your record of what was checked.

- Give the commit, the date and the environment at the top.
- Use the program's field names and statuses and quote its reasons word for word.
- For each observation give the cases first, then one sentence about what they show, then your question.
- Say what you checked and found correct. Check 5 here tried twelve cases at the program's limits and all twelve
  were correct, and a reader of the report will want to know that.
- State only what the direct cases show. Where the documentation does not cover a case, say that it does not.
- Describe in one paragraph how the cases were found, and offer your scripts.

### Step 8. Stored cases

Check 7 stores the cases on either side of each limit as plain JSON. You can run them against the next version of
the program, and hole-form lists the cases whose answers have changed. The stored cases can be kept with the
program's own tests.

## Checks

| Check | Question | Call | Result for the screen |
|---|---|---|---|
| 1 | Is any collected fact never used? | `find.facts(..., settle="stable")` | Two fields are never read |
| 2 | Is there a kind of case that never gets an answer? | `find.facts` | One region never gets an answer |
| 3 | Is an answer given while an unasked fact would change it? | `find.stable` | One flag changes an answer already given |
| 4 | Does a fact count in a case where another fact says it should be ignored? | `find.stable` | Company wages count for a person who has no business |
| 5 | Is the answer correct just under, at and just over every limit? | `cases.threshold_cases` | All twelve cases are correct |
| 6 | At which value of one input does a worked-out amount cross its limit? | `cases.boundaries` | The answer changes at an amount that is in no table |
| 7 | Which cases should be kept for the next version? | `cases.boundary_map`, `cases.regression_cases`, `cases.rerun_cases` | Six cases are stored and they detect a changed limit |

### Check 1. Unused facts

**Purpose.** An intake form often collects a field that the decision code never reads, or reads under another name.
The person who fills in the form assumes that it counts.

**Procedure.** Choose several households for which the program already gives an answer. From each one, run
`find.facts` with `settle="stable"`. With that option the search reports every fact that could still change the
answer. A fact that none of the searches reports may be unused.

**Confirmation.** Take each such fact and call the program on many cases, with the fact left out and with each of
its values. Count the cases in which the status changes. For the screen in this folder the count is 0 of 3,240 for each of its two
unused fields.

**Cautions.** Each search has to finish, because showing that a fact is never used takes one call for every
combination of values. A fact can also go unreported because none of your households reaches the part of the code
that reads it. Choose households on both sides of every limit. Ten were used here.

**Report.** The function does not read the field, with the number of cases tried. Find out whether this
is intended, because the intake may fill another field from it.

### Check 2. Cases with no answer

**Purpose.** For some cases the program may decline to answer whatever facts it is given.

**Procedure.** Pick a group of cases, such as one region, and run `find.facts` from it with a short list of facts. A
report of kind `missing rule` means that the question stayed open for every combination of the other facts. Run the
search once for each region to learn which regions are affected.

**Confirmation.** Call the program with two or three cases from the group that differ widely from each other.

**Report.** Name the group in plain words and quote the program's own reason. Projects usually
document such a gap, and you are then confirming it. Raise it as a question where the documentation promises an
answer.

### Check 3. Early answers

**Purpose.** Many screens answer as soon as a few required facts are known and treat every fact not yet stated as
"no". Such an answer looks the same as an answer reached with every fact known.

**Procedure.** Give `find.stable` the required facts of one household. It reports whether the answer can still
change. If it can, it lists the smallest groups of further facts that change it, with the new answer and the case.

**Confirmation.** Call the program with the group and without it.

**Report.** With these facts the program returns one status, and with one more fact it returns
another. Ask whether the intake should request that fact. In our work on the benefits screener this was the
observation that mattered most.

**Choice of households.** An answer changes only near a limit. Put the income between the limit that applies without
the extra fact and the limit that applies with it. For a household far from every limit the check reports that the
answer cannot change.

### Check 4. Facts that disagree

**Purpose.** One fact may say that another should be ignored. The screen in this folder has a field for the wages a person's
company pays them and a field that says whether the person has a business at all.

**Procedure.** State the fact that should rule the other out, here that the income does not come from the person's
own business. Then run `find.stable`. Look for a change of answer caused by the facts that should have been ignored.

**Confirmation.** Two direct cases that differ only in those facts.

**Report.** Give the two cases and their statuses, and ask what the program should do when the
facts disagree. Check 1 often leads here: in this folder the field that should rule the wages out is one of the two
unused fields.

### Check 5. Limits

**Purpose.** The answer should be correct just under, at and just over each limit in the program's tables.

**Procedure.** For each limit, `cases.threshold_cases` returns those three amounts and the answer each should
receive. Run each one through the function that calls the program and compare.

**Report.** Give the number of limits, the number of cases and the number that were incorrect.
Report a result with none incorrect as well. An incorrect case is a probable defect. The usual cause is "at most"
written in the code as "less than".

**Caution.** You state the comparison yourself (`"at most"` here), from the program's documentation. If you state the
wrong one, every case at a limit is reported as incorrect.

### Check 6. Limits on worked-out amounts

**Purpose.** Some limits apply to an amount that the program computes from several inputs. The value of any one
input at which the answer changes then appears in no table, so check 5 cannot test it.

**Procedure.** `cases.boundaries` varies one amount across a range and holds the other facts fixed. Where two
neighbouring amounts give different answers, it tries the amount halfway between them and repeats until the two are
one step apart.

**Confirmation.** The direct cases on either side of the change.

**Report.** Give the two amounts and the two cases. Ask about the change only if the amount
surprises you. Report as well the ranges that were not examined: where two amounts gave the same answer, the answer
may still change and change back between them.

### Check 7. Stored cases

**Purpose.** A later version of the program may decide some cases differently.

**Procedure.** `cases.boundary_map` finds the amounts at which the answer changes, for each amount that is listed
with a range and in each of several situations. `cases.regression_cases` stores the case on each side of every
change. `cases.rerun_cases` runs the stored cases against the program in its current state.

**Report.** This check says nothing about the present program. Hand over the stored cases as tests.

## Adaptation

To check another program:

1. Replace `screener.py` with an import of the decision code that you want to check. The adapter imports it, and
   `qa_checks.py` reads its tables in two places.
2. In `adapter.py`, rewrite `FIELDS`, `DECLARED`, `call` and `decide` to fit the program's input and reply.
3. Work out five or six cases by hand and compare them with what `decide` returns.
4. In `qa_checks.py`, choose starting households on both sides of the program's limits, and change the tables that
   check 5 reads.
5. Run it. If a search stops at its limit, give that check fewer facts or fewer values.
6. Fill in `findings-template.md` from the output.

## Cost

| Check | Calls of the program | Time on a laptop |
|---|---|---|
| 1 | 19,440 in the searches and 58,320 to confirm the two unused fields | under 2 s |
| 2 | about 120 for each region | under 0.1 s |
| 3 and 4 | 15 and 50 | under 0.1 s |
| 5 | 12 | under 0.1 s |
| 6 | 16 | under 0.1 s |
| 7 | 54 | under 0.1 s |

Each call of the screen in this folder takes a few microseconds. A call of a larger program will take longer, and the times in the
table rise in proportion.

## Output

`qa_checks.py` prints:

```
Checks of food-grant-screen. Question: What does the screen find for this household?

Check 1. Unused facts
  10 searches from households that already had an answer, 19440 calls, all complete.
  Facts reported as able to change the answer: 5 of 7.
  Not reported: "someone in the household has a disability" (has_disability).
    The screen was called on 3240 cases with this fact left out and with each of its values.
    Cases in which the status changed: 0.
  Not reported: "the income comes from the person's own business" (self_employed).
    The screen was called on 3240 cases with this fact left out and with each of its values.
    Cases in which the status changed: 0.

Check 2. Cases with no answer
  Region "islands": the question stays open for every combination of the other facts (117 calls).
    region=islands, household_size=1, monthly_income=0
      -> undetermined: The islands use separate tables that this screen does not include yet.
    region=islands, household_size=2, monthly_income=2500, elderly_or_disabled=so
      -> undetermined: The islands use separate tables that this screen does not include yet.

Check 3. Early answers
  With the three required facts the screen answers "likely_ineligible".
  Can a further fact change this answer? yes (15 calls).
  Changed to "likely_eligible" by supplying: someone in the household is 60 or over or disabled: so.
    region=north, household_size=1, monthly_income=1750
      -> likely_ineligible: Monthly income 1750 is above the 1700 gross limit.
    region=north, household_size=1, monthly_income=1750, elderly_or_disabled=so
      -> likely_eligible: Net income 1550 is within the 1600 net limit.

Check 4. Facts that disagree
  The income is stated not to come from the person's own business. The screen answers "likely_ineligible" (50 calls).
  Changed to "likely_eligible" by supplying: the form of the business: company; the wages the company pays the person: 800.
    region=north, household_size=1, monthly_income=2000, elderly_or_disabled=not so, self_employed=not so
      -> likely_ineligible: Monthly income 2000 is above the 1700 gross limit.
    region=north, household_size=1, monthly_income=2000, elderly_or_disabled=not so, self_employed=not so, business_form=company, company_wages=800
      -> likely_eligible: Monthly income 800 is within the 1700 gross limit.

Check 5. Limits
  Limits in the screen's own tables: 4. Cases tried: 12. Cases with an incorrect status: 0.
    region=north, household_size=1, elderly_or_disabled=not so, monthly_income=1700
      -> likely_eligible: Monthly income 1700 is within the 1700 gross limit.
    region=north, household_size=1, elderly_or_disabled=not so, monthly_income=1701
      -> likely_ineligible: Monthly income 1701 is above the 1700 gross limit.

Check 6. Limits on worked-out amounts
  Along the medical costs: 234 gives likely_ineligible, 235 gives likely_eligible.
  Found in 16 calls. Ranges not examined because both ends gave the same answer: 13.
    region=north, household_size=1, monthly_income=2000, elderly_or_disabled=so, medical_costs=234
      -> likely_ineligible: Net income 1601 is above the 1600 net limit.
    region=north, household_size=1, monthly_income=2000, elderly_or_disabled=so, medical_costs=235
      -> likely_eligible: Net income 1600 is within the 1600 net limit.

Check 7. Stored cases
  Changes of answer found: 3, in 3 situations, with 54 calls. The case on each side of each change:
    region=north, household_size=1, elderly_or_disabled=not so, monthly_income=1700 -> likely_eligible
    region=north, household_size=1, elderly_or_disabled=not so, monthly_income=1701 -> likely_ineligible
    region=north, household_size=2, elderly_or_disabled=not so, monthly_income=2300 -> likely_eligible
    region=north, household_size=2, elderly_or_disabled=not so, monthly_income=2301 -> likely_ineligible
    region=north, household_size=1, elderly_or_disabled=so, monthly_income=1800 -> likely_eligible
    region=north, household_size=1, elderly_or_disabled=so, monthly_income=1801 -> likely_ineligible
  Stored: 6 cases in 1745 bytes.
  Run against the screen as it is: Each of the 6 cases gives the answer stored for it.
  Run against a later version in which each gross limit is one dollar lower: 2 cases of 6 now give another answer.
```
