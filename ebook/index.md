# Holes as Values

### A short book on hole-form: the idea, what it makes possible and how to build with it

A program that decides things by rule is often short of something it needs: a fact, a calculation or a rule. This book is about **a standardised representation of a system's knowledge deficits, together with the means of discovering them, communicating them, resolving them and recording them**. What is missing is treated as *a value in its own right*, so that a system's ignorance can have an identity, an interface, a lifecycle and a history.

There is an inversion in this. In conventional software, interfaces are defined through which systems communicate what they know. With holes, interfaces can be derived through which systems communicate **what they do not know**.

The idea is borrowed from programming languages, where a marked gap in a program is called a **hole**. The book describes that origin and the extension of it to programs that make decisions. It then sets out what a standard form for missing knowledge provides that a conventional system has to assemble for itself, above all the passing of **a request for knowledge as a single unit** that says who should answer it, and the loose routing between systems that follows. From there it argues that a formal representation of what a system does not know lets a great deal of hard-coded decisioning and workflow be derived from the rules, where today it is written by hand.

The book has seven short chapters. The first five are about the idea and can be read without any knowledge of the library. The last two are about what is built with it.

## Contents

| | Chapter | Subject |
|---|---|---|
| 1 | [The problem](chapters/01_the_problem.md) | Programs that cannot answer, and programs that answer when they should not |
| 2 | [Holes](chapters/02_holes.md) | The idea in programming languages, and its extension to rules and facts |
| 3 | [Holes as values](chapters/03_holes_as_values.md) | How missing knowledge is usually represented, and what a standard form for a gap provides |
| 4 | [Passing a hole](chapters/04_passing_a_hole.md) | A request for knowledge as one unit, self-routing, what a check of an answer does and does not establish, and loose routing between systems |
| 5 | [Hard-coded decisioning and workflow](chapters/05_hard_coded_decisioning_and_workflow.md) | The code written by hand around a decision, and what becomes of it when a program can say what it lacks |
| 6 | [Architectures](chapters/06_architectures.md) | Interviews, language models and agents, generated forms, existing decision code, audit |
| 7 | [The library](chapters/07_the_library.md) | What the library does, its limitations and where to read further |

## Reference

The book explains. The reference documents specify.

| Document | Contents |
|---|---|
| **[Guide](../docs/guide.md)** | Each part of the library with an example that runs |
| **[Specification](../docs/specification.md)** | The format, field by field |
| **[Use cases](../docs/use-cases.md)** | The situations in which the library is used |
