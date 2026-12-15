# 6. Architectures

Once every gap is reported in the same form, several kinds of system can be built around it. One hole can be shown to a person, turned into a field of a form, offered to an agent as a tool, or handed to a language model to draft an answer. In every case the engine decides whether the answer is accepted.

![hole-form sits between engines and the people, host systems, agents, language models, developers and auditors that deal with what is missing](../../docs/images/architecture.svg)

[The use cases](../../docs/use-cases.md) describe each of these in turn with the functions that do the work and what a trial on outside code showed.

## Interviews

A form, a chatbot or a call-centre script usually asks every question, including questions whose answers can no longer affect the outcome. With the finder, the interview works out after each answer **which facts could still change the outcome**. It asks for one of them and stops as soon as the question is settled. This avoids questions that can no longer matter. It does not claim the cheapest order of asking, which also depends on what each fact costs to obtain. It can also keep asking until the answer is *stable*, which means that no fact left unasked could change it.

## Language models and agents

A language model can be shown a hole together with the request written for a person and any earlier proposals that were refused, each with the reason it was refused. The model can then draft a rule, choose one of the repairs that the hole lists or write a function.

- **The model proposes and never decides.** The engine checks each proposal, proposed code is run against the test cases, and a named person confirms before anything is used. The test run does not isolate the code from the machine, so a developer reviews a drafted function before it is run.
- **An agent fetches only what a question needs.** The missing facts of a question are offered to an agent as tools. The agent calls only those tools, so it fetches the facts that matter and leaves the rest.

## Forms, schemas and tools

An engine can say what its rules will need before any case exists: every fact that one of its questions could ask for. `views.interface()` turns that into the list of facts a host system has to collect:

- as a **JSON Schema** for a form or an API;
- as **tool descriptions** for an agent.

When the rules change, the form, the schema and the tools are generated again from the rules.

## Existing decision code

A program that answers questions from facts can be given to the finder *as it stands* with no change to its code.

- **Incompleteness.** The finder reports the facts the program lacks and the questions that no fact can settle. A fact that the program is supposed to use and that the finder never reports is a fact the program ignores.
- **Boundaries nobody wrote down.** `cases.boundary_map` finds the amounts at which the answer changes, including amounts the program works out from several inputs.
- **Tests for code that has none.** For each boundary the library stores two cases, one just under it and one just over it. Run again after an edit, they **name each case whose answer has changed**.
- **Two versions compared.** `cases.differences` returns the cases on which two versions of a function give different answers.

## Briefs for developers

When a calculation is missing, the hole serves as a brief for the developer who will write it. It contains:

- the return values, the inputs and the thresholds;
- the test cases with their expected results;
- the checks the function has to pass.

The library runs the finished function against those test cases, and the function is used *only after a named developer has registered it*.

## Readiness and audit

- **Readiness before going live.** `views.readiness()` shows what still blocks each question, who has to act and which single answer would unblock the most questions.
- **A record for audit.** The ledger holds each filling with who proposed it, who confirmed it, which holes it closed and which new ones it raised. A filling can be withdrawn, and the record then shows which holes are open again.
- **Rules built up from the questions actually asked.** The holes that real questions raise show which rule to write next.

## Several engines

Different engines can report what they are missing in the same format. `holeform.conform()` checks that an engine uses the format correctly, so the forms, the agents and the people around them deal with one kind of report whichever engine raised it.

The last chapter describes the parts of the library with which these systems are built.

---

Previous: [Hard-coded decisioning and workflow](05_hard_coded_decisioning_and_workflow.md) | [Contents](../index.md) | Next: [The library](07_the_library.md)
