# 5. Hard-coded decisioning and workflow

The earlier chapters described a hole as a value that can be passed between systems. This chapter turns to what that does to the code of an ordinary business system, and argues that **a formal representation of what a system does not know removes the need for a great deal of code that is written by hand today**.

## The code around a decision

A business rule is usually short. "Delivery is free for members and for orders of fifty euros or more" is one line. The system that applies it is not short, because the rule is surrounded by code whose only purpose is to cope with not knowing something.

That code takes many forms, and most systems have all of them:

1. **Presence checks and guards.** Each place that uses a value first tests whether the value is there.
2. **Defaults and fallbacks.** Where a value is absent the code assumes one, and the assumption is rarely recorded.
3. **Required fields and validation.** Each screen and each interface lists what must be supplied. The list is copied by hand from the rules and has to be kept in step with them.
4. **The order of questions.** A script, a wizard or a form fixes which fact is asked for first, second and third.
5. **Handling of "unable to determine".** Error paths, messages and retries for the case in which the rule could not be applied.
6. **Routing and escalation.** Code that decides who is sent a case when something is missing, and what happens when they do not answer.
7. **State kept while waiting.** What was asked, of whom, and what to resume when the answer arrives.
8. **Workflow charts and state machines.** The same gathering of information drawn as steps and transitions.
9. **Boundary tests.** Cases written by hand just under and just over each threshold.
10. **Audit logging.** A record of who supplied what, and when.

None of this is the decision. Every item on the list is a hand-written answer to one question:

> **What do we still need, from whom, and what do we do until we have it?**

The question has to be answered by hand, in advance and for every path through the system, because the program itself cannot answer it. The program can apply a rule to complete facts. It cannot say what it lacks.

This explains something about workflow in particular. **Much of what is implemented as workflow is not inherently procedural. It is the management of incomplete knowledge, expressed procedurally because the system has no other means of representing what it lacks.**

![Ten kinds of code written by hand around a rule, beside a loop in which the rule reports what is missing and each hole goes to who can fill it](../../docs/images/code-around-a-decision.svg)

## The cost of fixing the structure in advance

Writing the answer in advance has four costs, and they grow with the system.

- **The rule is stated twice.** It is stated once as a rule and again, implicitly, in every list of required fields, every question script and every branch of a workflow. The two statements drift apart, and a defect appears wherever they disagree.
- **Every case follows the same path.** A fixed order of questions asks for facts that can no longer change the outcome, because the order was chosen before the case was known.
- **A change to a rule is a change to the structure.** Adding one condition means editing the form, the validation, the workflow and the tests as well as the rule.
- **A case that nobody foresaw has no path.** It falls out of the chart and goes to a person, who has to work out from the beginning what the system needed.

## The structure derived

Once a program can report what it is missing in a standard form, the question above is answered **by the program, for each case, at the moment it arises**. The answer no longer has to be written down beforehand.

The whole of the surrounding structure then reduces to one loop:

1. The engine answers what it can with the facts in hand.
2. For what it cannot answer, it reports holes. Each says what is missing, which questions wait for it and who can supply it.
3. Each hole goes to a party that can fill it.
4. When an answer arrives the engine tries again. The loop ends when the question is settled, or it reports why it cannot proceed: the search stopped at its limit, or a hole could not be filled.

The table shows what each kind of hand-written code becomes.

| Hand-written today | With a formal representation of what is missing |
|---|---|
| **Presence checks and guards** | The rule states what it needs, and the absence of a fact is reported as a hole |
| **Defaults and fallbacks** | An assumption is visible: the stability check shows which answers rest on a fact that was never supplied |
| **Required fields and validation** | The decision's information requirements and the declared values of each fact are generated as a schema for a form or an interface |
| **The order of questions** | Worked out for each case from the facts that could still change the outcome |
| **Handling of "unable to determine"** | "Cannot tell" is an answer, and it comes with what would settle it |
| **Routing** | The hole says who should answer it. What to do when nobody answers is process policy and is still designed |
| **State kept while waiting** | Held in the hole and its record, under one key |
| **Workflow charts and state machines** | The loop above, for the parts of a workflow that exist to gather what a decision needs |
| **Boundary tests** | Found from the function and stored as cases that can be run again |
| **Audit logging** | The record of fillings: who proposed each answer and who confirmed it |

Three properties of a system change as a result.

- **The rule is stated once.** The parts of forms, question orders and behavioural tests that depend on the decision are derived from the rule as implemented, where before each was specified independently.
- **Each case takes its own path.** A case is asked only for what it needs, and a case that nobody foresaw is handled like any other, because its path is worked out and was never drawn.
- **A change to a rule is a change to a rule.** The structure around it follows.

## Two reasons for a workflow

A workflow can exist for either of two reasons, and they are fundamentally different.

- **The designer did not know what information would be available.** The steps manage the *state of knowledge*: what has been established and what has not.
- **The order of events matters.** The steps manage the *state of the world* and the actions performed on it.

Only the first kind can be derived from what a decision lacks.

| Workflow step | Why it exists | Derivable from holes? |
|---|---|---|
| Ask for income | The decision needs a missing fact | Yes |
| Ask whether the applicant owns property | The decision may depend on it | Yes |
| Request a missing calculation | The decision cannot proceed without it | Yes |
| Request further evidence where the evidence is insufficient | A requirement for knowledge is unresolved | Yes |
| Obtain approval before funds are transferred | The order of actions is consequential | Not necessarily |
| Wait for a statutory cooling-off period | Time is part of the process | Not necessarily |
| Reverse a failed payment | An action in the world needs compensation | Not necessarily |
| Send a reminder after thirty days without a reply | Process policy about waiting | Not necessarily |

A mortgage application shows the difference. Its lending policy may depend on forty facts, and a conventional system holds an elaborate tree that governs the order in which they are requested. That tree is not the lending policy. It is an attempt to foresee how the information the policy needs will become available. With holes the two are separate: the policy decides whether the mortgage can be granted, and the holes say what still has to be established. The order in which the information arrives need not be fixed in advance.

## What remains

The argument should not be taken further than it goes. Six things remain to be written.

1. **The rule still has to say what it needs.** A decision function has to accept facts that are absent and return "cannot tell" when it cannot decide. That is a discipline in writing rules, and it replaces the scattered guards with one honest statement.
2. **The facts still have to be declared.** The library works from a declaration of each fact and the values it can take. Declaring them is work, and the results reach only as far as the declaration does.
3. **Some structure exists for other reasons.** A step that the law requires in a certain order, a payment that cannot be undone, a deadline, a compensation when something fails: none of these is about missing knowledge, and each still has to be designed. A hole can state part of this, the span in which a filling is wanted and what a lapse settles, and the library records a lapse and an answer that has gone stale. What follows from them is still decided by the engine and the host.
4. **Escalation is process policy.** A hole says who should supply a fact. If that party has not answered after thirty days, whether to remind them, ask someone else, refer the case or close it is a decision about the process.
5. **Requirements still need tests of their own.** Tests derived from a function record what the function does. If a discount was meant for customers over 65 and the code says 55, the derived tests will faithfully surround 55. Whether the implementation does what it should is established by tests written independently of it.
6. **Working things out costs calls.** A derived path is found by calling the decision function many times. For a decision with few facts that is cheap. For a function with many facts the search may stop at its limit, and it says so.

The library is therefore not a workflow engine. It supplies what a workflow engine, a form or an agent needs in order to **stop being told the path in advance**.

## What holds while a case waits

A drawn process also says, without anyone noticing, what holds while a case waits. The case sits at a step, and the step is called "funds held, awaiting evidence". Take the drawing away and that has to be said somewhere else, so a hole can carry **what stands meanwhile**: the agent holds the deposit, the pump keeps running, the goods stay on the shelf. It also carries the ground, and there are three. A rule may speak of this very matter. A general rule may cover it as one of a kind. Or it may stand on **bare fact**: that is how things lie, and nobody has said that they should.

The third is worth the most to the owner of the rules. An agency whose agent has kept every deposit while a report was missing has been following a rule for years. Nobody wrote it, nobody confirmed it, and nobody can be asked why. Once the hole says "on bare fact", the manager can write that rule down, write a different one, or decide that a third party should hold the money.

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

*Limitation:* the library carries what stands and the ground it is given. It does not find either, and it passes no judgement on them.

## Scale of the effect

No figure is offered here for how much code is saved, because the proportion depends on the system and has not been measured. What can be said is where to look. In an existing decision system, count the lines that mention the decision's inputs without being part of a rule: the checks, the defaults, the lists of required fields, the branches of the workflow and the tests. That is the code this chapter is about.

The next chapter describes the systems that are built when that code is derived.

---

Previous: [Passing a hole](04_passing_a_hole.md) | [Contents](../index.md) | Next: [Architectures](06_architectures.md)
