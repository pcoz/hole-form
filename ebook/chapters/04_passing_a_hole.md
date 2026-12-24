# 4. Passing a hole

The previous chapter compared a hole with the ways in which classical languages represent something that is not known. This chapter turns from a single program to a system of several parts, where the question is how one part asks another for what it lacks.

## A request that can be passed around

**A hole is a request for knowledge that can be passed around.** The engine that raises it can hand it to another program, put it on a queue, show it to a person, give it to a language model or store it for a week. Whoever receives it can act on it without asking anything of the sender because the hole carries with it:

- **what is wanted** in words that a person can read and in fields that a program can read;
- **why it is wanted**: the questions that are waiting for it;
- **who can supply it**;
- **the test** that an answer will have to pass.

When an answer comes back, it is recorded against the same hole. The request, the proposals made for it, the reasons for which any were refused, the answer that was accepted and the name of the person who confirmed it are held under **one key from start to finish**. The key is worked out from the content of the hole, so the same gap raised twice is the same hole.

One condition applies. The content of a hole includes the case it concerns, so **the host has to give each case a consistent and unambiguous name**. A case that is not named is identified by the facts known so far, and a hole about it then has a different key each time a fact arrives. A name such as an order number or a file reference allows the same missing fact to retain its identity as the facts of the case become known.

**The request and the information supplied for it form one logical unit.** The library keeps the hole and the entries of its record as separate objects, and the key joins them. This is the most important property of the approach because most of the difficulty of connecting systems comes from the two being kept apart.

![A request and a reply sent as separate messages, beside a hole that carries the request and what was supplied for it as one unit](../../docs/images/passing-a-hole.svg)

## Comparison with similar methods

Other methods also let a program ask for something it does not have. Each can be extended by a team that needs more. As commonly used, each passes less than a hole does.

| Method | What is passed | What is lost |
|---|---|---|
| **An exception** | A message up the call stack, which can be serialised and sent on | It is written for a programmer, it carries no test for an answer, and the work in progress is abandoned |
| **A future or a promise** | A placeholder for a value that will arrive | It does not say what is wanted, who could supply it or how an answer would be checked |
| **A request and a reply as messages** | Two separate messages | They are matched by an identifier invented for the exchange, and the reason for the request stays behind with the sender |
| **A ticket or a form** | A description for a person, often with validated fields | The validation is whatever its author built, and the computation that was waiting is usually not linked to it |
| **A hole** | The request, its reasons, its test and a key under which everything supplied for it is recorded | The reason and the test travel with the request |

## Problems of conventional architectures

When a request and its reply are separate messages, a system needs machinery to hold them together. Much of the work of building a distributed system goes into that machinery. All of it can be built, and well-run systems build it. The table sets what is usually built against what a standard form for a hole provides from the start.

| Problem | Conventional approach | What a standardised hole provides |
|---|---|---|
| **Matching a reply to its request** | Correlation identifiers are added to every message, and a reply that arrives late or twice needs special handling | Answers are recorded against the hole's key. The key identifies the missing knowledge itself, so it has the same meaning in every exchange and in every system |
| **Finding out why something was asked** | The reason stays in the sender's code, and the path is rebuilt afterwards from logs and tracing tools | The hole lists the questions that are waiting for it |
| **Keeping the state of a conversation** | The sender holds it while it waits, or a workflow engine holds it on the sender's behalf | The state is in the hole and its record, and the sender can forget it |
| **Knowing who to ask** | The route is held outside the message: in the sender, in a broker's configuration or in a workflow engine | The hole says what kind of party should answer. The host keeps only a short table of where each kind is found |
| **Checking a reply** | A reply is accepted because of the channel it arrived on, or checked by code written for that reply | Every answer is checked against the hole for its form and its consistency, and its source is recorded. Whether the source is to be believed is still for the host |
| **Asking a person** | A separate channel, such as a ticket or an email, with no link back to the computation | The same hole is put to the person in plain words, and the answer returns to the question that was waiting |
| **Asking the same thing twice** | Duplicate requests are recognised by identifiers added for the purpose | The same gap has the same key |

## Self-routing

Every message that passes between systems raises the same question: **who can answer this?**

In a conventional architecture the answer is usually held *outside* the message. It may be written into the sender, which calls a named service at a known address. It may be held by a broker, in the topics and subscriptions that somebody configured in advance. It may be held by a workflow engine, which knows the steps and who performs each.

**A hole carries the information needed to decide who should answer it.** It states what kind of thing is missing and who is able to supply it: the person or system that holds the facts of the case, the owner of the rules, a developer, or for a choice the person who has the say. It also names the rules and the case concerned. The engine that raises the hole does not need to know which particular system or person will supply the answer.

This is what is meant here by **self-routing**, and it is worth being exact about how far it goes.

- **The hole settles who should answer, in kind.** That is the part of routing that depends on the meaning of the request, and it travels with the request.
- **The host settles where that party is found.** A host keeps a short table from the kinds of party a hole can name to the places where they are reached. That table is routing configuration, and it is small because it does not depend on the question asked.
- **The suppliers settle the rest.** Whether a system holds the particular case, whether it is the authority on the matter and whether it may disclose the answer are for that system and the host to decide. The hole gives them what they need to decide it.

The return route needs no separate arrangement. An answer is proposed against the hole's key, and the hole lists the questions that are waiting, so an accepted answer arrives at the question that needed it.

The question can also be put the other way round: **who thinks they ought to be able to furnish this information?**

A hole can be left where several systems can see it, and each system decides for itself whether the hole is one it should answer. A customer database recognises a hole that asks for a customer's membership. A pricing service recognises one that asks for an order total. A person who knows the case recognises their own.

So a hole finds its answer in either direction. It can be **sent** to the party it names, or it can be **claimed** by a party that believes it can furnish what is asked.

### A hole addressed to one person

Sometimes the rules do not lack anything. They allow two courses and leave the choice to somebody, and the hole is then addressed to that person alone. Programs may suggest, but only by pointing to a course that the hole lists, and a suggestion waits for the person's word. *Limitation:* the library states the choice and records it. It does not weigh one course against another.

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

### A hole with a date

A hole that waits in a queue may matter only until a certain day. It can say so itself, and then whoever picks it up knows whether it is still wanted. *Limitation:* the library does not read the clock. You pass the present day in.

**Question:** A quote for cover lapses if no medical report comes by 5 March. Is the report still wanted on the 6th, and how long is one good for?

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

**Answer:** No. On 6 March the hole has lapsed, and the rules' answer for a lapse applies. A report true of 3 March would have been good until 2 April.

## Validation, consistency, authority and truth

An answer that is offered for a hole is checked before it is used. It matters a great deal what that check establishes, because an architecture in which any party may offer an answer is only as sound as the acceptance of answers.

| Property of an answer | Established by hole-form? |
|---|---|
| **Validation.** It has the right form and an allowed value | Yes |
| **Closure.** It closes the gap | Yes, by the engine's own check |
| **Consistency.** It conflicts with nothing the engine holds | Yes, by the engine's own check |
| **Provenance.** Where it came from | Recorded as the source states it |
| **Authority.** The source is who it says it is, and is entitled to answer | No. This is for the host |
| **Truth.** An externally supplied fact is correct | No |

A hole that asks whether a customer is a member can be answered "so" by a system that is mistaken. The answer has the right form, it closes the hole and it may conflict with nothing, and it is still false. A wrong answer of this kind is not caught by the check.

Three things follow for a design.

1. **A host decides which sources it accepts for which facts.** The library accepts a value from a named source, or from the named person who holds the case, without a second person's confirmation. Naming the sources that count is the host's decision.
2. **Claiming is for sources the host already accepts.** A hole left open to be claimed is open to the systems the host has admitted. An offer from one of them that does not fit is refused, with the reason recorded, and the hole stays open for another.
3. **Rules and code always need a person.** A rule, a repair or a function is used only after a named person has confirmed it, because a filling can pass every test and still be the wrong rule.

One further caution concerns code. The harness runs a proposed function against test cases, and it *does not isolate the function from the machine*. The function runs with the rights of the program that calls it. Code drafted by a language model or received from outside should therefore be reviewed by a developer before it is run.

## Loose routing between systems

Self-routing, the single key and the checking of every answer together allow **loose routing of messages between systems**. The part of a system that carries a hole needs little knowledge of the sender, the receiver or the workflow. Four things follow.

1. **The answer may come from more than one place.** The engine does not have to know in advance which system will answer, and the answer does not have to return by the path on which the request left.
2. **Several parties can be asked at once.** The same hole can be offered to a database, an agent and a person together, and each proposal is checked against it.
3. **Sources can be added and removed.** A new source of facts has to be able to read a hole and propose an answer, and the host has to admit it. The engines that raise holes are not changed.
4. **Nothing has to be running at the same time.** A hole is data. It can wait in a queue or a database until something is able to answer it. While it waits it can say what stands in the meantime, so that whoever picks it up knows how things lie.

The engine and the systems that supply answers are therefore joined by the format of a hole and by the host's list of accepted sources. Neither has to know the other's interface.

*The library supplies the unit and leaves the carrying to the host.* It defines the hole, writes the request, checks the answer and keeps the record. Any queue, bus, database or inbox can carry a hole from one place to another.

## Consequences

Four consequences matter most for the design of a system.

1. **A program can know what it does not know.** It can tell an answer that is settled from an answer that only looks settled because a fact was assumed.
2. **A request for knowledge travels as one unit and says who should answer it.** The request and what is supplied for it are joined by a key that identifies the missing knowledge itself. The engine needs no correlation scheme of its own and no knowledge of who will answer, so systems can be joined loosely.
3. **Proposing an answer is separated from accepting it.** A person, another program or a language model can propose. The engine decides whether the proposal closes the gap and conflicts with nothing, and a rule, a repair or code is used only after a named person has confirmed that it says what was meant.
4. **The gaps of a system become its interface.** The list of what is missing is also the list of questions to ask a person, the fields of a form, the tools of an agent and the brief for a developer.

The next chapter turns to what these four do to the code of an ordinary business system.

---

Previous: [Holes as values](03_holes_as_values.md) | [Contents](../index.md) | Next: [Hard-coded decisioning and workflow](05_hard_coded_decisioning_and_workflow.md)
