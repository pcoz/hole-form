# 1. The problem

This chapter describes the difficulty that the library addresses. It is a difficulty that most people who have used a decision system will recognise, from either side of the counter.

## Programs that cannot answer

Some programs answer questions by applying written rules to the facts of a case:

- a tenancy system decides whether a landlord may keep part of a deposit;
- a claims system decides whether a claim is covered;
- a benefits screener decides whether a household is likely to be eligible.

Sooner or later such a program meets a question it **cannot answer**, usually for one of five reasons:

1. **A fact is missing.** Something about the case was never supplied.
2. **A calculation is missing.** The rules call for a calculation that was never written.
3. **A rule is missing.** The rules do not cover the situation.
4. **Two rules clash.** They contradict each other.
5. **A choice is open.** The rules allow more than one course in the case and leave it to someone to choose.

Most programs handle this badly. They return an error or a vague "unable to determine", and somebody has to work out what went wrong. That takes time, and the person who could have fixed the problem in a minute, such as the tenant who knows when the notice was given, is *never asked*.

## Programs that always answer

A second kind of program is worse off. It gives an answer every time, and nobody can tell which of its answers rest on a fact that was never asked for.

A benefits screener is a fair example. It asks for the size of a household and its income and then gives a result. If it was never told whether anyone in the household is elderly or disabled, it counts that as "no" and carries on. The result looks the same as a result reached with every fact in hand, and the person reading it has no means of telling the two apart.

## A different treatment of what is missing

**This library explores a novel way of dealing with both.** It treats each thing a program is missing as an item with a name, a standard form and a person who can supply it. A system can then pass the item to that person, check the answer and keep a record of it. The idea is borrowed from programming languages where such a gap is called a *hole*, and the next chapter introduces it before the library's own use of the word.

---

[Contents](../index.md) | Next: [Holes](02_holes.md)
