"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The wrapper (specification 11). wrap(decide, facts, ...) turns a plain decision function into an engine with the seven
calls of specification 6.1, so that the rest of the package can use it: the views, the gates of fill.Desk, the
ledger, and conform(). The holes come from find.py.

A decision function answers a question from a set of facts and does nothing else. Where one of the seven calls asks
for more than that, the wrapper answers it in the following ways.

- check_value(hole, value) supplies the value and finds the holes again. The value closes the hole when the hole is
  absent from the new set and its fact is no longer missing. A decision function holds no statements, so the value
  clashes with nothing.
- clashes(hole, inputs, value) returns None, because the function holds nothing that a computed value could clash
  with.
- check_statement(hole, statement) returns closes false with the reason that a decision function cannot take a new
  statement, so the engine cannot tell whether it closes the hole. The proposal is then refused with that reason.
- check_repair(hole, repair) checks a listed repair that withdraws a statement, by calling the consistency function
  again, when the wrapper was given the statements and a consistency function. Any other repair gets the answer that
  the engine cannot tell.

A case is given as {"name": name or None, "facts": {fact: value}}, or as a plain mapping of facts. A named case keeps
the same identity, and so the same keys, as facts are added to it. A case without a name is identified by its facts.
"""
import types

from . import find, form, harness

CANNOT_TELL_STATEMENT = ("The engine cannot tell whether this closes the hole. It is a decision function, which "
                         "answers from facts and cannot take a new statement.")
CANNOT_TELL_REPAIR = ("The engine cannot tell whether this repair resolves the clash. It can check only a listed "
                      "repair that withdraws one of its statements.")
STATEMENT_FORM = ("This engine is a decision function. It takes facts as values and takes no statements. A rule or a "
                  "definition is written into the function by its owner.")


class Wrapped:
    """An engine made from a decision function. Build it with wrap()."""

    def __init__(self, decide, facts, name, version, question=None, owner=None, method="size",
                 limit=find.DEFAULT_LIMIT, statements=None, consistent=None, settled=None, unsettled=None,
                 settle="answered"):
        if not isinstance(name, str) or not name.strip():
            raise find.FindError("A wrapped engine is named by a non-empty string.")
        if version is not None and not isinstance(version, str):
            raise find.FindError("The version of a wrapped engine is a string.")
        if callable(decide):
            if question is None:
                raise find.FindError("Name the question that the decision function answers.")
            decide = {question: decide}
        elif question is not None:
            raise find.FindError("A mapping from question to function names its own questions.")
        self.decide = dict(decide) if isinstance(decide, dict) else decide
        qs, fns = find._questions(self.decide, list(self.decide) if isinstance(self.decide, dict) else [])
        self.decl = find.declare(facts)
        self.facts = facts
        self.name, self.version, self.owner = name, version, owner
        self.method, self.limit, self.settled, self.unsettled = method, limit, settled, unsettled
        find._check_settle(settle)
        self.settle = settle
        if (statements is None) != (consistent is None):
            raise find.FindError("Statements and a consistency function are given together, or not at all.")
        self.statements = list(statements) if statements is not None else None
        self.consistent = consistent
        if self.statements is not None:
            find._members(self.statements)
        self.decision_questions = qs
        self.questions = qs + ([find.CLASH_QUESTION] if self.statements is not None else [])
        data = {"piece": name, "version": version, "facts": [f.described() for f in self.decl],
                "functions": [harness.source_fingerprint(fn) for fn in fns],
                "statements": [form.reduce_member(m) for m in find._members(self.statements)]
                if self.statements is not None else []}
        self.piece = {"piece": name, "version": version, "fingerprint": form.fingerprint(data)}
        self._cases = {None: {}}

    # -- cases ---------------------------------------------------------------------------------------------------
    def _case(self, case):
        """(case reference, known facts) for a case as given, recorded so that check_value can find it again."""
        if case is None:
            return None, {}
        if isinstance(case, dict) and "facts" in case and set(case) <= {"name", "facts"}:
            name, known = case.get("name"), dict(case["facts"] or {})
        elif isinstance(case, dict):
            name, known = None, dict(case)
        else:
            raise find.FindError("A case is {\"name\", \"facts\"} or a mapping of facts.")
        known = find._known(self.decl, known)
        ref = find._case(name, known) if name is not None else find._case(None, known)
        self._cases[ref["fingerprint"] if ref else None] = known
        return ref, known

    def _engine(self):
        return {"name": self.name, "version": self.version or "none given"}

    # -- the seven calls -------------------------------------------------------------------------------------------
    def ask(self, question, case=None):
        """The answer to one question in a case, as an object that holes_of() takes."""
        if question not in self.decision_questions:
            raise find.FindError("The engine does not answer the question %r." % (question,))
        ref, known = self._case(case)
        o = find.read_outcome(self.decide[question](types.MappingProxyType(dict(known))))
        return {"question": question, "case": {"name": ref["name"] if ref else None, "facts": dict(known)},
                "outcome": {"settled": o.settled, "answer": o.answer, "holds": o.holds}}

    def holes_of(self, answer):
        """The hole set of one answer, as ask() gives it."""
        q = answer["question"]
        return self._set([q], answer.get("case"), of={"answer": q})

    def holes_over(self, piece, questions, case=None):
        """The hole set of the piece over the questions, for a case or for none."""
        if piece != self.name:
            raise find.FindError("This engine holds the piece %s, not %s." % (self.name, piece))
        return self._set(list(questions), case, of={"questions": list(questions)})

    def _set(self, questions, case, of):
        stray = [q for q in questions if q not in self.questions]
        if stray or not questions:
            raise find.FindError("The engine does not answer the question %r." % (stray[0] if stray else None,))
        ref, known = self._case(case)
        parts = []
        decision = [q for q in questions if q in self.decision_questions]
        if decision:
            parts.append(find._facts_set({q: self.decide[q] for q in decision}, self.facts, decision, known,
                                         self.limit, self.method, self.settled, self.unsettled, dict(self.piece),
                                         self.version, self.owner, ref, self._engine(), settle=self.settle))
        if find.CLASH_QUESTION in questions:
            parts.append(find.clashes(self.consistent, self.statements, self.limit, piece=dict(self.piece),
                                      version=self.version, owner=self.owner, engine=self._engine()))
        holes = [h for p in parts for h in p["holes"]]
        by_q = {w["question"]: w for p in parts for w in p["ways"]}
        entries = {e["question"]: e for p in parts for e in p["search"]["questions"]}
        record = {"calls": sum(p["search"]["calls"] for p in parts),
                    "settle": self.settle if decision else None,
                    "questions": [entries[q] for q in questions]}
        return form.make_set(of=of, holes=holes, ways=[by_q[q] for q in questions if q in by_q],
                             limits=[n for p in parts for n in p["limits"]], not_mapped=[],
                             complete=all(p["complete"] for p in parts), engine=self._engine(), search=record)

    def check_value(self, hole, value):
        """{"closes", "clash"}: the value closes the hole when the hole is absent once the value is supplied."""
        no = {"closes": False, "clash": None}
        if hole.get("kind") != "missing fact":
            return no
        fact = next((f for f in self.decl if f.name == hole.get("thing")), None)
        case = hole.get("case")
        key = case["fingerprint"] if isinstance(case, dict) else None
        if fact is None or key not in self._cases or not fact.check_value(value):
            return no
        known = dict(self._cases[key])
        known[fact.name] = value
        name = case.get("name") if isinstance(case, dict) else None
        questions = [b["question"] for b in hole["blocks"] if b["question"] in self.decision_questions]
        after = self._set(questions, {"name": name, "facts": known} if name is not None else known,
                          of={"questions": questions})
        gone = hole["key"] not in [h["key"] for h in after["holes"]] and fact.name not in [
            h.get("thing") for h in after["holes"]]
        return {"closes": gone, "clash": None}

    def clashes(self, hole, inputs, value):
        """None: a decision function holds nothing that a computed value could clash with."""
        return None

    def check_statement(self, hole, statement):
        """The engine cannot tell: a decision function takes no statement."""
        return {"closes": False, "clashes": [], "why": CANNOT_TELL_STATEMENT}

    def check_repair(self, hole, repair):
        """A listed repair that withdraws a statement, checked by calling the consistency function again."""
        cannot = {"resolved": False, "clashes": [], "changes": [], "why": CANNOT_TELL_REPAIR}
        if self.statements is None or hole.get("kind") != "clash" or not isinstance(repair, dict) \
                or repair.get("repair") != "withdraw" or not isinstance(repair.get("member"), dict):
            return cannot
        ms = find._members(self.statements)
        target = form.canonical(form.reduce_member(repair["member"]))
        keep = [m for m in ms if form.canonical(form.reduce_member(m)) != target]
        if len(keep) == len(ms):
            return cannot
        members = [form.reduce_member(m) for m in hole["members"]]
        rest = [m for m in ms if form.reduce_member(m) in members and form.canonical(form.reduce_member(m)) != target]
        resolved = bool(self.consistent([dict(m) for m in rest]))
        before = {form.canonical(sorted((form.reduce_member(m) for m in h["members"]), key=form.canonical))
                  for h in find.clashes(self.consistent, self.statements, self.limit, piece=dict(self.piece))["holes"]}
        new = []
        if keep:
            after = find.clashes(self.consistent, keep, self.limit, piece=dict(self.piece), version=self.version,
                                 owner=self.owner, engine=self._engine())
            new = [h for h in after["holes"] if form.canonical(sorted((form.reduce_member(m) for m in h["members"]),
                                                                      key=form.canonical)) not in before]
        stands = bool(self.consistent([dict(m) for m in keep]))
        changes = [{"question": find.CLASH_QUESTION, "from": "no", "to": "yes"}] if stands else []
        return {"resolved": resolved, "clashes": new, "changes": changes,
                "why": "Withdrawing the statement %s." % ("resolves the clash" if resolved else
                                                          "leaves the clash standing")}

    def describe(self):
        return {"name": self.name, "version": self.version or "none given", "internal_patterns": [],
                "statement_form": STATEMENT_FORM}


def wrap(decide, facts, name="decision function", version=None, *, question=None, owner=None, method="size",
         limit=find.DEFAULT_LIMIT, statements=None, consistent=None, settled=None, unsettled=None,
         settle="answered"):
    """An engine with the seven calls of specification 6.1, built on a decision function (specification 11).

    decide: the decision function with question= naming its question, or a mapping from question to function.
    facts: the declaration of find.facts(). name and version: the piece and the engine. owner: the owner's name.
    method, limit, settled, unsettled and settle are passed to find.facts(). With settle="stable" an answer of the
    function counts as settled only when no further fact can change it (specification 14). statements and consistent,
    given together, let the engine report clashes among the statements under the question find.CLASH_QUESTION and
    check a listed repair.
    """
    return Wrapped(decide, facts, name, version, question=question, owner=owner, method=method, limit=limit,
                   statements=statements, consistent=consistent, settled=settled, unsettled=unsettled,
                   settle=settle)
