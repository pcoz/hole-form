# hole-form specification

This document specifies the format that the package `holeform` implements, and the behaviour of the package around it. The docstrings of the package cite sections of this document by number ("1.8", "2.4", "6.1"). If this document and the code of the package differ, the code is authoritative.

## Contents

- [0. Introduction](#0-introduction)
- [1. Format](#1-format)
- [2. Proposals](#2-proposals)
- [3. Harness](#3-harness)
- [4. Ledger](#4-ledger)
- [5. Views](#5-views)
- [6. Engine interface](#6-engine-interface)
- [7. Package](#7-package)
- [8. Searches](#8-searches)
- [9. Finder](#9-finder)
- [10. Threshold cases](#10-threshold-cases)
- [11. Wrapper](#11-wrapper)
- [12. Command line](#12-command-line)
- [13. Stability check](#13-stability-check)
- [14. Stable answers](#14-stable-answers)
- [15. Order of the search](#15-order-of-the-search)
- [16. Cases that show a hole](#16-cases-that-show-a-hole)
- [17. The record of the search](#17-the-record-of-the-search)
- [18. Wording of reports](#18-wording-of-reports)
- [19. Boundaries](#19-boundaries)
- [20. Thresholds on a worked-out amount](#20-thresholds-on-a-worked-out-amount)
- [21. Maps, stored cases and comparisons](#21-maps-stored-cases-and-comparisons)
- [22. Amounts declared by range](#22-amounts-declared-by-range)

## 0. Introduction

A **reasoning engine** (below, "engine") is a program that answers questions from written statements and the particulars of a case, and gives the grounds of each answer. A **host system** is any program that uses an engine and supplies it with the particulars of cases.

A **hole** is a report of something an engine needs in order to answer and does not have. It is written in enough detail to serve as the specification for whatever supplies it. The engine reports each hole as a JSON object in the format of section 1. A person, a program or a language model may then propose a filling, and the engine decides whether to accept it. Each repository that uses the format reads the package at a pinned release (7.3).

The package holds the format of a hole, the format of a proposal, the harness that runs a proposed function against a hole's cases, the record of fillings, the views built from holes, and the fixed sentences. The package does no reasoning. The engine finds the holes, decides whether a proposed rule closes a gap, and decides whether two things clash. Wherever such a decision is needed, the package calls the engine through the interface of section 6.1.

The package can also find the holes of a program that answers a question from a set of facts (section 9). It does this by calling that program's decision function with different facts filled in, so the reasoning stays the program's own. A hole found by calling a function is as reliable as that function. Sections 8 to 12 describe the searches, the finder, the threshold cases, the wrapper and the command line. Sections 13 to 18 describe the stability check, the option for stable answers, the order of the search, the cases that show a hole, the record of the search, and the wording of reports. Sections 19 to 22 describe boundaries, thresholds on a worked-out amount, maps with stored cases and comparisons, and amounts declared by range.

There are five kinds of hole: a missing fact, a missing computation in three grades, a missing rule, a clash, and a choice between courses in a case. A search that stopped at a limit is reported in a separate object, the **limit notice** (1.6). A hole may also carry the span in which a filling is wanted, the time the fact asked for is true of, and how long a filling stays good (1.10).

Two limitations apply to any use of holes. The package holds both as fixed sentences (`holeform.LIMITS`), and every view and every acceptance prints them (5.4).

1. Holes depend on what was written and what was asked. An engine can report a hole only for something its rules mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole for it.
2. A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has not been closed. A named person has to confirm that a rule says what its owner meant.

### 0.1 Uses

Each use of the format rests on particular parts of it.

| Use | Parts of the format |
|---|---|
| Briefing a developer to write code | The fields of a missing computation (1.3): returns, inputs, thresholds, cases and checks. The harness (3) |
| Drafting answers with a language model | Proposals and acceptance (2). A model can only propose, and every rule and repair needs a named person's confirmation |
| Defining the facts a host system must collect | The host interface (5.1): a table, a JSON Schema and a list of tools |
| Measuring readiness | The readiness report (5.2) |
| Choosing what to supply next | The next filling in the readiness report (5.2), worked out from the ways of settling each question (1.6) |
| Sending each hole to the person who can fill it | The `for_whom` field (1.1) and the sentences for each addressee (5.3) |
| Asking the person who has the say to choose between courses | The choice (1.9) and its proposals (2.2 to 2.4) |
| Saying by when a filling is wanted, and how long it stays good | The field `time` (1.10), proposals in time (2.4) and the ledger in time (4.4) |
| Saying what stands while a hole is open, and on what ground | The field `meanwhile` (1.11), its sentences (5.3) and its listing in the readiness report (5.2) |
| Keeping a full trail | The record of fillings (4) |
| Finding the holes of a program that answers from facts | The finder (9), the wrapper (11) and the searches (8) |
| Writing the cases a developer's function must pass | The threshold cases (10) |
| Checking hole sets kept in files | The command line (12) |

## 1. Format

### 1.0 Terms

| Term | Meaning |
|---|---|
| **piece** | A set of statements that an engine holds under one name and version |
| **statement** | One rule of a piece, as its owner wrote it |
| **thing** | Something a piece speaks of. In a case it is so or not so, takes one of a list of named values, or is an amount |
| **case** | The particulars supplied for one matter |
| **particular** | One item of a case, as given |
| **report** | An item of a case given by someone other than the holder of the case, with its source |
| **question** | A request for an answer, put to a piece and a case |
| **owner** | The person responsible for a statement or a piece |
| **holder of the case** | The person or system that has the particulars of the matter |
| **developer** | The person who writes a function for a missing computation |
| **proposer** | Whoever offers a filling: a person, a program or a language model |
| **phrase** | The words by which the piece itself names a thing or a statement |
| **decider** | The person who has the say over a choice in a case (1.9) |
| **addressee** | One of the four parties a hole can be addressed to: the owner, the holder of the case, the developer or the decider. Only a choice is addressed to the decider |
| **instant** | A calendar date or a date and time with its offset (1.10) |

Every value in the format is JSON, and no value is a floating-point number. An exact number is written as a string in the notation of the piece. In the tables below, "string" means a non-empty string unless the table says otherwise.

A **statement reference** is `{"piece": string, "number": integer or non-empty string, "text": string}`. Its `piece` must be one of the pieces named in the hole's `in`. A list of statement references names each statement (by piece and number) at most once.

A **blocked question** is `{"question": string, "stands": "open" | "refused" | "leaning" | "supposed"}`. A list of blocked questions names each question at most once. The values `leaning` and `supposed` mark a question that was answered on the strength of something the engine does not hold: the answer was given as a leaning, or under a supposition.

The format is closed. An object carries every field of its table and no other field. A missing field is a fault, and so is a field that the table does not list. A field that the table allows to be null is present with the value null.

### 1.1 Common fields

Every hole carries the following fields.

| Field | Type | Contents |
|---|---|---|
| `form` | string | `"hole/1"` |
| `kind` | string | `"missing fact"`, `"missing computation"`, `"missing rule"`, `"clash"` or `"choice"` |
| `about` | list of phrase | The things the hole concerns, in the words of the piece, each named once. For a clash the list is empty, because the members say what the clash concerns. For every other kind it is not empty and contains the hole's `thing` or `target` |
| `in` | list of piece reference | Each is `{"piece": string, "version": string or null, "fingerprint": "sha256:" followed by 64 lower-case hexadecimal digits}`. The list holds at least one piece and names each piece once. It holds more than one piece where the hole lies across pieces |
| `case` | case reference or null | `{"name": string or null, "fingerprint": "sha256:…"}`. Null where the hole concerns a piece and a set of questions with no case |
| `blocks` | list of blocked question | The questions waiting on the hole, in the engine's order of questions. The list holds at least one question |
| `for_whom` | string | The party who can fill the hole: `"owner"`, `"holder of the case"`, `"developer"` or `"decider"`. The kind of hole fixes this value, as each kind's section states. Any other value is refused |
| `owner` | string or null | The name of the owner, where the piece records one |
| `position` | list of integer or string | An ordering hint from the engine that gives the hole's place in the piece's own order, for example the place of the thing in the order things were introduced, or the lowest statement number among the members. It is used only for ordering and is not shown to a person |
| `key` | string | `"sha256:…"`. The hole's identity, computed by the package (1.7). It is not shown to a person |
| `said` | object | `{"owner": string, "holder of the case": string, "developer": string}`, and for a choice also `"decider": string`. One paragraph of fixed sentences for each addressee (5.3), computed by the package from the other fields |

A hole may also carry the optional field `time` (1.10). A hole without it validates, and has the bytes, the key and the sentences it would have had before the field existed.

A hole of any kind may carry the optional field `meanwhile` (1.11), which says what stands while the hole is open. The same holds of a hole without it.

An engine supplies a hole without `key` and `said`. The function `form.finish(raw, internal)` validates the hole as the engine supplies it. It then puts the fields whose order the package sets into that order (1.8), writes the sentences of the checks and the repairs, and adds `key` and `said`. If the engine supplies its own `key` or `said`, `finish` discards them and computes them again. The function `form.validate(hole, internal)` checks a finished hole. It computes the key, the orders and the sentences again, and refuses a hole whose values differ.

Some fields can hold `{"not worked out": reason}` in place of a value, for use when the engine could not work the value out. The reason is a non-empty string, and the object holds no other field. An empty list means that the engine did work the value out and there is nothing to list. The following fields are the only ones that may be not worked out.

| Kind | Fields that may be not worked out |
|---|---|
| missing fact | `needed_by`, `each_value` |
| missing computation | `inputs` (grade 3 only), `thresholds`, `cases`, `needed_by` |
| missing rule | `unsettled`, `examples`, `form_wanted`, `needed_by` |
| clash | `repairs`, and the `changes` of each repair |
| choice | `allowed_by`, and the `leads_to` of each course |
| any kind carrying `time` | `if_unfilled` of `time.wanted` |
| any kind carrying `meanwhile` | the whole field |

Every identity field, every structural field and every addressee field must be given.

### 1.2 Missing fact

A missing fact is a thing that the questions depend on, which the case does not supply and no accepted computation supplies. The holder of the case is asked for it.

| Field | Type | Contents |
|---|---|---|
| `thing` | phrase | The thing |
| `takes` | string | `"so or not so"`, `"one of"` or `"an amount"` |
| `values` | list of string | For `"so or not so"`, the list `["so", "not so"]`. For `"one of"`, at least two named values in the piece's order, each named once. For `"an amount"`, an empty list |
| `unit` | string or null | For an amount, the unit that the piece declares, or null. Null for a thing that is not an amount. The package carries the unit and does not interpret it (7.4) |
| `needed_by` | list of statement reference, or not worked out | The statements that use the thing |
| `each_value` | list, or not worked out | The answer that each value on its own would settle, and how firmly. For `"so or not so"` and `"one of"`, each row is `{"value", "question", "outcome", "holds"}`, with `value` among `values`. For an amount, each row is `{"range", "question", "outcome", "holds"}`, where the ranges follow the thresholds that the statements use (for example `"below 5,000"`). Every `question` is one that the hole blocks |
| `may_be_unknown` | boolean | Whether the holder of the case may answer "not known". It is always `true` in this release, and the hole then stays open |
| `standing_wanted` | list of string | The standing that a filling must come with: `"source"`, `"firmness"`, both in that order, or neither. The engine supplies this list |

`for_whom` is always `"holder of the case"`.

### 1.3 Missing computation

A missing computation is a thing that statements use and that the piece declares to be worked out from other things of the case, where no accepted calculation exists yet. A thing is a computation because the piece declares that it is worked out from named things of the case. The package does not infer this from the wording of the phrase.

| Field | Type | Contents |
|---|---|---|
| `thing` | phrase | The thing to be supplied |
| `grade` | integer | 1, 2 or 3, as described below |
| `returns` | list of string | The values that the calculation returns: `["so", "not so"]`, or the thing's named values. The list holds at least one value, each named once. `"cannot tell"` is always allowed beside them and is not listed |
| `inputs` | list, or not worked out | The facts of the case that the calculation can work from, each named once. Each is `{"thing", "takes", "values", "unit"}`, under the rules of 1.2 for `takes`, `values` and `unit`. Grades 1 and 2 must give this list. Grade 3 may give it as not worked out |
| `definition` | object | Grade 1: `{"equation": expression}`, a non-empty expression written as data in a declared equation form. Grade 2: `{"words": string, "source": statement reference}`. Grade 3: `{"none": true}` |
| `contract` | object | Fixed by the package and the same for every hole: `{"returns": "one of the hole's returns, with grounds naming the inputs it used", "or": "cannot tell, naming what is missing", "never": "a guess"}`. Any other value is refused |
| `thresholds` | list, or not worked out | The distinctions that the statements use. Each is `{"input", "comparison", "amount", "unit", "used_by"}`. `input` is one of the declared inputs. `comparison` is `"at least"`, `"more than"`, `"at most"` or `"less than"`. `amount` is a string, `unit` is a string or null, and `used_by` is a list of statement references |
| `cases` | list, or not worked out | The boundary cases that the engine generates, as described below |
| `checks` | list | The consistency checks that any filling must pass (3.2). The engine gives each as `{"check": name}`, and names each check once. The package writes each as `{"check": name, "said": sentence}`, in the order of the table in 3.2 |
| `needed_by` | list of statement reference, or not worked out | The statements that use the thing |

The grade depends on how fully the piece defines the calculation.

| Grade | How the piece defines the thing | Requirement | `for_whom` |
|---|---|---|---|
| 1 | As an equation | No code. A checked component outside this package evaluates the equation. The hole stays open until that component is available, or while an input amount is missing, in which case the missing amount is a missing fact. Nobody proposes a filling for a grade 1 hole | `"holder of the case"` |
| 2 | In words | A function. The hole and the words go to a developer, or to a language model as a proposer. The function is untrusted until it passes the harness and a named developer registers it | `"developer"` |
| 3 | Not defined | A definition. The hole goes to the owner as a question, and the owner's answer turns it into a grade 1 or grade 2 hole. A function offered for a grade 3 hole is refused without being read | `"owner"` |

A **case** of a missing computation is `{"name": string, "inputs": {thing: value}, "expected": value or null, "why": string, "follows": [{"value", "question", "outcome", "holds"}]}`. No two cases share a name. Each key of `inputs` is a declared input, and each value is a string.

`expected` is one of `returns` where the piece itself fixes the value. The piece fixes it when the thing's own declaration names the threshold: a tenancy that must run "two years or more" is "not so" at one day under two years. Where the piece fixes nothing, `expected` is null, and only the consistency checks apply to that case.

`follows` says what each allowed value would mean for the questions. In each row, `value` is one of `returns` and `question` is a question that the hole blocks. Where `follows` is not empty, at least two of its rows for the same question must have different values and different outcomes. This is what makes the case a boundary case.

### 1.4 Missing rule

A missing rule is reported for a class of cases in which a thing asked about stays unsettled however the known facts turn out, so that no fact from the holder of the case would settle it. The owner is asked to write the rule.

| Field | Type | Contents |
|---|---|---|
| `target` | phrase | The thing that stays unsettled |
| `unsettled` | list of condition, or not worked out | The class of cases. Each condition is `{"thing": string, "value": string}`, and the conditions apply together. An empty list means every case |
| `examples` | list, or not worked out | Up to two cases of the class, in each of which the target could be so and could be not so. Each example is an object `{thing: value}` with string values, and it gives every condition of `unsettled` its value |
| `form_wanted` | list, or not worked out | The forms that a statement settling the class could take. Each is `{"kind": the engine's name for the kind of statement, "about": [phrase], "to": phrase, "said": a sentence with blanks}`. The engine supplies these forms |
| `choice` | object or null | Used where the piece already contains two or more readings and the owner has not said which applies: `{"readings": [{"value": string, "text": string, "cites": [statement reference]}]}`, with at least two readings and each value named once. Null otherwise |
| `needed_by` | list of blocked question, or not worked out | The same list as `blocks`, repeated so that the hole can be read on its own |

`for_whom` is always `"owner"`.

### 1.5 Clash

A clash is the smallest set of statements, or of statements and particulars, that cannot all be true together. The package and the engine do not repair a clash. They list possible repairs, and a person chooses one or writes another.

| Field | Type | Contents |
|---|---|---|
| `members` | list | The members of the clash, at least one. Each is `{"what": "statement" \| "particular" \| "report" \| "supposition", "piece": string or null, "number": integer, string or null, "text": string, "owner": string or null, "source": string or null, "firmness": string or null}`. A statement carries its piece and number, and a named piece must be in `in`. Each member appears once, judged by `what`, `piece`, `number` and `text`. The engine gives a minimal set: removing any member leaves a set that can all be true together |
| `where` | string | `"within a piece"`, `"across pieces"`, `"in the case"`, `"between the case and the piece"`, `"among reports"` or `"under a supposition"` |
| `repairs` | list, or not worked out | The repairs that can be listed mechanically. Each is `{"repair": "hold normally" \| "make an exception of" \| "withdraw", "member": member, "other": member or null, "changes": [{"question", "from", "to"}] or not worked out}`. `member` and `other` are given by `what`, `piece`, `number` and `text` only, and each must be a member of the clash. A repair of the kind `"make an exception of"` names the `other` member, and `other` is always a different member from `member`. Each question in `changes` is a question that the hole blocks. The package adds a `said` sentence to each repair |
| `also` | list of string | Other addressees who hold a member, each named once. The list does not include the party in `for_whom` |

`for_whom` follows from the members. A clash made up only of statements is addressed to the owner. A clash made up only of particulars and reports is addressed to the holder of the case. A clash that mixes the two is addressed to the owner, and `also` names the holder of the case.

### 1.6 Hole sets and limit notices

An engine hands over its holes in a **hole set**.

| Field | Type | Contents |
|---|---|---|
| `form` | string | `"hole-set/1"` |
| `of` | object | `{"answer": question}` for one answer, or `{"questions": [question]}` for a piece and a list of questions. The list holds at least one question and names each once. The questions of the set are in the engine's order |
| `holes` | list of hole | Finished holes, each valid and each with a different key, in the order of 1.8. Every question that a hole blocks is a question of the set, and each hole's `blocks` follow the set's order of questions |
| `ways` | list | One entry for each question that some hole blocks, in the set's order of questions. Each entry is `{"question", "ways": [[key, …], …] or not worked out, "complete": boolean}`, as described below |
| `limits` | list of limit notice | The limit notices described below. Each blocks only questions of the set |
| `not_mapped` | list | Things the engine reported that have no place in this format, each `{"from": string, "said": string}`. The list is empty for an engine that produces the format directly |
| `complete` | boolean | True only where the engine finished every search that produced the set and `not_mapped` is empty |
| `engine` | object | `{"name": string, "version": string}` |

A **way** is a smallest group of holes which, once all are filled, settles a question. A question can have several ways. A way is not empty, names each key once, and names only holes of the set that block its question. No way of a question contains another way of the same question. In an entry of `ways`, `complete` is false where the engine's search for ways was cut short. It must be false where `ways` is not worked out. The function `form.make_set(...)` sorts the holes and the ways into the package's order and validates the set.

A **limit notice** reports that the engine stopped a search because it reached a limit on time or steps. A limit notice has no `kind`.

| Field | Type | Contents |
|---|---|---|
| `form` | string | `"limit/1"` |
| `limit` | string | The limit that was reached, in plain words |
| `how_far` | object | Counts of the work done, each a whole number (an integer, zero or more) |
| `remains` | string, or list of phrase | The work that was not done. A list is not empty |
| `next_steps` | list | Ways to let the work go further, each `{"step": string, "cost": string or null}` |
| `threshold` | string or null | Used only where the limit is an enclosure of an amount that straddles a threshold. The threshold |
| `ends` | list of two strings, or null | The two ends of the enclosure |
| `width` | string or null | The width of the enclosure. `threshold`, `ends` and `width` are given together or are all null |
| `blocks` | list of blocked question | The questions the search did not reach. The list may be empty |

A hole and a limit notice make different statements. A hole says that the engine finished looking, with what is written and what is given, and found something missing. An engine that stopped at a limit has not finished, so it reports no hole for the part of the work it did not finish. A limit notice says that the engine stopped, names the limit, says how far the work got, and suggests what would let it go further. A limit notice says nothing about whether a fact, a rule or a computation is missing.

The package refuses an object that mixes the two, in the following cases.

- A hole is refused if it carries a limit notice anywhere inside it.
- A hole is refused if the reason of a field that is not worked out is a limit notice, or contains words of stopping. These words are: limit, limits, limited, bound, bounds, budget, cut short, stopped, ran out, run out, gave up, unfinished, not finished, timed out, time ran out, too many steps, deadline and cut off.
- A set that says it is complete is refused if it carries a limit notice, an entry in `not_mapped`, or an entry of `ways` that is not complete.
- A set that says it is not complete must carry a limit notice or an entry in `not_mapped`.
- A set with any entry of `ways` that is not complete must carry a limit notice.

The readiness report (5.2) counts limit notices separately, and it does not report a piece as ready while a limit notice stands.

### 1.7 Identity

A hole's `key` is `"sha256:"` followed by the sha256 of the canonical bytes of its **identity fields**. The **canonical bytes** of an object are its JSON text with every object's keys sorted, no white space, and UTF-8 characters written as they are. A floating-point number, or anything that is not JSON, is refused.

| Kind | Identity fields |
|---|---|
| every kind | `form`, `kind`, `in`, `case` |
| missing fact | `thing` |
| missing computation | `thing`, `grade`, `definition` |
| missing rule | `target`, `unsettled`, `choice` |
| clash | `members`, each reduced to `what`, `piece`, `number` and `text`, with the reduced members sorted by their canonical bytes |
| choice | `matter`, and the `option` names of `between`, sorted |
| any kind carrying `time` | `time`, reduced to `wanted` without its `if_unfilled`, and `true_of`. A hole whose `time` gives neither (only `good_for`) has the identity of the same hole with no `time` |
| any kind carrying `meanwhile` | none of the field. The hole has the identity of the same hole without it |

`good_for` and `if_unfilled` are outside identity, as `standing_wanted` and `each_value` are. A missing fact wanted by one date and the same fact wanted with no date are two holes with two keys, because one may lapse while the other stays open. The fact as it was on one day and as it was on another are also two holes.

`meanwhile` is outside identity too. A key names what is lacking, and what stands may change while the lack does not: a deposit is moved to another holder, and the report is still missing. The fingerprint of the whole hole, which a ledger entry records, does change.

The questions a hole blocks are outside its identity. One missing fact that blocks five questions is one hole with five entries in `blocks`.

The same gap in a new version of a piece is a new hole, because `in` carries the piece's fingerprint. A filling recorded against the old key is not carried over until it has been checked again (4.3).

Two engines that report the same gap in the same piece and case, in the same phrases, produce the same key.

When the owner answers a grade 3 hole, the hole becomes a different hole of grade 1 or 2.

Keys, positions and the engine's internal identifiers are for programs, and the package keeps them out of everything shown to a person. `said` and every view name a hole by the piece's phrases and, within one listing, by its ordinal ("the second of five"). An engine registers the patterns of its internal identifiers as regular expressions (`describe()["internal_patterns"]`, 6.1). Given those patterns, validation refuses a hole, limit notice or set in which any string matches one of them, whether the string is a value or an object's key. The fields `key`, `position`, `fingerprint` and `said`, and the `ways` of a set, are exempt. `position` may hold a program's identifier, and no sentence or view reads it.

### 1.8 Ordering

Holes in a set are sorted by three keys in turn.

1. Kind, in the order clash, missing rule, choice, missing computation, missing fact. A clash comes first because nothing that depends on it can be relied on. A missing rule comes before a computation and a fact because writing the rule can remove the need for either. A choice comes before a computation and a fact because making it can remove the need for what only the other courses wanted.
2. `position`, compared element by element. An integer sorts before a string. Integers sort by value and strings by code point. A shorter position that is a prefix of a longer one sorts first.
3. `key`, as text.

The lists inside a hole and a set are ordered as follows.

| List | Order | Set by |
|---|---|---|
| `blocks`, the `blocks` of a limit notice, and the entries of `ways` | The engine's order of questions, as in the set's `of` | The engine. The package checks it |
| `needed_by` of a fact or a computation | The piece's place in `in`, then statement number (an integer before a string), then text | The package |
| `members` of a clash | Members with a number first, then the piece's place in `in`, then statement number, then `what` in the order statement, particular, report, supposition, then text | The package |
| `checks` | The order of the table in 3.2 | The package |
| The ways of one question | By size, then by the order of their holes given above. The keys within a way follow the same order | The package |
| `cases`, `inputs`, `thresholds`, `values`, and the `stated_in` and `bears_on` of `meanwhile` | The engine's order | The engine |

The same input produces the same bytes on every run and under every hash seed.

### 1.9 Choice

A choice is reported where more than one course is open in a case, the piece allows each, and the piece does not say which is to be taken. The hole states the situation and asks the party who has the say. It differs from the `choice` of a missing rule (1.4), which asks the owner which of two written readings the piece means, for every case. A choice is about one case, and the courses are all allowed. A rule that always makes the choice belongs in the piece as a statement, and where the piece has one the engine reports no hole.

| Field | Type | Contents |
|---|---|---|
| `matter` | phrase | What is to be chosen, in the words of the piece. It is in `about` |
| `between` | list | The courses, at least two. Each is `{"option": string, "text": string, "leads_to": list or not worked out, "bears_on": list}`. `option` is the course's short name, and each name appears once. `leads_to` says what taking the course would settle, as rows `{"question", "outcome", "holds"}`, each over a question that the hole blocks. `bears_on` lists what else the engine holds about the course, as `{"what": string, "value": string}`, for example its cost or how long it takes. The package carries these and does not interpret them. The list may be empty |
| `allowed_by` | list of statement reference, or not worked out | The statements that leave the courses open |
| `decider` | string or null | The name of the party who has the say, where the piece or the case records one |

`for_whom` is always `"decider"`. A choice has four paragraphs in `said`, one for each of the four addressees. A hole of any other kind has three.

The package states the situation and does not choose. Where two courses would both serve, choosing between them may want a cost or a preference that the piece does not hold. The engine may list such things in `bears_on`, and the package passes them to the decider as they are.

**Question:** A program offers two courses for a boiler, and the landlord offers one. What becomes of each?

```python
from holeform import fill, form

hole = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the boiler"],
    "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint("repairs 1")}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": "What happens to the boiler?", "stands": "open"}],
    "for_whom": "decider", "owner": None, "position": [1], "matter": "the boiler",
    "between": [{"option": "repair", "text": "It is repaired.", "leads_to": [], "bears_on": []},
                {"option": "replace", "text": "It is replaced.", "leads_to": [], "bears_on": []}],
    "allowed_by": [], "decider": "Dana Levi",
})
PROGRAM = {"role": "proposer", "what": "model", "name": "a program", "version": "1"}
DANA = {"role": "decider", "what": "person", "name": "Dana Levi", "version": None}
for by, option in ((PROGRAM, "sell the flat"), (PROGRAM, "repair"), (DANA, "replace")):
    read = fill.read_proposal({"form": "proposal/1", "for": hole["key"], "returns": "choice", "by": by,
                               "content": {"option": option, "why": None}, "cost": None}, hole, [hole["key"]])
    print("%s, %s: %s" % (by["name"], option, read["cannot_tell"] or (
        "waits for Dana Levi" if fill.needs_confirmation(hole, "choice", by) else "needs nobody else")))
```

It prints:

```
a program, sell the flat: the option is not one of the listed courses
a program, repair: waits for Dana Levi
Dana Levi, replace: needs nobody else
```

**Answer:** A course that is not listed is not taken. A listed one from a program waits for the landlord. The landlord's own choice needs nobody else.

### 1.10 Time in a hole

Many gaps have time in them. A fact may be wanted by a date, with something settled if it does not come; a fact may be asked about one day and not another; an answer may stay good for a month and then go stale. The optional field `time` states these things. A hole that is wanted between two dates is a different hole from one that is wanted with no end, because what happens when nothing comes is different.

Where `time` is present it is an object with exactly three members, at least one of which is not null.

| Member | Type | Contents |
|---|---|---|
| `wanted` | object or null | The span in which a filling is wanted: `{"from": instant or null, "until": instant or null, "at_close": "stays wanted" or "lapses", "if_unfilled": list, not worked out, or null}`. At least one of `from` and `until` is given |
| `true_of` | object or null | The time the thing asked for is a fact about. One of `{"at": instant}` (so at that moment), `{"within": {"from", "until"}}` (so at some moment of the span, which the filling names) and `{"throughout": {"from", "until"}}` (so for the whole span). Both ends of a span are given |
| `good_for` | object or null | How long a filling stays good: `{"amount": a whole number above zero written as a string, "unit": unit}`. The time runs from the moment the filling says it is true of. For a `throughout` hole it runs from the end of the span the filling is true throughout |

`at_close` says what happens when `until` passes with no filling in force. With `"stays wanted"` the hole stays open and is **late**. With `"lapses"` the hole **lapses** and is no longer to be filled. `at_close` is `"stays wanted"` where `until` is null. `if_unfilled` is given only with `"lapses"`, and is null otherwise. It says what the lapse settles, as rows `{"question", "outcome", "holds"}` over questions that the hole blocks, or it is not worked out. The engine supplies the rows, and the package carries them and writes them into the sentences. A lapse whose consequence the piece does not state is a rule that the piece lacks, which an engine reports as a missing rule to the owner. Passing a hole to another party when its span closes is not part of the format.

**Instants.** An instant is written in one of two notations: a calendar date, `YYYY-MM-DD`, or a date and time with its offset, `YYYY-MM-DDTHH:MM:SS` followed by `Z`, `+HH:MM` or `-HH:MM`. Every instant of one hole is in one notation, and the hole is then a hole **in dates** or a hole **in dates and times**. Dates are compared as days, and dates and times as moments, so that two instants written with different offsets are the same moment when they name it. A date is never compared with a date and time, because the package does not decide where a day begins. Both ends of a span belong to the span, and `from` is not after `until`. An instant that is no real date or time is refused, such as 30 February, an hour of 24 or a time with no offset.

**Units.** A hole in dates counts in `day`, `week`, `month` and `year`. A hole in dates and times also counts in `hour`, `minute` and `second`. A month later is the same day of the following month, or that month's last day where it has no such day. A year later is the same day and month, with 29 February going to 28 February in a year that has none. A date and time is counted in its own offset. A rule that counts months another way gives the engine's own instant in `until`.

**Kinds.** `wanted` may be carried by a hole of any kind. `true_of` and `good_for` may be carried by a missing fact only, and on any other kind they are null.

**The clock.** The package does not read it. Every function that depends on the present moment takes it from the caller, so that the same inputs give the same bytes.

The module `holeform/times.py` holds the functions of time.

| Function | Returns |
|---|---|
| `standing(hole, at)` | Where the hole stands at the moment `at`: `"not yet wanted"` (before `from`), `"wanted"`, `"late"` (after `until`, where the hole stays wanted) or `"lapsed"` (after `until`, where it lapses). A hole with no span is `"wanted"`. `at` is in the hole's notation, and a moment in the other notation is refused in a sentence |
| `good_until(hole, true_of)` | The last instant at which a filling true of the given instant is good, or `None` where the hole has no `good_for` |
| `later(instant, amount, unit)` | The instant that amount of the unit later, in the instant's notation |
| `compare(a, b)` | -1, 0 or 1 as `a` is before, at or after `b`. Instants in two notations are refused |
| `parse(instant)` | The instant's notation, a whole number that orders the instants of that notation, and the instant's parts. What is no real date or time is refused |

A fault of time raises `times.TimeError` with a sentence that names it.

**Question:** Three facts are asked about February, at a moment, within a span and throughout it. Which answers are taken?

```python
from holeform import fill, find, record

SPAN = {"from": "2027-02-01", "until": "2027-02-28"}
ASKED = {"the keys were handed back": {"at": "2027-02-28"}, "the meter was read": {"within": SPAN},
         "the flat was let": {"throughout": SPAN}}


def settle(facts):
    values = [facts.get(name) for name in ASKED]
    return "no" if "not so" in values else "yes" if values == ["so"] * 3 else None


class Engine:
    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "lettings", "version": "1", "internal_patterns": [], "statement_form": "words"}


holes = find.facts(settle, [{"name": name, "takes": "so or not so"} for name in ASKED], "Is February settled?",
                   piece="lettings", case="flat 9",
                   time={name: {"wanted": None, "true_of": t, "good_for": None} for name, t in ASKED.items()})
desk = fill.Desk(Engine(), record.Ledger(), isolate=False)
for hole, times_given in zip(holes["holes"], (({"at": "2027-03-01"}, {"at": "2027-02-28"}),
                                              ({"at": "2027-03-01"}, {"at": "2027-02-14"}),
                                              ({"from": "2027-02-10", "until": "2027-02-28"}, SPAN))):
    for given in times_given:
        life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "value", "cost": None,
                           "content": dict({"value": "so", "source": "the inventory"}, **given),
                           "by": {"role": "holder of the case", "what": "source", "name": "the inventory",
                                  "version": None}}, hole, [hole["key"]], "2027-03-02T09:00:00Z", on="2027-03-02")
        print("%s: %s" % (hole["thing"], life.reason or life.state))
```

It prints:

```
the keys were handed back: the value is true of 2027-03-01, and the hole asks for 2027-02-28
the keys were handed back: accepted
the meter was read: the value is true of 2027-03-01, outside the span from 2027-02-01 until 2027-02-28
the meter was read: accepted
the flat was let: the value is true from 2027-02-10 until 2027-02-28, which does not cover the span from 2027-02-01 until 2027-02-28
the flat was let: accepted
```

**Answer:** Only those that state the time the hole asks for (2.3).

**Question:** What do the functions on instants give?

```python
from holeform import times

print(times.check("2027-03-05"), times.check("2027-03-05T17:00:00Z"), times.notation("5 March"))
print(times.later("2027-01-31", "1", "month"), times.parse("2027-03-05")[2])
print(times.compare("2027-03-05T15:30:00Z", "2027-03-05T17:00:00+02:00"))
```

It prints:

```
date date-time None
2027-02-28 (2027, 3, 5)
1
```

**Answer:** The notation, or `None` for what is no instant; a month after 31 January, and the parts of a date; and 1, because 15:30 in London is after 17:00 in Jerusalem.

### 1.11 What stands meanwhile

While a hole is open, something stands all the same. A deposit lies with somebody while the report that would settle it is missing. A pump runs on while its level cannot be read. The optional field `meanwhile` says what stands while the hole is open, who keeps it so, on what ground, and whether the case shows it standing. A hole of any kind may carry it, and the package treats it the same way for every kind. A hole without it validates, and has the bytes, the key and the sentences it would have had before the field existed.

Where present, `meanwhile` is either `{"not worked out": reason}`, under the rules of 1.1 and 1.6, or an object with exactly these seven members.

| Member | Type | Contents |
|---|---|---|
| `what_stands` | string or null | What stands while the hole is open, in the words of the piece or the case: "the agent holds the deposit". Null only where nothing held says what stands |
| `kept_by` | string or null | Who keeps it so, where one is named |
| `ground` | string or null | `"stated rule"`, `"general rule"` or `"bare fact"`. Null exactly where `what_stands` is null |
| `stated_in` | list | The statements, or the orders given in the case, in which what is to stand is stated. Each is `{"what": "statement" or "particular", "piece": string or null, "number": integer, string or null, "text": string}`, the reduced form of a clash's member (1.7). A statement is of a piece of the hole's `in`. A particular is an order given in the case. Each is named once. Empty for bare fact and where nothing is held, and not empty otherwise |
| `in_fact` | string | Whether the case shows it standing: `"so"`, `"not so"` or `"not known"` |
| `instead` | string or null | What the case shows standing in its place. Given only with `"not so"`, and may be null there |
| `bears_on` | list | What else the engine holds about what stands, as `{"what": string, "value": string}`: its cost, its harm, how fast the harm grows. The package carries these and does not interpret them. The list may be empty |

**The grounds.** Two questions decide the ground, each answered yes or no. Does anything held say that this is to stand? If not, the ground is **bare fact**. If so, does it speak of this unknown by name? If it does, the ground is a **stated rule**, and if it covers this unknown as one of a kind, the ground is a **general rule**. What the engine cannot place goes to the set's `not_mapped` (1.6).

**The five shapes.** A well-formed field has one of these shapes, and any other is refused.

| Shape | `what_stands` | `ground` | `stated_in` | `in_fact` |
|---|---|---|---|---|
| A stated rule | given | `"stated rule"` | statements or particulars | any of the three |
| A general rule | given | `"general rule"` | statements only | any of the three |
| Bare fact | given | `"bare fact"` | empty | `"so"` |
| Nothing held | null | null | empty | `"not known"`. `kept_by` and `instead` are null, and `bears_on` is empty |
| Not worked out | the whole field is `{"not worked out": reason}` | | | |

What is to stand and what the case shows are kept apart, because a rule can be departed from. "Nothing held" says that the engine looked and found nothing. An engine that does not look leaves the field out. The package never writes a meanwhile that the engine did not give, and it has no default.

A meanwhile on bare fact reports what lies so and passes no judgement on it. It is also a finding about the piece: nobody has written down what is to stand. An engine may report that to the owner as a missing rule (1.4), as it may where a piece does not state what a lapse settles (1.10).

**Endings.** What stands ends when the hole is settled. Where `time.wanted` gives an `until`, it goes on standing after the close of a hole that stays wanted, and ends with a hole that lapses. Where no date is set, it stands for as long as the hole is open. The time a filling is true of (`time.true_of`) says whether the fact was already so while the thing stood, so an engine should give it where that matters.

The field is outside the hole's identity (1.7). It is never a filling: a hole that carries it is open, and a proposal goes through the same steps with it and without it. The orders of `stated_in` and `bears_on` are the engine's.

`form.meanwhile_faults(meanwhile, pieces)` returns the faults of a field given alone, as sentences, for an engine that reports what stands meanwhile outside a hole. `pieces` is the list of the names of the pieces that a statement may be of. `words.meanwhile_said(meanwhile, own, time=None, pieces=())` returns its sentences (5.3).

**Question:** What is the owner told for each of the five shapes?

```python
from holeform import form, words


def field(**given):
    return dict({"what_stands": None, "kept_by": None, "ground": None, "stated_in": [], "in_fact": "not known",
                 "instead": None, "bears_on": []}, **given)


def rule(number, text):
    return [{"what": "statement", "piece": "deposits", "number": number, "text": text}]


HELD = "the agent holds the deposit"
fields = [
    field(what_stands=HELD, ground="stated rule", in_fact="so",
          stated_in=rule(3, "Until the report comes, the agent holds the deposit.")),
    field(what_stands=HELD, ground="general rule", in_fact="not so", instead="the landlord holds it",
          stated_in=rule(5, "While anything about a deposit is open, the agent holds it.")),
    field(what_stands=HELD, ground="bare fact", in_fact="so",
          bears_on=[{"what": "interest", "value": "none is earned"}]),
    field(),
    {"not worked out": "the account cannot be read"},
]
for meanwhile in fields:
    assert form.meanwhile_faults(meanwhile, ["deposits"]) == []
    print("-", words.meanwhile_said(meanwhile, True, pieces=["deposits"]))
```

It prints:

```
- While this is open, the agent holds the deposit. It is to stand by statement 3 of deposits: "Until the report comes, the agent holds the deposit." The case shows that it does stand so. No date is set, so it stands for as long as this is open.
- While this is open, this is to stand: the agent holds the deposit. No statement speaks of this by name. It is to stand by statement 5 of deposits, which covers it as one of a kind: "While anything about a deposit is open, the agent holds it." The case shows otherwise: the landlord holds it. No date is set, so this is to stand for as long as the matter is open, and the case shows that it does not.
- While this is open, the agent holds the deposit. No statement of deposits says that it is to stand. It stands on bare fact. Held about it: interest: none is earned. No date is set, so it stands for as long as this is open.
- Nothing held says what stands while this is open: no statement of deposits speaks of it, and the case does not say.
- What stands while this is open is not worked out: the account cannot be read.
```

**Answer:** The sentences of 5.3, in the order of the table of shapes.

## 2. Proposals

### 2.1 Life cycle

A **proposal** is an answer offered for a hole. A **filling** is a proposal that the engine has accepted and, where the table of 2.4 requires it, a named person has confirmed. Anyone listed in the table of 2.2 may propose, and the engine decides whether to accept. The package carries the proposal to the engine, applies the checks of this section, and writes the record.

A proposal moves through one of two sequences of steps:

- `proposed`, `checked`, `refused`; or
- `proposed`, `checked`, `accepted`, `confirmed`, `in use`, and later `withdrawn`.

A filling that needs no confirmation goes from `accepted` straight to `in use`. A filling of a hole with `good_for` may also be recorded as `expired` once it has gone stale (4.4). The package refuses every other move. A proposal enters `confirmed` only when a named person in the confirming role confirms it (2.4). A withdrawal names the person who withdraws the filling. A filling is **in force** while it is accepted, confirmed or in use, provided that it has been confirmed wherever it needs confirmation.

### 2.2 Proposers

The table lists who may propose for each kind of hole, and what part a language model may take.

| Kind | May propose | Fills it (the party in `for_whom`) | A language model |
|---|---|---|---|
| missing fact | The holder of the case as a person, any source (such as a host system or an instrument), or a model | The holder of the case | Proposes only. A fact proposed by a model is in force only after the holder of the case confirms it |
| missing computation, grade 1 | Nobody | The checked component | Takes no part |
| missing computation, grade 2 | A developer as a person, or a model | A developer, who registers the function under a name and version | Proposes the function. A named developer registers it |
| missing computation, grade 3 | The owner as a person. A model may draft the definition | The owner | Drafts only |
| missing rule | Anyone | The owner | Proposes only |
| clash | The owner as a person. The holder of the case as a person, for a listed repair whose member is a particular or a report. A model, by pointing to one of the listed repairs | The owner of the member that changes, or the holder of the case for a particular or a report | Points to a listed repair only |
| choice | Anyone | The decider | Points to a listed course only. So does a program |

A proposal from anyone outside this table is refused with the reason. A value that lacks the source or firmness its hole asks for is also refused, and so are an empty definition and an empty statement (2.4).

### 2.3 Returns

A proposal is `{"form": "proposal/1", "for": key, "returns": kind of return, "content": …, "by": filler, "cost": object or null}`. The package decides on a proposal from three fields: `for`, `returns` and `content`. It copies `by` and `cost` into the record as the proposer's own statements, and checks them only for their shape and for who may propose (2.2). Any other field is listed in the record as ignored and is not read. A proposal that carries a verdict or an answer in another field therefore has no effect through that field, and the record shows that the field was ignored.

A **filler** is `{"role": "owner" | "holder of the case" | "developer" | "decider" | "proposer", "what": "person" | "function" | "source" | "model", "name": string, "version": string or null}`. For a model, `version` holds its identifier and date.

| `returns` | `content` | Allowed for |
|---|---|---|
| `"value"` | `{"value": v, "source": words, "firmness": words}`. `v` is one of the hole's `values`, or for an amount an exact decimal numeral written as a string (thousands commas are allowed). `source` and `firmness` are required where `standing_wanted` lists them. For a hole with `true_of` or `good_for` the content also says the time the value is true of: `"at": instant`, or for a `throughout` hole `"from"` and `"until"` | missing fact |
| `"function"` | `{"callable": a callable, "name": string, "version": string}`, and optionally `"fingerprint"`. A given fingerprint must equal the fingerprint of the callable's source, where the source can be read | missing computation, grade 2 |
| `"definition"` | `{"equation": a non-empty expression}` or `{"words": string}` | missing computation, grade 3 |
| `"statement"` | A non-empty string or a non-empty object, holding a statement in the engine's own form | missing rule |
| `"choice"` | The `value` of one of the listed readings | missing rule with a `choice` |
| `"choice"` | `{"option": the name of one of the listed courses, "why": words or null}` | choice |
| `"repair"` | The place (counted from 0) of one of the hole's listed repairs, or `{"statement": …}` holding a replacement statement | clash |
| `"cannot tell"` | A description in words of what is missing | every kind |

For a grade 1 computation, `"cannot tell"` is the only return allowed. A function offered for a grade 3 computation is refused without being read. This is recorded as a refusal, because the owner has to define the thing first.

A proposal that breaks these terms is recorded as "cannot tell", with the reason kept. The package treats each of the following in this way:

- an exception raised by the proposer;
- a proposer that runs past its time limit;
- no return;
- a return that is not a proposal, or whose `form` is not `"proposal/1"`;
- a filler that does not have the form above;
- a proposal for a key that is not the hole's key, or for a hole that is not open;
- a `returns` that is not in the table, or that the table does not allow for the hole;
- a value, function or repair whose shape differs from the table;
- a value that is not among the hole's `values`;
- an amount that is not an exact number written as a string;
- a floating-point number anywhere in `for`, `returns`, `content`, `by` or `cost`;
- a choice that is not among the listed readings, or a course that is not among the listed courses, including words offered in place of a course's name;
- a value that does not say the time it is true of where the hole asks for it, or says a time in the other notation. For `{"at"}` the time must be that instant, for `within` it must lie in the span, and for `throughout` the value's span must cover the hole's span;
- a repair that is not in the list.

The engine receives no value from such a proposal, and the hole stays open.

A proposal cannot state that something is absent. No `returns` value means "there is no such rule" or "there is nothing to supply". Only the engine reports that a hole is closed.

A refused proposal is kept against its hole with its reason. The next proposer for that hole is given the list of earlier refusals and their reasons, so that it need not offer the same answer again. A proposer is given four things: the hole as data, the sentence for the hole's addressee (for a grade 2 computation, the developer's sentence), the list of refusals, and the contract in words. It is given nothing else of the piece's working.

### 2.4 Acceptance and confirmation

Acceptance of a proposal depends on checks made by the package and by the engine, and for most kinds on a named person's confirmation.

| Kind | The package checks | The engine checks | Confirmation by a named person |
|---|---|---|---|
| missing fact | The value is allowed, and the source and firmness are present where the hole asks for them | `check_value`: taking the value closes the hole (`closes` is true) and causes no clash (`clash` is null) | Required only where the proposer is neither the holder of the case as a named person nor a named source. The holder of the case confirms |
| missing computation, grade 2 | The harness passes (3) | The value at each case causes no clash (`clashes`, called by the harness) | A developer, by registering the function. Registration is the act of a named person |
| missing computation, grade 3 | The definition is a non-empty equation or non-empty words | `check_statement`: the definition closes the hole and clashes with nothing | The owner, always |
| missing rule | The statement is not empty | `check_statement` (with `{"choice": value}` for a choice): `closes` is true and `clashes` is empty | The owner, always |
| clash | The repair is one of those listed, or a replacement statement | `check_repair`: `resolved` is true and `clashes` is empty | The owner, or the holder of the case where the listed repair's member is a particular or a report. Always |
| choice | The option is one of the listed courses | `check_statement` with `{"choice": option}`, the call a choice between readings uses: `closes` is true and `clashes` is empty | The decider, unless the decider proposed it as a named person |

The following always need confirmation by a named person:

- every rule;
- every choice between readings;
- every repair;
- every definition for a grade 3 computation;
- the registration of every function;
- every fact that did not come from the holder of the case as a named person, or from a named source.

A fact given by the holder of the case as a named person, or by a named source, needs no confirmation. Neither does a value computed by a registered function or by the checked component. Neither does a choice between courses proposed by the decider as a named person: a filler with the role `"decider"`, of what `"person"`, whose name is the hole's `decider` where the hole names one.

Facts are confirmed by the holder of the case, and functions by a developer. A listed repair whose member is a particular or a report is confirmed by the holder of the case. A choice between courses is confirmed by the decider, by the name the hole gives where it gives one. Every other filling is confirmed by the owner. A confirmation with no name, or from any other role, is refused.

When the engine accepts a proposal, it is saying that the proposal closes the hole and conflicts with nothing it holds. Whether the proposal is what the owner meant is a separate matter, which is why confirmation is required. The notice of every acceptance names what was checked, prints both limitations, and names the party whose confirmation the filling is waiting for.

`fill.Desk(engine, ledger, time_limit=5, run_unexpected=True, isolate=True)` takes proposals through these checks. `Desk.offer(source, hole, open_keys, when, before=None, after=None, on=None)` takes a proposal and returns its life cycle. The proposal can also be a callable proposer, which is called under the guarded call of 3.2 with what a proposer is given (2.3). `offer` writes every step to the ledger. Given the hole sets from before and after the filling, it records what the filling closed and opened (4.2). Without them, it records that the filling closed its own hole.

For a hole that carries `time`, `offer` takes the present moment from the caller: `when` for a hole in dates and times, and `on`, a calendar date, for a hole in dates. A hole in dates offered without `on` raises `times.TimeError`, and nothing is written. After the checks of 2.2 and 2.3, a proposal for a hole that is not yet wanted, or that has lapsed, is refused with the reason. A proposal for a late hole is taken through the other checks, and its record says that it came late. A value whose `good_until` has already passed at the present moment is refused. A value true of a date is compared with `on`, and a value true of a date and time with `when`.

**Question:** A program offers two courses for a boiler, and the landlord offers one. Which is in force?

```python
from holeform import fill, form, record

QUESTION = "What happens to the boiler?"
hole = form.finish({
    "form": "hole/1", "kind": "choice", "about": ["the boiler"],
    "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint("repairs 1")}],
    "case": {"name": "flat 9", "fingerprint": form.fingerprint("flat 9")},
    "blocks": [{"question": QUESTION, "stands": "open"}],
    "for_whom": "decider", "owner": None, "position": [1], "matter": "the boiler",
    "between": [{"option": "repair", "text": "It is repaired.", "leads_to": [], "bears_on": []},
                {"option": "replace", "text": "It is replaced.", "leads_to": [], "bears_on": []}],
    "allowed_by": [], "decider": "Dana Levi",
})


class Engine:
    def check_statement(self, hole, statement):
        return {"closes": True, "clashes": [], "why": "the rules allow it"}

    def describe(self):
        return {"name": "repairs", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
desk = fill.Desk(Engine(), ledger, isolate=False)
PROGRAM = {"role": "proposer", "what": "model", "name": "a program", "version": "1"}
DANA = {"role": "decider", "what": "person", "name": "Dana Levi", "version": None}
for by, option in ((PROGRAM, "sell the flat"), (PROGRAM, "repair"), (DANA, "replace")):
    life = desk.offer({"form": "proposal/1", "for": hole["key"], "returns": "choice",
                       "content": {"option": option, "why": None}, "by": by, "cost": None},
                      hole, [hole["key"]], "2027-03-01T09:00:00Z")
    print("%s, %s: %s, in force: %s" % (by["name"], option, ledger.entries[-1]["entry"], life.in_force))
```

It prints:

```
a program, sell the flat: cannot tell, in force: False
a program, repair: accepted, in force: False
Dana Levi, replace: accepted, in force: True
```

**Answer:** Only the landlord's. The first was not a listed course. The second was accepted and waits until the landlord confirms it by name, with `life.confirm(...)`.

## 3. Harness

The harness runs a proposed function for a grade 2 missing computation against the hole's cases and checks. It is the only part of the package that runs code supplied from outside.

### 3.1 Engine inputs

The package does no reasoning, so the engine supplies everything that needs reasoning.

| Supplied by the engine | Contents |
|---|---|
| `cases` | The boundary cases at which the value changes some answer, each with its inputs, its `expected` value where the piece fixes one, and what follows from each value (1.3). Generating them is part of finding holes, so the engine does it |
| `thresholds` | The thresholds that the statements use |
| `clashes(hole, inputs, value)` | A call that says whether the thing having this value, in a case with these inputs, clashes with anything the engine holds. It returns `None` or the clash as a hole |
| Whether to run a case with no expected value | The `run_unexpected` argument. By default such cases are run, for the consistency checks |

### 3.2 Harness run

A function is called with one argument: a read-only mapping from the thing of each input to its value, where every value is a string. The function returns one of two objects:

- `{"value": v, "grounds": [thing, …]}`, where `v` is one of `returns` and the grounds are a non-empty list of declared inputs that were given, each named once; or
- `{"cannot tell": [what is missing, …]}`, a non-empty list of non-empty strings.

Any other return is outside the contract, and so is a floating-point number anywhere in the return. The mapping records every key that the function reads.

Every call is guarded. An exception, a return outside the contract, and a call that runs past the time limit each count as "cannot tell" for that call, with the reason kept.

For each case, in the order of the cases, the harness takes four steps.

1. It calls the function with the case's inputs.
2. It checks the return against the contract.
3. Where `expected` is given, it compares the return with it. A different value is a failure at that case, and so is "cannot tell".
4. Where a value was returned, it passes the value to the engine's `clashes`. A clash is a failure at that case, and the clash is reported.

The harness then runs the consistency checks named in the hole's `checks`, in the following order.

| Check | Test | Needs the engine |
|---|---|---|
| `same again` | Called again on each case, the function returns the same result | No |
| `inputs only` | On each case the function reads no undeclared input. With any undeclared input of the case removed, it returns the same result. With an undeclared input added, it returns the same result | No |
| `missing input` | On each case, with each declared input withheld in turn, the function returns "cannot tell" and names that input | No |
| `threshold side` | For each threshold, among the cases with an expected value that agree on every other input, the nearest case under the threshold, any case at it, and the nearest case over it each return their expected value | No (uses `expected`) |
| `one change` | Along one input with the others fixed, the value changes between neighbouring cases only where a declared threshold lies between them | No |
| `no clash` | No case's value clashed | Yes (from step 4) |

Amounts are read as exact decimal numerals, with optional thousands commas. Amounts in another notation are not compared. A check that finds nothing to compare is reported as "not run" with the reason, and does not fail. This happens when no case lies at a threshold, or when no two cases differ in one amount alone.

A function **passes** when no case fails and no check fails.

The harness returns a report with the following fields.

| Field | Contents |
|---|---|
| `form` | `"harness/1"` |
| `hole` | The hole's key |
| `function` | `{"name", "version", "fingerprint"}`. The fingerprint is the sha256 of the function's source, computed by the package where the source can be read, and null otherwise |
| `passed` | Boolean |
| `cases` | Each `{"name", "returned", "expected", "result"}`. `returned` is the return as kept: a value with grounds, or "cannot tell" with what is missing or the reason. `result` is `"passed"`, `"no expected value"`, `"no expected value; cannot tell"`, or `"failed: …"` with what failed |
| `checks` | Each `{"check", "result", "at"}`. `result` is `"passed"`, `"failed"` (with `at` naming the case where it failed) or `"not run"` (with `at` null and a further field `why`) |
| `first_failure` | `{"case": name, "said": sentence}` or null. The sentence describes the first failing case in plain words. `case` is null where nothing could be run: what was offered cannot be called, its fingerprint differs, or the hole's cases or inputs are not worked out |
| `clashes` | The clash holes that the engine reported |

### 3.3 Registration

A function that has passed is registered by a named developer with `harness.Registered(hole, content, registered_by)`, where `registered_by` must be `{"role": "developer", "name": …}`. The registered function then supplies values in live cases through the guarded call, which applies steps 1 and 2 of 3.2 to every call. Each value it supplies carries in its grounds `{"computed by": {"name", "version"}, "inputs used": {thing: value}}`.

On a live case where the function raises an exception, runs past its time limit, returns outside the contract or returns "cannot tell", the result is "cannot tell" together with a missing-fact hole for the thing, made from the computation hole. The event is kept on the registered function.

### 3.4 Time limit

Where the function can be sent to another process (it can be pickled and the worker can load it), one worker process serves the whole run, and a call that runs past the time limit ends that process. Where the function cannot be sent, a watching thread abandons a call that runs past the time limit. In both cases, once a call has run past the time limit, the function is not called again in that run, and later calls count as "cannot tell". A proposer given as a callable is called in the same guarded way.

The harness tests whether a function meets the contract. The function runs with the same rights as the program that calls it, so it should be code that a named developer has written or reviewed.

## 4. Ledger

### 4.1 Entries

The ledger is an append-only record of what happened to each proposal. There is one ledger for each piece, or for each piece and case where the fillings belong to a case. `record.Ledger(path=None)` keeps the entries in memory. Given a path, it also appends each entry to the file as one line of canonical JSON, and reads any existing lines back when it is opened. Each entry has the following fields.

| Field | Contents |
|---|---|
| `form` | `"filling/1"` |
| `entry` | `"proposed"`, `"refused"`, `"cannot tell"`, `"accepted"`, `"confirmed"`, `"in use"`, `"withdrawn"`, `"expired"` or `"lapsed"`. The first seven are the steps of 2.1. The step `checked` is passed within one call and is not written. `"expired"` and `"lapsed"` are described in 4.4 |
| `filling` | The line number (counted from 1) of the filling's `proposed` entry, which links the entries of one filling. Null on a `lapsed` entry, which is an entry of a hole with no filling |
| `hole` | `{"key", "fingerprint"}`: the hole's key, and the fingerprint of the whole hole at that time |
| `kind` | The hole's kind |
| `content` | The proposal as `{"returns", "content"}`. A function is recorded by its name, version and source fingerprint |
| `proposed_by` | The filler (2.3) |
| `accepted_by` | On the `accepted` entry, `{"engine", "version", "check": what was checked, "confirmation": "required" or "not required"}`. Null on every other entry |
| `confirmed_by` | On a `confirmed` entry, `{"role", "name"}`. Null on every other entry |
| `withdrawn_by` | On a `withdrawn` entry, `{"role", "name"}` of the person who withdrew the filling. Null on every other entry |
| `when` | The time in UTC to the second, as `YYYY-MM-DDTHH:MM:SSZ`, passed in by the caller |
| `versions` | `{"pieces": the hole's in, "release": the package's release, "engine": the engine's version}` |
| `harness` | For a function, the fingerprint of the harness report |
| `closes` | The keys of the holes that this filling closed (4.2) |
| `opens` | The keys of the holes that appeared when it was accepted, for example a missing fact exposed by a repair |
| `ignored` | The fields of the proposal that were not read, sorted |
| `cost` | The proposer's own statement of its cost, as given |
| `reason` | Why the proposal was refused or recorded as "cannot tell". For a withdrawal, the number of keys to reopen. For an expiry, the `good_until` that passed and the number of keys to reopen. For a lapse, when the span closed |

An entry of a hole that carries `time` has one more field, `time`, on its `accepted` entry and on a `lapsed` entry. On the `accepted` entry it is `{"standing": "wanted" or "late", "true_of": {"at"} or {"from", "until"} or null, "good_until": instant or null}`: where the hole stood when the filling was taken, the time the value is true of, and the last instant at which the filling is good. On a `lapsed` entry it is `{"at": instant}`, the moment at which the lapse was seen. An entry of a hole without `time` has exactly the fields of the table above, so a ledger written before the field existed reads and can be added to, and its lines keep their bytes.

The `accepted` entry and the `lapsed` entry of a hole that carries `meanwhile` (1.11) have one more field, `meanwhile`, a copy of the hole's field as it stood. The record then shows what stood when the matter was settled. No other entry carries it, and an entry of a hole without the field has the fields it had. Where the ledger is written to directly and an `accepted` entry is appended without its hole, there is nothing to copy.

Unused fields are present and null, or empty lists. The caller passes in every timestamp and the package does not read the clock, so a ledger can be reproduced byte for byte. Nothing is deleted.

The ledger refuses entries that arrive out of order. For one filling, the entries may follow each other as the table shows.

| After | May follow |
|---|---|
| nothing | `proposed` |
| `proposed` | `refused`, `cannot tell`, `accepted` |
| `accepted` | `confirmed`, `in use`, `expired` |
| `confirmed` | `in use`, `expired` |
| `in use` | `withdrawn`, `expired` |
| `refused`, `cannot tell`, `withdrawn`, `expired` | nothing |

A `lapsed` entry belongs to no filling and stands outside this table. A `confirmed` entry names a person in `confirmed_by`, with one of the four addressee roles and a name. A `withdrawn` entry names the person who withdrew the filling in `withdrawn_by`. No other entry names either.

Every answer an engine gives can list the fillings it used. `Ledger.in_force_for(keys)` returns the fillings in force whose `closes` include any of the keys among the answer's grounds. `Ledger.refusals(key)` returns what was refused for a hole and why (2.3).

### 4.2 Holes closed and opened

The package works out `closes` from two hole sets that the engine supplies: the set from before the filling and the set from after it, over the same questions. `closes` lists the keys present before and absent after, in the order of the set from before. `opens` lists the keys absent before and present after, in the order of the set from after. The package takes the difference of the two sets with `record.closes_opens(before, after)` and does not work out either set itself.

### 4.3 Withdrawal and carry-over

`Ledger.withdraw(filling, by, when)` appends a `withdrawn` entry for a filling that is in use, with `by` recorded as `withdrawn_by`. It returns the keys that should reopen: every key in the filling's `closes` that no other filling in force also closes.

The engine then finds its holes again without the filling. `record.check_reopening(stated, before, after)` compares the result with the ledger's statement. The reopened keys must equal the stated keys, and no other key may change. In particular, no key may close. The function returns `{"agrees", "too many", "too few", "closed", "said"}`, and a difference is reported as a fault of the engine or of the ledger, with the keys named.

A filling recorded against an earlier fingerprint of a piece is not in force for the new version. `Ledger.to_be_carried_over(current_in)` lists the fillings in force whose recorded pieces now have a different fingerprint. Each has to be proposed again and checked against the new version.

### 4.4 Time in the ledger

A filling of a hole with `good_for` goes stale, and a hole whose span closes with `"lapses"` is no longer to be filled. The ledger records both, at a moment the caller gives. In each call `when` is the time of the entries written, in UTC to the second. Where `when` is not given, `at` must be a date and time, and it is written in UTC as `when`.

`Ledger.expire(at, when=None)` appends an `expired` entry for each filling in force whose `good_until` is before `at`, in the order the fillings were proposed. It returns the keys to reopen, by the rule of a withdrawal (4.3): every key that the filling closed and that no other filling still in force also closes. A filling that has expired is not in force, and `in_force_for` does not return it. A filling whose `good_until` is in the other notation from `at` is not compared, so a ledger that holds fillings of both notations is expired once with a date and once with a date and time. `Ledger.good_until(filling)` returns a filling's `good_until`, or `None`.

`Ledger.lapse(hole, at, when=None)` appends a `lapsed` entry for a hole whose span has closed at `at` with `"lapses"`, where no filling of the hole is in force. It does so once only: where a `lapsed` entry for the hole's key is already in the ledger, or the hole has not lapsed at `at`, or a filling is in force for it, nothing is written and the call returns `None`. Otherwise it returns the entry's line number. The engine decides what the lapse settles, as `if_unfilled` stated, and finds its holes again.

**Question:** An answer is good for 30 days. When does its hole reopen, and how is a lapse recorded?

```python
from holeform import fill, find, record

FACT = "the credit check is clear"
hole = find.facts(lambda facts: {"so": "yes", "not so": "no"}.get(facts.get(FACT)),
                  [{"name": FACT, "takes": "so or not so"}], "May the loan be paid out?", piece="loans",
                  case="loan 77", time={FACT: {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses",
                                                          "if_unfilled": []},
                                               "true_of": None,
                                               "good_for": {"amount": "30", "unit": "day"}}})["holes"][0]


class Engine:
    def check_value(self, hole, value):
        return {"closes": True, "clash": None}

    def describe(self):
        return {"name": "loans", "version": "1", "internal_patterns": [], "statement_form": "words"}


ledger = record.Ledger()
life = fill.Desk(Engine(), ledger, isolate=False).offer(
    {"form": "proposal/1", "for": hole["key"], "returns": "value", "cost": None,
     "content": {"value": "so", "source": "the bureau", "at": "2027-03-03"},
     "by": {"role": "holder of the case", "what": "source", "name": "the bureau", "version": None}},
    hole, [hole["key"]], "2027-03-03T09:00:00Z", on="2027-03-03")
print("Good until", ledger.good_until(life.filling))
for day in ("2027-04-02", "2027-04-03"):
    print("Holes to reopen on %s: %d" % (day, len(ledger.expire(day, when=day + "T09:00:00Z"))))
print("A lapse is recorded:", record.Ledger().lapse(hole, "2027-03-06", when="2027-03-06T09:00:00Z") == 1)
```

It prints:

```
Good until 2027-04-02
Holes to reopen on 2027-04-02: 0
Holes to reopen on 2027-04-03: 1
A lapse is recorded: True
```

**Answer:** The day after `good_until`. The lapse is an entry of its own, here the first line of a new ledger.

## 5. Views

A view is a report built from a hole set, and for the readiness report also from a ledger. Each view is a pure function of its inputs and does not call the engine. Each view validates the set first.

### 5.1 Host interface

The host interface lists the facts that a host system has to supply for a piece and its questions. It is built from a hole set made with no case, in which every hole's `case` is null. A set that holds a hole of a case is refused. `views.interface(hole_set)` returns `{"table", "schema", "tools", "limits"}`, and `views.interface_text(hole_set)` gives the same content as plain text.

The rows come from each missing fact, and from the `inputs` of each missing computation of grade 1 or 2 whose inputs are given. They follow the order of the holes (1.8). A row from a computation's inputs records the computed thing under "worked out from". Rows for the same thing are merged. A fact that an accepted function supplies has no row, because it is not a hole. A choice has no row, because it asks the decider and not the host.

The table has one row for each fact, with these columns.

| Column | Contents |
|---|---|
| `fact` | `thing` |
| `takes` | `takes`, with `values` or `unit`, in words |
| `needed_by` | The statements that need the fact, each as "statement N of piece: text" |
| `for the questions` | The questions that the fact's holes block, in the set's order |
| `needed` | `"for every question"`, or the questions it is needed for |
| `supplied by` | Always `"holder of the case"` |
| `worked out from` | The computed things that are worked out from the fact, if any |

The schema is a JSON Schema document (Draft 2020-12) describing one object, with one property for each fact and `additionalProperties` set to false. The name of each property is made from the phrase by a fixed rule. The phrase is put in lower case, and each run of characters other than `a`–`z` and `0`–`9` becomes one underscore. Underscores at either end are removed, and the name `"fact"` is used if nothing remains. Where two names collide, the later ones in the table's order take the suffixes `_2`, `_3` and so on.

Each property has a `title` (the phrase), a `description` (the statements that need the fact and the questions it is needed for) and `type: "string"`. It also has an `enum` of the values, or, for an amount with a declared unit, an `x-unit`. No fact is `required`, because the holder of the case may not know it. The document records the order of the facts in `x-order`, the questions each fact is needed for in `x-needed-for`, and the two limitations in `x-limits` and in its `description`.

The list of tools has one tool for each fact, `{"name", "description", "inputSchema"}`, for an agent that has to fetch each fact. The `inputSchema` is an object with the one property, which is not required.

The table, the schema and the tools are generated from one list of rows, so they always agree.

### 5.2 Readiness report

The readiness report shows what still blocks each question of a set and who has to act. `views.readiness(hole_set, ledger=None, since=0, at=None, on=None)` returns the report, and `views.readiness_text` gives it as plain text with the same arguments.

| Part | Contents |
|---|---|
| `counts` | Holes by kind, holes by `for_whom`, the number of limit notices, and the number of entries not mapped. The kind `"choice"` and the party `"decider"` are counted where the set holds a choice, and are left out otherwise |
| `questions` | Each question of the set as `"ready"`, `"blocked"` (with the holes that block it, named by phrase and ordinal) or `"not reached"` (with the limits of its limit notices) |
| `next` | The next filling: the hole that settles the most questions on its own (as a way of one hole), then the hole that lies on a way to settling the most questions, then the first in the order of 1.8. It gives the party the hole goes to, both counts, and whether the ranking is exact |
| `ready` | True only where the set has no hole, no limit notice and nothing in `not_mapped`, and `complete` is true |
| `trail` | From the ledger, starting at entry `since`: each entry that closed or opened holes, with its kind, the numbers closed and opened, by whom, and when |
| `limits` | The two limitations |

Where the search for ways was not complete for some question, `next` says so and marks the ranking as approximate. When an accepted filling opens new holes, the trail shows how many, which explains a count that rose.

The present moment may be given, as `at` (a date and time) for the holes in dates and times and as `on` (a date) for the holes in dates. A set with a span in a notation whose moment is not given is refused with `views.ViewError`. With the moment given, the report changes in four places.

| Part | With the present moment |
|---|---|
| `counts` | Gains `"in time"`: the numbers of holes `"not yet wanted"`, `"late"` and `"lapsed"`, as `times.standing` gives them (1.10) |
| `questions` | Each row gains `"in time"`, where each of its holes stands, in the order of its `holes` |
| `next` | Names only a hole that is wanted or late. A hole not yet wanted, or lapsed, cannot be filled |
| `due` | A new part: each hole that carries an `until`, as `{"hole", "to", "until", "at close", "stands"}`, soonest first. The holes in dates come before those in dates and times, because the two notations are not compared. Holes with the same `until` keep the order of the set |

Without the moment the report has none of these, and is as it was before time existed.

Where a hole of the set carries `meanwhile` (1.11), the report gains two parts, with the moment or without it.

| Part | Where a hole carries `meanwhile` |
|---|---|
| `counts` | Gains `"meanwhile"`: the numbers of holes on a `"stated rule"`, on a `"general rule"` and on `"bare fact"`, of holes with `"nothing held"`, of holes `"not worked out"`, and of holes `"not so in fact"`, which are also counted under their ground |
| `meanwhile` | Each hole that carries the field, as `{"hole", "to", "what_stands", "kept_by", "ground", "in_fact"}`. The holes that are not so in fact come first, then nothing held, bare fact, general rule, stated rule and not worked out. Within each the order of the set is kept. The last four members are null where the field is not worked out |

`next` is worked out as before. The package makes what stands readable and does not say which hole is to be attended to first. A report of a set in which no hole carries the field is as it was before the field existed.

**Question:** What does the report say with the present day given?

```python
from holeform import find, views

SPANS = {"the licence is held": ("2027-03-01", "2027-03-10", "stays wanted"),
         "the goods are picked": (None, "2027-03-03", "stays wanted"),
         "the discount code is given": (None, "2027-03-02", "lapses")}


def send(facts):
    values = [facts.get(name) for name in SPANS]
    return "no" if "not so" in values else "yes" if values == ["so"] * 3 else None


time = {name: {"wanted": {"from": start, "until": until, "at_close": close,
                          "if_unfilled": [] if close == "lapses" else None}, "true_of": None, "good_for": None}
        for name, (start, until, close) in SPANS.items()}
holes = find.facts(send, [{"name": name, "takes": "so or not so"} for name in SPANS], "May the order be sent?",
                   piece="dispatch", case="order 1042", time=time)
for day in ("2027-02-28", "2027-03-04"):
    report = views.readiness(holes, on=day)
    print(day, report["counts"]["in time"])
    for row in report["due"]:
        print("  by %s, %s: %s" % (row["until"], row["stands"], row["hole"].split(": ")[1]))
```

It prints:

```
2027-02-28 {'not yet wanted': 1, 'late': 0, 'lapsed': 0}
  by 2027-03-02, wanted: "the discount code is given"
  by 2027-03-03, wanted: "the goods are picked"
  by 2027-03-10, not yet wanted: "the licence is held"
2027-03-04 {'not yet wanted': 0, 'late': 1, 'lapsed': 1}
  by 2027-03-02, lapsed: "the discount code is given"
  by 2027-03-03, late: "the goods are picked"
  by 2027-03-10, wanted: "the licence is held"
```

**Answer:** Where each hole stands, in `counts` and in `due`.

**Question:** What does it say of what stands, and what does the ledger keep when the hole lapses?

```python
from holeform import find, record, views

FACTS = ["the report shows damage", "the new address is known"]
bare = {"what_stands": "letters go to the flat", "kept_by": None, "ground": "bare fact", "stated_in": [],
        "in_fact": "so", "instead": None, "bears_on": []}
lapses = {"wanted": {"from": None, "until": "2027-03-05", "at_close": "lapses", "if_unfilled": []},
          "true_of": None, "good_for": None}


def settle(facts):
    values = [facts.get(name) for name in FACTS]
    return "no" if "not so" in values else "yes" if values == ["so", "so"] else None


holes = find.facts(settle, [{"name": name, "takes": "so or not so"} for name in FACTS], "Is the deposit settled?",
                   piece="deposits", case="flat 9", time={FACTS[1]: lapses}, meanwhile={FACTS[1]: bare})
report = views.readiness(holes)
print({ground: n for ground, n in report["counts"]["meanwhile"].items() if n})
print(report["meanwhile"][0]["what_stands"])
ledger = record.Ledger()
ledger.lapse(holes["holes"][1], "2027-03-06", when="2027-03-06T09:00:00Z")
print("in the ledger:", ledger.entries[0]["entry"], "|", ledger.entries[0]["meanwhile"]["what_stands"])
```

It prints:

```
{'bare fact': 1}
letters go to the flat
in the ledger: lapsed | letters go to the flat
```

**Answer:** The ground is counted and what stands is listed. The `lapsed` entry keeps a copy (4.1).

### 5.3 Sentences

`said` holds one paragraph for each addressee. The sentences are templates in the package (`holeform/words.py`), and the phrases come from the engine. Each hole is put to its own addressee, and the other addressees receive a notice of what someone else has been asked.

| Kind | Addressee | The sentence asks |
|---|---|---|
| missing fact | holder of the case | For the value. It lists the values, says what each would settle, says that "not known" is an allowed answer, and says what standing the answer needs |
| missing computation, grade 1 | holder of the case | Nothing unless an input amount is missing. It names the inputs |
| missing computation, grade 2 | developer | For a function. It gives what the function returns and from which inputs, the definition in words, the thresholds, the cases, the checks and the contract. It says that a named developer registers the function |
| missing computation, grade 3 | owner | How the thing is worked out. It names the statements that use the thing |
| missing rule | owner | The rule that holds in the class of cases, in the form wanted, with the examples |
| missing rule with a choice | owner | Which of the written readings is meant |
| clash | owner or holder of the case | Which member is to give way. It lists the repairs and what each would change |
| choice | decider | Which course is to be taken. It lists the courses with what each would settle and what else is held about each, names the statements that leave them open and the decider where one is recorded, and says that a choice made by the decider needs no further confirmation |

A choice has a fourth paragraph, for the decider, and every other kind keeps three. The owner is told which statements leave the courses open, and that a rule that always makes the choice would be written in the piece as a statement.

A hole that carries `time` gains the sentences of its time in the paragraph of its own addressee: when the filling is wanted, what follows if none comes (each row of `if_unfilled`, or that the hole then stays open and is late), which time the fact is to be true of, and how long an answer stays good. A paragraph to another addressee gains the span only.

A hole that carries `meanwhile` (1.11) gains its sentences at the end of each paragraph, after those of its time. They are the same for every kind.

| Addressee | Is told |
|---|---|
| The hole's own addressee, and the owner on every kind | What stands and who keeps it so; the ground, with each statement named by its number, piece and text; whether the case shows it; what else is held about it; and when it ends |
| Any other addressee | What stands, and nothing else |

| Where | The sentence |
|---|---|
| The case shows it standing | `While this is open, the agent holds the deposit. The agent keeps it so.` |
| The case shows otherwise, or does not say | `While this is open, this is to stand: the agent holds the deposit. The agent is to keep it so.` |
| A stated rule | `It is to stand by statement 3 of deposits: "…".` |
| A general rule | `No statement speaks of this by name. It is to stand by statement 5 of deposits, which covers it as one of a kind: "…".` |
| Bare fact | `No statement of deposits says that it is to stand. It stands on bare fact.` |
| Nothing held | `Nothing held says what stands while this is open: no statement of deposits speaks of it, and the case does not say.` |
| Not worked out | `What stands while this is open is not worked out: reason.` |
| `in_fact`, under a rule | `The case shows that it does stand so.`, `The case does not say whether it does stand so.`, or `The case shows otherwise: the landlord holds the deposit.` |
| The case shows it standing, no `until` | `No date is set, so it stands for as long as this is open.` |
| The same, `"stays wanted"` | `It goes on standing while the hole is late.` |
| The same, `"lapses"` | `What stands ends when the hole lapses.` |
| The case does not say, no `until` | `No date is set, so this is to stand for as long as the matter is open.` |
| The same, `"stays wanted"` | `This is to stand while the hole is late as well.` |
| The same, `"lapses"` | `This is to stand until the hole lapses.` |
| The case shows otherwise | One of the last three, ending `, and the case shows that it does not.` |

No sentence says that a thing stands where the case shows otherwise or does not say.

On bare fact, and where nothing is held, the sentence speaks of the statements of the pieces in the hole's `in`. It never says that there is no rule, since a law or a contract outside those pieces may hold one. Where nothing is held or the field is not worked out, no sentence speaks of an ending. An addressee who is told only what stands is not told the reason or the pieces.

`words.meanwhile_said(meanwhile, own, time=None, pieces=())` gives the same sentences for a field outside a hole. `own` is true for the hole's own addressee and for the owner, `time` is the field `time` of the hole, and `pieces` lists the names of the pieces looked through. With no `pieces` the sentence says "no statement held".

Every sentence follows three rules.

1. A hole is put in the addressee's own terms: the statements of theirs that it touches, what it bears on for them, and what they would expect either way.
2. Where a hole cannot be put in an addressee's terms, such as a missing rule shown to a developer, the sentence says "This asks nothing of you." and then says what someone else has been asked. A party named in a clash's `also` is told that they hold a member.
3. A sentence contains no key, no position and nothing that the engine registered as internal. The functions that write the sentences do not read `key` or `position`.

Ordinals ("the second of five") are not part of `said`. The views add them within a listing (`words.listed`).

### 5.4 Limitations

`holeform.LIMITS` holds the two sentences of section 0. They are printed by the host interface (in its table view, its schema and its text), by the readiness report, and by every acceptance notice.

## 6. Engine interface

### 6.1 Calls

An engine that uses the package implements seven calls, given as the `typing.Protocol` `holeform.engine.Engine`. The first two calls find holes, which is the engine's own work. The other five are the decisions that the package asks the engine to make.

| Call | Returns | Used by |
|---|---|---|
| `holes_of(answer)` | A hole set for one answer | Reporting holes with an answer |
| `holes_over(piece, questions, case=None)` | A hole set for a piece and a list of questions | 5.1, 5.2, 4.2, 4.3 |
| `check_value(hole, value)` | `{"closes": bool, "clash": hole or None}` | 2.4, missing fact |
| `clashes(hole, inputs, value)` | A clash hole, or `None` | 3.2 |
| `check_statement(hole, statement)` | `{"closes": bool, "clashes": [hole], "why": words}` | 2.4, missing rule (a choice between readings arrives as `{"choice": value}`), choice (the course arrives as `{"choice": option}`) and grade 3 definition |
| `check_repair(hole, repair)` | `{"resolved": bool, "clashes": [hole], "changes": […]}` | 2.4, clash |
| `describe()` | `{"name", "version", "internal_patterns": [regular expression], "statement_form": words}` | 1.7, 4.1 |

An answer from the engine that does not have the form in this table counts as "no", and the proposal is refused with the reason.

The engine builds each hole and passes it to `form.finish(raw, internal)`. It builds each set with `form.make_set(of, holes, ways, limits, not_mapped, complete, engine, internal)`. A host system may hold an engine whose own output is in another format. An adapter beside that engine may then build hole sets from its output. Anything the adapter cannot place goes in `not_mapped`, and the set is then not complete.

`holeform.conform(engine, fixtures)` checks that an engine uses the format correctly. Each fixture is `{"answer": answer}` (for `holes_of`) or `{"piece", "questions", "case"}` (for `holes_over`). The function checks the following:

- the engine implements the seven calls;
- `describe()` has its four fields, and its patterns compile;
- every set and every hole validates under the engine's own internal patterns;
- the holes are in the order of 1.8;
- a second call returns the same bytes;
- a set with an unfinished search carries a limit notice or an entry in `not_mapped`.

It returns `{"passed": bool, "faults": [sentence], "sets": count}`. An exception raised by the engine is reported as a fault and is not raised again.

## 7. Package

### 7.1 Names

The package is called `hole-form`, and its import name is `holeform`. Releases are named `hole-form-<version>`, and the package on the Python Package Index carries the same version.

### 7.2 Layout

```
hole-form/
  README.md                 what the library is, routes in, installation, an example
  docs/                     the quickstart, the guide, this document, the use cases and the diagrams
  ebook/                    the book, Holes as Values
  holeform/
    __init__.py             the release name; LIMITS; conform
    form.py                 the five kinds, the hole set, the limit notice; validation; canonical bytes; key; order
    times.py                instants, spans and units: standing, good_until, later (1.10)
    fill.py                 proposals, fillers, the life cycle of a proposal, the checks of 2.4
    harness.py              section 3
    record.py               the ledger; closes and opens; withdrawal and the reopening check
    views.py                the host interface (table, schema, tools); the readiness report
    words.py                the fixed sentences by kind and addressee
    engine.py               the interface of 6.1 as a protocol; conform()
    search.py               section 8
    find.py                 section 9
    cases.py                section 10
    wrap.py                 section 11
    __main__.py             section 12
    schema/hole-1.schema.json   the format as JSON Schema, generated from form.py and checked against it
  tests/
    reference/              an independent reference implementation of the searches, for test_search.py
  examples/                 programs that run, with an index, and the hole set used by section 12's example
  tools/
    check_pin.py            checks a pin; load() imports holeform from the pinned place only
    make_release.py         writes releases/<name>.json
    write_schema.py         writes the schema file from form.py
    check_package.py        checks a built wheel or source archive against its release manifest
  releases/
    hole-form-1.8.json      every file of holeform/ in release 1.8, with its sha256
```

The schema file is one JSON Schema document (Draft 2020-12). It holds a hole of each kind, the limit notice and the hole set under `$defs`, and its top level accepts any of the three. The schema checks the shape of an object. `form.validate()` checks everything else: identity, order, the separation of holes from limit notices, and the sentences.

### 7.3 Releases and pins

A **release manifest** names every file of `holeform/` in a release with the sha256 of its bytes. The repository holds it as `releases/<release>.json`, and the installed package carries it as `holeform_releases/<release>.json` beside `holeform/`.

A program that uses the package may keep a **pin**, `{"release": name, "release_sha256": the sha256 of the release's manifest}`, with an optional `"home"` that names a folder holding the repository. A relative `home` is read from the folder that contains the pin file. The package is then read from one of three places, in this order: the folder named by the environment variable `HOLE_FORM_HOME`, and no other when it is set; the folder named by `home`, when the pin has one and the folder is there; the installed package, which is found without being imported.

The using program checks the pin before it imports `holeform`, with `verify(pin_path)` or `load(pin_path)` from `tools/check_pin.py`, and refuses a `holeform` read from anywhere else. The check is the same in each place. It fails with a sentence that names the cause in each of these cases: the package is in none of the places, the manifest is absent, the manifest's sha256 differs from the pin's, a file of the release is missing, or a file's bytes differ.

A release that has been made is left as it is. A change to any file under `holeform/` is published as a new release. A using program moves its pin after it has run its own tests against the new release.

The library is released under the MIT licence (7.5).

The package uses the standard library only, and a test reads the import lines of every file to confirm this. The package names no particular engine and no field of any particular engine's own output, and a test reads every file for such names.

### 7.4 Scope

The package covers the five kinds of hole, the hole set and the limit notice, with their validation, identity and order. It also covers time in a hole, what stands while a hole is open, proposals and their checks, "cannot tell", the harness with its six checks, the ledger with withdrawal, expiry and lapse, the host interface, the readiness report, the sentences for the four addressees in English, and `conform()`.

Beside the format it holds the searches (8), the finder (9), the threshold cases (10), the wrapper (11), the command line (12), the stability check (13), the option for stable answers (14), and boundaries, maps and amounts declared by range (19 to 22).

Four fields of the format of section 1 are optional, `meanwhile`, `shown_by` and `time` on a hole and `search` on a hole set. A hole or a hole set made without them validates, and the form names are `hole/1` and `hole-set/1`.

The following are outside its scope:

- a kind of hole for a rule that is waiting for its owner's confirmation;
- a kind of hole for an act, a thing wanted so that someone can make so and then report;
- passing a hole to another party when its span closes;
- capacity, the order of work, and who has undertaken to fill a hole by when;
- finding what stands while a hole is open, judging it, or ordering the holes by it: the engine supplies it, and the package carries it;
- choosing between courses: the package states a choice and records the decider's answer, and does not weigh the costs or preferences that `bears_on` carries;
- checking of units and of grade 1 equations (the fields `unit` and `definition.equation` are carried and not interpreted);
- an interval as a filling for an amount;
- an estimate of the cost of a filling made beforehand, for choosing what to ask next;
- a served form of the views for a calling model;
- an object for a fault in a source, and an object for two sides that differ and may both be left standing;
- sentences read from a separate definition of wording;
- holes across pieces of different owners, beyond naming the owners.

### 7.5 Licence

The library is released under the MIT licence. It may be used freely, provided that the copyright notice is kept.

## 8. Searches

The module `holeform/search.py` holds five general searches over sets. Each finds the smallest sets of items that have a property, where the property is a function that the caller supplies. A property is **kept under adding** when every set that contains a set with the property also has it. Items are of one sortable type.

| Function | Returns |
|---|---|
| `minimal_hitting_sets(family)` | The smallest sets that share an item with every set of the family. A family holding the empty set has none, and an empty family has one, the empty set |
| `paired_minimal_sets(items, prop)` | For a property kept under adding: the smallest sets with the property, and the smallest sets whose removal from the items leaves a set without it |
| `minimal_sets_by_search(items, prop, connected=None, must=None, budget=SEARCH_BUDGET)` | `(sets, complete)`: every smallest set with a property that need not be kept under adding |
| `minimal_connected_sets(items, prop, things_of, start, must_item, budget=SEARCH_BUDGET, limit=None)` | `(sets, complete)`: the same search over sets that are connected through the things their members share |
| `minimal_sets_above(items, prop, seeds, things_of=None, start=None, must_item=None, budget=SEARCH_BUDGET, limit=None)` | `(sets, complete)`: the same two searches, kept to the sets that contain one of the seeds the caller supplies |

`minimal_sets_by_search` tries sets by increasing size, and each size in the order of `itertools.combinations` over the sorted items, beginning with the empty set. It passes over a set that contains a set already found. `must` and `connected` may rule a set out before the property is evaluated. Each evaluation counts one against the budget. `complete` is false when the budget ran out before every set was tried, and the sets are then those found so far.

`minimal_connected_sets` gives the result of `minimal_sets_by_search` with that connection and with `must` asking for an item that passes `must_item`. It evaluates the same sets in the same order and counts the same evaluations. A set is connected when each member is reached from the things in `start` through members of the set, two items being joined when `things_of` gives them a thing in common. `complete` is also false when more than `limit` candidate sets were made (`CANDIDATE_LIMIT`, 2,000,000, where `limit` is None).

`paired_minimal_sets` evaluates the property at most once for each set. It shrinks each set found by dropping items in sorted order while the property holds. It then takes the smallest hitting sets of the sets found, ordered by size and then by their sorted items. It removes the first hitting set whose removal leaves the property standing, and shrinks what remains to a new set. It ends when no hitting set leaves the property standing, and those hitting sets are its second result.

`minimal_hitting_sets` returns its sets smallest first, and those of one size in the order of their sorted items, so the result is the same on every run.

`minimal_sets_above` is for a caller who knows a condition that every set with the property must meet. The two searches above it must try every set before they can say that they have found them all, because a property that is not kept under adding may hold of a large set and of none of its parts. A caller can often name sets of items, the **seeds**, such that every set with the property contains one of them. The search then makes and evaluates only the sets that contain a seed. Sets are made size by size: the seeds of a size, and the sets one item larger than each set of the size before that was not found to have the property. A seed that holds an item not among the items, or that contains another seed, is left out. With `things_of` and `start`, the item added to a set shares a thing with a member of the set or with `start`, and a set is evaluated only when it is connected. `must_item` asks, as before, for an item that passes it. Within a size the sets are evaluated in the order of the other two searches, and a set that contains a set already found is passed over. Where every set with the property contains a seed, the result is that of `minimal_sets_by_search`, or of `minimal_connected_sets` when `things_of` and `start` are given, with the sets in the same order. The seeds are the caller's responsibility: a set with the property that contains no seed is not found. `complete` is false when the budget of evaluations ran out, or when more than `limit` sets were made beyond the seeds.

The first four searches are compared in the tests with an independent reference implementation, `tests/reference/reference_search.py`. Each tries the same sets in the same order, counts the same work and returns the same results as its reference.

## 9. Finder

### 9.1 Decision functions and outcomes

The module `holeform/find.py` finds the holes of a program by calling its **decision function**. A decision function takes a read-only mapping from fact names to values, in which a fact may be absent, and returns an **outcome**. The finder knows nothing of the program's rules. A hole found by calling a function is as reliable as that function.

An outcome is read by `find.read_outcome(ret)` as `Outcome(settled, answer, holds)`. The forms are these:

| Return | Outcome |
|---|---|
| `None`, `"cannot tell"`, `{"cannot tell": ...}` or `{"settled": False}` | Not settled |
| `{"settled": True, "answer": words, "holds": words}` | Settled with that answer. `holds` may be left out, and is then `"firmly"` |
| An `Outcome` | As given |
| A non-empty string | Settled with that answer, holding firmly |
| `True` or `False` | Settled with the answer `"yes"` or `"no"`, holding firmly |

Any other return raises `FindError`, and so does an exception raised by the function. Two outcomes are the same when they are both not settled, or when both are settled with the same answer holding in the same way.

A **declared fact** is `{"name", "takes", "values"}` with these further fields where they apply: `"unit"`, `"samples"`, `"thresholds"` and `"places"` for an amount, `"needed_by"` (a list of statement references) and `"standing_wanted"` (`["source"]` where it is not given). `takes` is one of the three values of 1.2. A fact that is so or not so has the values `"so"` and `"not so"`. A fact that is one of a list names two or more values. The finder tries every value of each fact. An amount is tried at sample values. These are the `samples` given, or else the amounts of section 10 for its `thresholds`: one step under each threshold, the threshold and one step over it. An amount with neither is refused, because the finder never invents an amount. An amount may instead be declared by a range and a step, and the finder then finds its values by halving in each state (section 22). The finder refuses a declaration with a field outside this list and a known value that is not one of the fact's values.

A **step** is one call of the decision function. The finder keeps every outcome it has worked out, and a call with the same facts is answered from that record without counting again. `limit` is the most steps the finder takes (`find.DEFAULT_LIMIT`, 100,000, where it is not given).

### 9.2 Missing facts and missing rules

`find.facts(decide, facts, question, known=None, limit=DEFAULT_LIMIT, *, method="size", settled=None, unsettled=None, piece=None, version=None, owner=None, case=None, engine=None, settle="answered", time=None, meanwhile=None)` returns a finished hole set over the question, or over a list of questions with a mapping from question to decision function. The work for each question is done in four stages, in this order, and the same steps are taken on every run.

1. The outcome with what is known. A question that is settled has no hole.
2. The outcome that each value of each unknown fact would give on its own.
3. The ways of settling the question (9.3).
4. For each unknown fact not yet shown to matter, whether it can change the outcome.

The finder also looks through the cases it has already seen between these stages, so that a fact that can change the outcome is found early (section 15). The results do not depend on these looks.

An unknown fact **can change the outcome** when there is a state of knowledge, made of what is known with values for any of the other unknown facts, in which supplying a value of the fact changes the outcome. Stage 4 tries the states in order of size. A fact that changes the outcome on its own in stage 2, or that belongs to a way, can change it, so stage 4 tries only the rest.

Each fact that can change the outcome of a question has one missing fact (1.2), which blocks every question whose outcome it can change. Its fields are made as follows.

| Field | Contents |
|---|---|
| `about`, `thing` | The fact's name |
| `in` | One piece reference. `piece` may be a full reference, or a name whose fingerprint the finder makes from the name, the version, the declared facts and the sha256 of each decision function's source where it can be read |
| `case` | `case` as a full reference, or a name with the fingerprint of the name. With no case given, the case is null when nothing is known and is otherwise identified by the known facts |
| `position` | The fact's place in the declaration |
| `takes`, `values`, `unit` | From the declaration. An amount has no values |
| `needed_by` | From the declaration, or not worked out with the reason that the decision function does not say which statements read the fact |
| `each_value` | For each question it blocks and each value: the value (for an amount the range `"exactly A"`), the outcome's answer and how it holds. An outcome that is not settled is written as the answer `"not settled"`, holding `"still open"` |
| `standing_wanted` | From the declaration |
| `time` | Given only where `time` names the fact: `time` is a mapping from the name of a declared fact to the field `time` of 1.10, which is put on that fact's missing fact and on no other hole. A name that is not declared raises `FindError`. A declared fact that has no hole takes no time |
| `meanwhile` | Given only where `meanwhile` names the fact: a mapping from the name of a declared fact to the field `meanwhile` of 1.11, under the same rules as `time`. The finder does not work out what stands, because a decision function does not say |

A question that is not settled, and whose outcome no fact can change, has one missing rule (1.4). Its target is the question, its class of cases is the known facts, its examples are up to two complete cases in which the question stays open, and its forms wanted are not worked out with the reason that a decision function gives no form for a statement. Its one way is the missing rule itself.

When the limit is reached, the finder stops. The set holds the holes and ways that were finished, says that it is not complete, and carries one limit notice. A fact gets a hole only when it is shown to change the outcome and every value of it has been tried. A way is reported only when it is confirmed. The notice names the questions not finished, the stage at which each stopped, and the facts not yet decided, and suggests a limit ten times larger.

**Question:** How is a date put on a found hole?

```python
from holeform import find, times

FACT = "the medical report is clear"
wanted = {"from": None, "until": "2027-03-05", "at_close": "lapses",
          "if_unfilled": [{"question": "Is cover given?", "outcome": "no", "holds": "by the offer's terms"}]}
holes = find.facts(lambda facts: {"so": "yes", "not so": "no"}.get(facts.get(FACT)),
                   [{"name": FACT, "takes": "so or not so"}], "Is cover given?", piece="cover", case="offer 12",
                   time={FACT: {"wanted": wanted, "true_of": None, "good_for": {"amount": "30", "unit": "day"}}})
hole = holes["holes"][0]
print("On 5 March:", times.standing(hole, "2027-03-05"))
print("On 6 March:", times.standing(hole, "2027-03-06"))
print("A report of 3 March is good until", times.good_until(hole, "2027-03-03"))
```

It prints:

```
On 5 March: wanted
On 6 March: lapsed
A report of 3 March is good until 2027-04-02
```

**Answer:** By the argument `time`. The hole then stands in time as any other does (1.10).

### 9.3 Ways

A set of unknown facts **settles** a question when the outcome is settled for every combination of values of its facts, the other unknown facts staying unknown. A **way** is a smallest such set. The ways of a question are reported in the order of 1.8: by size, then by the place of each fact in the declaration. `find.ways(decide, facts, question, known=None, limit=DEFAULT_LIMIT, *, method="size", settled=None, unsettled=None)` returns them without the holes, as `{"outcome", "ways", "complete", "calls", "method"}`. The method is `"size"`, `"proofs"` or `"bound"`.

The method `"size"` tries sets in order of size with `search.minimal_sets_by_search`. It works for any decision function. It must try every set before it can say that it has found every way. In the timings of the tests it finished at 10 unknown facts and did not finish at 20 within 200,000 steps.

The method `"proofs"` works from the cases that show the question open. Each assignment that leaves the question open is first extended, fact by fact, with the first value of each fact that still leaves it open. The facts that cannot be added form a set D, and each of their values settles the question. Two complete assignments are then made that differ in one fact of D. Where their outcomes differ, every settling set must contain that fact. Where no such pair is found, every settling set must contain a fact of D. The candidates are the smallest sets that meet every such condition (`search.minimal_hitting_sets`). Each candidate is tested by the definition. A candidate that settles the question is a way once each of its proper subsets has been tested and found not to settle it. A candidate that fails gives a new assignment, and the search goes on until every candidate settles the question.

The method `"proofs"` rests on the decision function **keeping its answers**: once an outcome is settled, supplying more facts leaves it as it is. The finder checks this on what it has worked out. It compares the outcome of each complete assignment it makes with that of the assignment it was made from, where that one is settled. Each way found is checked against all of its proper subsets. At the end, the finder compares every settled outcome in its record with the outcome of every fuller assignment in the record. When it finds a function that changed a settled answer, it discards that work and uses the method `"size"`. `find.ways` reports the method used.

An engine may pass two shortcuts, which the finder uses only in finding ways. Each is called with an assignment `{name: value}` of unknown facts. `settled(assignment)` returns true when the engine already knows that the assignment settles the question. `unsettled(assignment)` returns true when the engine can prove that it does not. A shortcut that is wrong makes the ways wrong. Where an outcome taken from a shortcut becomes one of the cases that show a hole (section 16), the finder calls the decision function for that case, so that every case shown is in the record of calls. Where the two calls of such a pair give the same outcome, the shortcut was wrong, and the finder raises `FindError` and names the two cases.

The method `"bound"` is for a decision function whose settled answers can change back: one that settles a question with some facts and leaves it open, or answers it otherwise, when more are supplied. It needs the function `unsettled`, and the caller states by choosing the method that `unsettled` has two properties. It returns true only for an assignment that leaves the question open. And it is **kept under removal**: where it returns true for an assignment, it returns true for every assignment made from that one by leaving facts out. A program that reasons with conclusions held in the normal course can often supply such a function: it shows two complete cases that agree with the assignment, are in no doubt themselves, and differ in the answer.

The method works in two stages. The first stage applies the method of proofs to `unsettled` alone, treating an assignment as settled where `unsettled` does not show it open. That method is exact for this function, because an assignment not shown open stays so when facts are added. Its result is the smallest sets of facts no assignment of which is shown open. Every set that settles the question is such a set, so every way contains one of them. The second stage gives those sets to `search.minimal_sets_above` as seeds and tests each set above them by the definition, with the decision function and both shortcuts. A way found is checked against all of its proper subsets. The calls of `unsettled` in the first stage are counted apart from the calls of the decision function, under the same limit, and `find.ways` reports them as `"bound": {"calls", "sets"}` beside the method.

The finder uses the method `"size"`, and reports it, in five cases: a fact is an amount declared by a range, whose values are found from the decision function in each state; `unsettled` does not show the question open with what is known; the first stage sees that `unsettled` is not kept under removal; the first stage reaches the limit; a proper subset of a way settles the question. The method without a function `unsettled` is refused. As with the shortcuts, a function `unsettled` that lacks either property in a way the finder does not see makes the ways wrong.

The cost of the second stage depends on the seeds. Where each seed is itself a way, the stage tests the seeds and stops. Where a seed is not a way, every set above it is tried, and their number grows with the number of facts as it does for the method `"size"`.

### 9.4 Clashes

`find.clashes(consistent, statements, limit=DEFAULT_LIMIT, *, question=CLASH_QUESTION, piece=None, version=None, owner=None, case=None, engine=None)` returns a finished hole set of the smallest sets of statements that cannot stand together. Each statement is a member of 1.5: `what` and `text`, with `piece`, `number`, `owner`, `source` and `firmness` where they apply. `consistent(subset)` is called with the statements of a subset in the order given, and returns True or False. The finder takes it that a set that cannot stand together still cannot when statements are added, and finds the sets with `search.paired_minimal_sets`. A step is one call of `consistent`.

Each set is one clash (1.5). Its `where`, `for_whom` and `also` follow from what its members are. It blocks the question `find.CLASH_QUESTION`, "Can these statements all stand together?", which stands refused. It lists one repair for each member, which withdraws it. The changes of the repair are worked out by calling `consistent` on every statement except that member: where they then stand together, the question changes from "no" to "yes", and otherwise nothing changes. The one way of the question holds every clash. When the limit is reached, the set holds only clashes whose members and repairs were all worked out, and carries a limit notice.

## 10. Threshold cases

The module `holeform/cases.py` makes the cases of a grade 2 missing computation around the thresholds that a rule uses (1.3). A rule is `{"inputs", "thresholds", "combine", "returns"}`.

| Field | Contents |
|---|---|
| `inputs` | `[{"thing", "places", "unit"}]`. `places`, a whole number, is the input's declared decimal places |
| `thresholds` | Each `{"input", "comparison", "amount"}`, or `{"input", "comparison", "other", "at"}` comparing two inputs at the amounts listed in `at`. The comparison is `"at least"`, `"more than"`, `"at most"`, `"less than"` or `"equal to"` |
| `combine` | `"all"` (the default) or `"any"` |
| `returns` | The value when the rule holds and the value when it does not (`["so", "not so"]` by default) |

Every amount is a decimal string, with optional thousands commas, and no floating-point number is used. A **step** is one unit in the last declared decimal place of the input. Where the input declares no places, the step is one unit in the last decimal place written in the threshold's own amount, so that "12.50" gives a step of 0.01 and "730" a step of 1. Amounts are written with exactly the input's places and without commas.

`cases.threshold_cases(rule)` returns, for each threshold in order, the cases one step under it, at it and one step over it, each `{"name", "inputs", "expected", "why", "follows"}`. `expected` is the value the rule fixes. `follows` is empty. In a rule with several inputs, the inputs not being varied are held at a value that makes their own thresholds decisive: each holds for `"all"` and each fails for `"any"`. The held value is the first of the threshold, one step under it and one step over it that does this. A comparison of two inputs varies each input in turn about each amount in `at`, with the other held at that amount, and is the only threshold of its rule. A case already made is not made twice.

`cases.samples(amounts, places=None)` returns the amounts one step under, at and one step over each threshold, ascending, each once. The finder uses it for an amount declared with thresholds. `cases.hole_thresholds(rule, used_by=())` returns the thresholds as the `thresholds` field of 1.3. That field has no comparison "equal to", so "equal to" is given as "at least" and "at most" at the same amount. A comparison of two inputs is given at each of its amounts, once for each input. A rule out of form raises `CasesError` with a sentence naming the fault.

## 11. Wrapper

`wrap.wrap(decide, facts, name="decision function", version=None, *, question=None, owner=None, method="size", limit=DEFAULT_LIMIT, statements=None, consistent=None, settled=None, unsettled=None, settle="answered")` returns an engine with the seven calls of 6.1, built on the finder. `decide` is a decision function with `question` naming its question, or a mapping from question to function. Given `statements` and `consistent` together, the engine also answers the question `find.CLASH_QUESTION` with the clashes of 9.4. Its method `ask(question, case)` returns an answer that `holes_of` takes.

A case is `{"name": name or null, "facts": {fact: value}}`, or a plain mapping of facts. A named case keeps the fingerprint of its name, and so its keys, as facts are added to it. The engine records each case it has seen, so that `check_value` can find the facts of a hole's case.

| Call | Answer |
|---|---|
| `holes_of(answer)` | The finder's hole set for the answer's question and case, with `of` set to the answer |
| `holes_over(piece, questions, case=None)` | The finder's hole set, and the clashes where the questions include the clash question. A piece other than the engine's own is refused |
| `check_value(hole, value)` | The value is supplied and the holes are found again. `closes` is true when the hole is absent from the new set and its fact is no longer missing. `clash` is null |
| `clashes(hole, inputs, value)` | `None`, because a decision function holds nothing that a computed value could clash with |
| `check_statement(hole, statement)` | `{"closes": false, "clashes": [], "why": ...}`, where the reason is that the engine cannot tell: a decision function cannot take a new statement |
| `check_repair(hole, repair)` | For a listed repair that withdraws one of the statements: `resolved` is whether the clash's other members stand together, `clashes` lists clashes that were not there before, and `changes` is worked out as in 9.4. Any other repair gets `resolved` false with the reason that the engine cannot tell |
| `describe()` | The engine's name and version, no internal patterns, and the words that it takes facts as values and no statements |

An engine made by `wrap()` passes `conform()`.

## 12. Command line

`python -m holeform` runs the module `holeform/__main__.py`. Each command prints exactly what the library's own function returns, written in UTF-8 with plain line ends.

| Command | Prints |
|---|---|
| `validate FILE` | A sentence saying that the file holds a valid hole, hole set or limit notice. A hole that has neither its key nor its sentences is checked as an engine gives it. On a fault, the faults of `form.validate()` one to a line |
| `interface FILE` | `views.interface_text()` of the hole set in the file |
| `readiness FILE [LEDGER]` | `views.readiness_text()` of the hole set, with the ledger read from the file where one is given |

The exit status is 0 on good input. On bad input it is 1, with sentences on standard error that name the fault: a file that cannot be read, a file that does not hold JSON of the form, an object with faults, a file that does not hold a hole set where one is wanted, a set with a hole of a case given to `interface`, or a ledger that is absent or cannot be read. A command used wrongly exits with 2 and prints its usage.

## 13. Stability check

An outcome is **stable** when every state reached from what is known by supplying further facts gives the same outcome. In such a state each unknown fact is absent or has one of its values. A **changing group** is an assignment of values to further facts whose state gives another outcome. The **smallest changing groups** are the changing groups of the least size, every one of them.

`find.stable(decide, facts, question, known=None, limit=DEFAULT_LIMIT)` checks the outcome the decision function gives with what is known. The definition applies to an outcome that is not settled as well. Such an outcome is stable when no further fact settles the question.

The result is an object with these fields.

| Field | Contents |
|---|---|
| `outcome` | The `Outcome` with what is known |
| `case` | What is known, as `{"facts", "outcome", "holds"}` |
| `stable` | True, false, or null where the limit was reached before any state gave another outcome |
| `changes` | The smallest changing groups, each `{"facts", "outcome", "case"}`: the group as `{name: value}`, the `Outcome` it gives, and its case as `{"facts", "outcome", "holds"}`, which holds what is known with the group added and the outcome the decision function gave for it |
| `complete` | Whether the search finished |
| `calls` | The calls of the decision function |
| `limit` | A limit notice (1.6) where the search stopped, else null |

The check tries the states in order of size: every group of one further fact first, then every group of two, and so on. Within a size it tries the sets of facts in the order of the declaration, and for each set one value of each group of values first (section 15). It stops after the size at which it found the first changing group, so the groups it lists are all the groups of that size. Where it finds none, it has tried every state, and the outcome is stable. Showing an outcome stable therefore takes one call for each state reached from what is known.

The changes are listed by the places of their facts in the declaration and then by the order of their values. Where the limit is reached, `complete` is false, the changes are those found so far, and each is confirmed by its call. `stable` is then false where a change was found and null otherwise. The limit notice says how many calls were made, how many changes were found and the size of group reached. Its question stands `"leaning"` where the outcome is settled, because the answer was given and is not shown to be stable, and `"open"` otherwise.

## 14. Stable answers

`find.facts`, `find.ways` and `wrap.wrap` take the option `settle`. Its value is `"answered"` or `"stable"`, and any other value raises `FindError`.

- With `"answered"`, the default, an answer the decision function gives settles the question.
- With `"stable"`, an answer settles the question only when it is stable (section 13). The finder works with the **stable outcome** of each state: the outcome the function gives where that outcome is settled and stable, and not settled otherwise.

Every result of section 9 is then defined on the stable outcome. A missing fact is a fact that can change the stable outcome, and its `each_value` rows give the stable outcome of each value. A way is a smallest set of facts whose every combination of values gives a stable answer. A missing rule is reported where no further fact gives a stable answer.

The stable outcome keeps its answers: a state that holds a stable state has the same stable outcome. The method `"proofs"` of 9.3 therefore applies to every decision function under this option. An interview that asks for a missing fact at each step, and stops when the set holds no hole, ends with the answer the function gives for every fact the applicant holds.

The finder keeps what each stability check shows. A state shown stable is remembered, and every state that holds it has its outcome without a call. A state shown not stable is remembered with the state that gave another outcome, and every settled state it holds is not stable either. Before trying further states, the check reads its record of calls for a state that holds the one being checked and gave another outcome.

The option costs calls where an answer is stable. Each stable answer is shown stable by one call for each state reached from it. On a function with many facts and many values this can take the whole limit in working out what each value of one fact decides. Section 13's check costs less where the answer changes, because it stops at the first size with a change.

The engine's shortcut `settled` speaks of the answer, and is not used under this option. The shortcut `unsettled` is used.

## 15. Order of the search

The cost of the search is its number of calls. Some of its results cannot be shown with fewer calls than the states they speak of, whatever the order:

- that a fact never changes the outcome takes one call for each state of the other unknown facts;
- that an outcome is stable takes one call for each state reached from what is known;
- for a decision function that changes a settled answer as facts are added, that the ways found are all the ways takes at least one call for each set of facts that holds no way.

The finder orders its calls so that the facts and values that matter are found early and are in the set when the limit is reached. Every result is confirmed by calls before it is reported. A fact is reported as missing only with the two cases that show it (section 16). A way is reported only when every combination of its values has been tried. "Stable" is reported only when every state has been tried.

The order has these parts.

1. **Reuse.** Every call is kept in a record keyed on the assignment, and a call with the same facts is answered from it.
2. **Single facts first.** The outcome of each value of each unknown fact on its own is worked out before any group.
3. **Groups of values.** The values of a fact that gave the same outcome on their own form a group. Where the finder goes through the values of a set of facts, it tries one value of each group first and the other values after. The grouping only orders the calls, and every value is still tried.
4. **Cases that differ.** Each state whose outcome differs from the outcome with what is known is walked back. Its facts not yet shown to matter are taken away one at a time while the outcome stays the same, and the first fact whose removal changes the outcome can change it. Each fact already shown to matter is varied over its values in the first two states of each outcome, so that states of other outcomes are seen. Each fact not yet shown to matter is then added, with each of its values, to up to eight such states, taken in turn from each outcome. These looks are made after the single facts, between the sizes of the search for ways, and before the full search of stage 4.
5. **Open assignments.** To test whether a set of facts settles the question, the finder first reads its record for an assignment over exactly that set that leaves the question open. It then adds each missing fact to an open assignment it has seen over the set less that fact. Only then does it go through every combination, with the values seen most often in open outcomes first.
6. **Stage 4.** States are tried by size. Within a size, the sets that hold most facts already shown to matter come first, in the order of the declaration, and each set's values follow part 3.

The results of `find.facts` and `find.ways` do not depend on the order of the calls, and a test compares them with a stored set of results. The cases that show a hole may differ between the two methods, because each method sees different cases on its way.

## 16. Cases that show a hole

A missing fact and a missing rule may carry the field `shown_by`, a list of **cases**. A case is `{"question", "facts", "outcome", "holds"}`: the question, the facts as `{name: value}`, and the outcome the decision function gave for those facts, in the words of `each_value`. The field is optional, so a hole made without it validates as before.

| Kind | `shown_by` |
|---|---|
| Missing fact | Two cases for each question the hole blocks, in the order of `blocks`. The two cases of a pair differ only in the thing of the hole, which one of them may lack, and their outcomes differ |
| Missing rule | One or two cases in which the question stays open. The finder gives the cases of `examples` |

The finder fills `shown_by` for every missing fact and missing rule it reports. Calling the decision function with the facts of each case gives the outcome the case records. Under `settle="stable"` the cases still record what the function gives, and the pair of a missing fact is found from the stable outcomes with at most two further calls. Where the stable outcomes of a state and of the same state with the fact differ, and the function gives both the same answer, the state is not stable. The state found to give another answer then gives the pair, with the fact added or taken away.

The field is not part of the hole's identity (1.7), and the sentences do not read it. `form.validate()` checks its shape, that each question is one the hole blocks, and, for a missing fact, the pairs.

## 17. The record of the search

A hole set may carry the field `search`, which records the search that made it. The finder and the wrapper always give it.

| Field | Contents |
|---|---|
| `calls` | The calls of the decision functions, or of the consistency function for clashes |
| `settle` | `"answered"` or `"stable"` for a search of decision functions (section 14), and null for a search for clashes alone |
| `questions` | For each question of the set, in the set's order, `{"question", "method"}`. `method` is `"size"`, `"proofs"` or `"bound"`, the method that found the question's ways, or `"paired minimal sets"` for clashes. It is null where no search for ways was made, because the question was settled with what was known or the limit came first |

The method recorded is the one that was used. Where the method `"proofs"` saw the function change a settled answer and gave way to `"size"`, the record says `"size"`, and likewise where the method `"bound"` gave way. A set whose record names `"bound"` does not validate under a release before 1.5. A set without the field validates as before.

## 18. Wording of reports

- **Long lists of values.** Where the rows of one question in a missing fact number more than five, the sentence for the holder of the case says each outcome once, with the values that give it. A run of three or more consecutive amounts with one outcome is said by its count and its first and last amount, as "any of the 21 amounts tried from exactly 1329 dollars to exactly 2960 dollars". The values that leave the question open are said once, as a count. Five rows or fewer are said one to a sentence, as before. Where a fact that is one of a list has more than twelve values, the question for the holder gives their number and the first and last of them.
- **Units.** A unit is declared in the singular. An amount of exactly 1 takes the singular, and every other amount the plural: "1 dollar", "2 dollars", "1.50 dollars". "In" takes the plural: "an amount in dollars". The plural adds "es" after s, x, z, ch and sh, turns a final y after a consonant into "ies", and otherwise adds "s". The each_value rows of an amount are said with the unit, as "exactly 729 days".
- **Readiness over a limit notice.** Where the hole set carries a limit notice, the readiness report gives the hole ranked first as "First in the ranking", says that the ranking rests on what was found before the search stopped, and names no filling as the best. `views.readiness()` gives `"limited": true` in `next`.
- **A reason that ends a sentence.** A reason that is not worked out and already ends with a full stop is not given a second one.

## 19. Boundaries

A **boundary** of a decision function along an amount is a pair of neighbouring amounts on a grid, one step apart, at which the function gives different answers while every other fact is held. An **answer** here is the outcome as `find.read_outcome()` reads it (9.1). An outcome that is not settled is an answer like any other, so a boundary between an answer and "cannot tell" is a boundary.

The **grid** of a range is the low limit, then one step at a time up to the high limit. The low limit, the high limit and the step are decimal strings. The step is more than zero, the high limit is above the low limit, and the range is a whole number of steps; any other range raises `CasesError`. Amounts on the grid are written with the decimal places of the low limit or of the step, whichever has more. The search works with the positions of amounts on the grid, which are whole numbers, so that every midpoint is exact.

The **starting amounts** are the two limits with either an even spread or a list:

- a whole number n, at least 2, gives n amounts evenly spread from the low limit to the high limit, each rounded to the nearest position on the grid;
- a list gives those amounts beside the two limits, each on the grid;
- with neither, the spread is of 9 amounts (`cases.DEFAULT_STARTS`).

`cases.boundaries(decide, facts, question, known, amount_name, low=None, high=None, step=None, starts=None)` calls the decision function at each starting amount, with the facts of `known` held. Every gap between two neighbouring starting amounts whose answers differ is halved: the function is called at the midpoint, and each half whose two ends give different answers is halved again, until its ends are one step apart. Where the midpoint's answer differs from both ends, both halves are halved. Each amount is called once. `facts` is the declaration of 9.1. The amount must be declared as an amount and must not be among the facts held. Where `low`, `high` and `step` are not given, the amount's declared range and step are used (section 22), with its declared starting amounts where `starts` is not given.

The result is an object with these fields.

| Field | Contents |
|---|---|
| `question`, `amount`, `held` | The question, the amount varied and the facts held |
| `low`, `high`, `step` | The range and the step |
| `starts` | The starting amounts, ascending |
| `tried` | Every amount called, ascending |
| `boundaries` | Each boundary, ascending, as `{"below", "above", "cases"}`: the last amount with the first answer, the first amount with the second, and the two cases `{"facts", "outcome", "holds"}` with the outcome the function gave for each |
| `unexamined` | Each pair `[from, to]` of neighbouring amounts tried, more than one step apart, whose answers agree |
| `calls` | The calls of the decision function, which equal the amounts tried |
| `said` | What the result claims and what it does not, in sentences |

The result claims only its boundaries. Halving finds a boundary in each gap whose ends differ. Such a gap may hold more boundaries than are found, because each halving keeps the halves whose ends differ and does not look inside a half whose ends agree. The result makes no claim about a gap whose ends agree: the answer may change and change back inside it. `said` states both, and lists the gaps not examined.

A search that finds b boundaries makes at most the starting amounts plus b times h calls, where h is the least whole number with 2 to the power h at least the number of steps in the range. A search that finds none makes exactly the starting amounts.

## 20. Thresholds on a worked-out amount

Some thresholds apply to an amount that the decision function works out from several inputs, such as a net income worked out from a gross income and several deductions. No single input has such a threshold, so the threshold cases of section 10 cannot be made from the inputs' own amounts.

`cases.derived_cases(work_out, inputs, thresholds, along, held, low, high, step, starts=None)` finds input amounts for such a threshold. `work_out` is the developer's function. It is called with a read-only mapping from each input to its amount as a decimal string, and returns the worked-out amount as a decimal string, a `Decimal`, a whole number or a `Fraction`. A float is refused. `inputs` names the inputs. `thresholds` is a list of `{"comparison", "amount"}` on the worked-out amount, with the comparisons of section 10. `along` is the input varied. `held` gives the amount of every other input. `low`, `high`, `step` and `starts` are the range of the input varied, as in section 19.

Worked-out amounts are compared as fractions, so that every comparison is exact. For each threshold the input is halved twice by the method of section 19: once on whether the worked-out amount is under the threshold, and once on whether it is over it. The cases are these.

| Side | Case |
|---|---|
| `"under"` | The amount on the under side of the first boundary of the first halving |
| `"at"` | An amount among the sides of the boundaries, or else among the amounts tried, at which the worked-out amount equals the threshold |
| `"over"` | The amount on the over side of the first boundary of the second halving |

Each case is `{"name", "side", "inputs", "worked out", "holds"}`: the inputs with the amount of the input varied, the worked-out amount, and whether it stands in the threshold's comparison. A case just under or just over is one step of the input from an amount on the other side of the threshold, so it differs from the threshold by at most the change one step of the input makes in the worked-out amount.

Halving assumes that the worked-out amount crosses the threshold between two starting amounts. Where it does not, the threshold is **not reached** along that input. The entry of each threshold gives `reached`, the `least` and `greatest` values the worked-out amount took at the amounts tried, the number of `crossings` found, its `cases` and a sentence `said`. Where it crosses the threshold more than once, the cases are taken at the lowest crossing and the sentence says so. The result also gives the amounts tried and the calls, one for each amount tried.

## 21. Maps, stored cases and comparisons

`cases.boundary_map(decide, facts, question, states, amounts=None)` makes a **boundary map**. `states` is a list of the facts held, one object for each state. In each state, each amount declared by range (section 22) that the state does not hold is searched by section 19 with its declared range, step and starts. `amounts` limits the search to the amounts named. The map is `{"question", "states", "rows", "table", "cases", "calls"}`. Each row is the result of section 19 for one state and one amount. The table has one line for each boundary, `{"state", "amount", "below", "above", "answer below", "answer above"}`. The cases are the two cases of every boundary, each once, in the order of the rows. `calls` is the sum of the rows' calls. `cases.map_text(m)` gives the map as plain text.

`cases.regression_cases(m)` gives the cases of a map in a form that can be stored: `{"form": "boundary-cases/1", "question", "cases": [{"facts", "outcome", "holds"}]}`. It is plain JSON. `cases.stored_bytes(stored)` gives its bytes: UTF-8, keys sorted, one space of indent and a final line end, the same bytes on every run. `cases.rerun_cases(stored, decide)` calls the function with the facts of each stored case and returns `{"question", "cases", "calls", "changed", "said"}`. `changed` lists each case whose outcome or holding differs, as `{"facts", "was", "now"}`. A stored set out of form raises `CasesError`.

`cases.differences(first, second, facts, question, states, amounts=None)` compares two decision functions over the same facts. A map of each is made over the same states. Every case of either map is put to both functions, and the cases where they give different answers are returned as `{"facts", "first", "second"}`. The result also gives the facts of every case tried, their number, the calls and a sentence. Only the two maps' boundary cases are tried, so two functions that differ only away from both functions' boundaries are not told apart.

## 22. Amounts declared by range

A declared fact that is an amount may give `"range": [low, high]` and `"step"` in place of `samples` and `thresholds`, with `"starts"` where its starting amounts are not the default spread. `places` is not given with a range, because the step fixes the places. A range with samples, thresholds or places, a step or starts without a range, and a range that is not a whole number of steps are refused with `FindError`.

Such an amount has no fixed values. In each state the finder visits, its values are found by section 19, with the facts of that state held: they are the amounts either side of each boundary found, ascending, or the low limit where no boundary is found. The values are kept for each state, so that a state is searched once. Each call of these searches is a call of the decision function and is counted against the limit.

Where the finder goes through the values of a set of facts (section 15), the facts with fixed values are given their values first, in the order of section 15. The amounts declared by range then take, one after another in the order of the set, the values found in the state made by the facts given so far, with the amounts not yet given left unstated. Every result of sections 9, 13 and 14 is then defined on these values. A row of `each_value` gives the values found with what is known alone.

A declaration with no amount declared by range is not changed by this section. The values are found one amount at a time, with the others held. A change of answer that needs two amounts to move together, where neither moves the answer while the other is unstated, is therefore not seen, and a pair of boundaries between two starting amounts that give the same answer is not seen either. On generated functions, an interview with amounts declared by range ended with the wrong answer in 1 of 600 cases for this reason.

Copyright © 2026 Edward Chalk (edward.chalk@sapientronic.ai). Released under the MIT licence; see [LICENSE](../LICENSE).
