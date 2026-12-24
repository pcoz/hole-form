# 2. Holes

The library takes its name and its central idea from programming languages. This chapter describes the idea as it is used there, and then the library's extension of it to programs that make decisions.

## Holes in programming

In Haskell, Agda, Idris and Lean, a programmer can leave part of a program unwritten and mark the place. The compiler accepts the unfinished program. It calls the gap a **hole** and helps the programmer with it:

- it reports **what would fit**: the type that the missing expression must have and what is available to build it from;
- it goes on **checking the rest** of the program around the gap;
- it **checks each filling** as the programmer supplies it.

Program sketching takes the idea a step further. A programmer writes a program with holes in it, and a synthesiser searches for fillings that pass the programmer's tests.

In each of these the gap is *useful*. It tells the programmer what is wanted there, and whatever is put there can be checked.

## Holes in rules and facts

**hole-form applies the same idea to a program that makes decisions.** Such a program can have a gap in what it knows: a fact about the case that nobody supplied, a calculation that nobody wrote, a rule that nobody wrote, or a choice that the rules leave to someone. When the program meets such a gap while answering a question, it writes a short report of it. That report is a **hole**, and it states:

- **what is missing** in the words of the rules;
- **which questions are waiting** for it;
- **who is able to supply it**;
- **how a proposed answer will be tested**;
- where it matters, **by when it is wanted**, what follows if nothing comes, and how long an answer stays good;
- where it is known, **what stands while it is open**, who keeps it so, and whether anyone ever said that it should.

The table sets the two side by side.

| | A hole in a typed program | A hole in hole-form |
|---|---|---|
| **What is missing** | An expression | A fact about the case, a calculation, a rule, a decision between two rules that clash, or a choice between courses that the rules allow |
| **When it is found** | When the program is compiled | When the program is asked a question, or when the library tests the program from outside |
| **What a filling must satisfy** | A type | The values the fact may take, test cases taken from the rules, and a check by the program that the answer conflicts with nothing |
| **Who fills it** | The programmer | The person who holds the facts, the owner of the rules, a developer, or for a choice the person who has the say. A program or a language model may propose |
| **What happens after** | The program compiles | The filling is recorded with who proposed it and who confirmed it, and the waiting questions are answered |

hole-form adds three things that a compiler's holes do not have:

1. **A hole is addressed to a person.** The library writes the request in plain words for whoever can supply what is missing: the person who holds the facts, the owner of the rules, a developer, or for a choice the person who has the say.
2. **Someone answers for each filling.** A rule, a repair or a piece of code is used only after a *named person* has confirmed it, and the record shows who that was.
3. **Holes can be found from outside.** A program that was never written to report its gaps can still have them found. The library calls it many times with different facts and works out what it is missing.

The diagram follows one hole from the question that raised it to the recorded answer.

![The life of a hole: a question the engine cannot answer becomes a hole, a proposal is checked, and the filling is recorded](../../docs/images/life-of-a-hole.svg)

The next chapter sets out what becomes possible once a gap is treated in this way.

## Related work

Other systems have dealt with parts of the same problem, and hole-form is indebted to the line of work they belong to.

- **XACML**, the OASIS standard for access control, lets a decision come back as *Indeterminate* with the missing attributes named, so that the caller can supply them and ask again.
- **Policy engines and interview systems** such as Open Policy Agent, Oracle Intelligent Advisor and docassemble can carry on with some inputs unknown, or work out which question to ask next.
- **Knowledge-based systems** such as IDP-Z3 and s(LAW) reason with facts that are unknown and can show which of them matter to an answer.

hole-form gives the missing item itself a standard form. It covers missing calculations, missing rules, clashes and open choices as well as missing facts, and it carries the test of an answer and the record of who supplied it.

---

Previous: [The problem](01_the_problem.md) | [Contents](../index.md) | Next: [Holes as values](03_holes_as_values.md)
