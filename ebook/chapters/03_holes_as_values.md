# 3. Holes as values

A program that makes decisions is often short of something: a fact that has not arrived, a calculation that has not been written, a rule that nobody has thought to state. This is the ordinary condition of such a program, and how a language or a framework lets the program *represent* what it is short of decides what the rest of the system can do about it.

This chapter therefore begins with the ways in which missing knowledge is usually represented, and shows what each of them leaves out. It then describes what changes when a gap is held as a value. The most important change is that **a request for knowledge can be passed from one part of a system to another as a single unit**, together with everything that is later supplied for it. That property answers several long-standing problems of system architecture, and the next chapter is given to it.

## Missing knowledge in conventional programs

A program most often represents something that is not known in one of three ways:

- **An empty value**, such as `None` or `null`. It says that nothing is there. It does not say why, who could supply it or what depends on it.
- **A default.** The program carries on as though the value were known. An unstated fact is commonly read as "no", and the answer that follows looks like any other answer.
- **An error.** The computation stops. What it had already worked out is lost, and the message is written for a programmer.

A rules engine or a decision table adds a fourth: **a rule that does not fire**. Nothing is reported at all.

In each of these the program knows less about its own gap than the people around it need to know.

None of this is forced on a programmer. A careful team can define result types that distinguish "unknown" from "no", validate its forms, analyse which inputs an answer depends on and measure how much of a policy is covered. Each of these exists somewhere. What a conventional system does not have is **one abstraction centred on what is missing**, so every team assembles the machinery for itself, and two teams' versions do not fit together. That is the comparison made below: the conventional approach on one side, and on the other what a standard form for a gap provides without further work.

## Holes as values

In hole-form a gap is *a value like any other*. It can be passed on, stored, counted, shown to a person and checked against. Seven things follow from that.

| | Conventional approach | What a standardised hole provides |
|---|---|---|
| **Not known** | Usually an empty value, a default or an error. A result type where a team has defined one | A hole that says what is missing and which questions need it |
| **Not known and false** | Often treated as the same, unless the program was written to keep them apart | Kept apart. "Cannot tell" is an answer in its own right |
| **Which inputs are needed** | Usually declared once in advance as required fields | Worked out for each question from what is already known |
| **When something is missing** | Usually the computation stops | The questions that are waiting are listed with the gap, and they can be answered once it is filled |
| **Who may supply an answer** | Whoever calls the code | Anyone may propose an answer. The engine checks it, and a rule, a repair or code needs a named person to confirm it |
| **Whether an answer can be relied on** | Needs dependency analysis written for the purpose | The library can show whether any fact not yet supplied could change the answer, over the states it explored |
| **How complete a system is** | Needs a measure of coverage written for the purpose | The holes can be counted, ranked and followed as they are closed |

The table shows what a system gains at each point taken alone. The largest gain comes from a property that runs through all seven rows, which is that a hole can be passed from one part of a system to another. The next chapter describes it.

---

Previous: [Holes](02_holes.md) | [Contents](../index.md) | Next: [Passing a hole](04_passing_a_hole.md)
