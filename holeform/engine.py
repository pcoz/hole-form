"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The engine interface (specification 6.1): the seven calls an engine implements, as a protocol, and conform(), which
runs the format's own checks on what an engine returns.

The first two calls are the engine's own work of locating what is missing. The other five are the decisions that the
package asks the engine to make.
"""
import re
from typing import Protocol, runtime_checkable

from . import form


@runtime_checkable
class Engine(Protocol):
    def holes_of(self, answer):
        """A hole set for one answer."""

    def holes_over(self, piece, questions, case=None):
        """A hole set for a piece over questions."""

    def check_value(self, hole, value):
        """{"closes": bool, "clash": hole or None} for a value proposed for a missing fact."""

    def clashes(self, hole, inputs, value):
        """A clash hole or None: whether the thing having this value, in a case with these inputs, clashes."""

    def check_statement(self, hole, statement):
        """{"closes": bool, "clashes": [hole], "why": words} for a missing rule, or a grade 3 definition."""

    def check_repair(self, hole, repair):
        """{"resolved": bool, "clashes": [hole], "changes": [...]} for a repair of a clash."""

    def describe(self):
        """{"name", "version", "internal_patterns": [regular expression], "statement_form": words}."""


CALLS = ("holes_of", "holes_over", "check_value", "clashes", "check_statement", "check_repair", "describe")


def describe_faults(d):
    out = []
    if not isinstance(d, dict):
        return ["The engine's describe() did not return an object."]
    for f in ("name", "version", "internal_patterns", "statement_form"):
        if f not in d:
            out.append("The engine's describe() has no field %s." % f)
    for p in d.get("internal_patterns") or []:
        try:
            re.compile(p)
        except (re.error, TypeError) as e:
            out.append("The engine's internal pattern %r is not a regular expression: %s." % (p, e))
    return out


def conform(engine, fixtures):
    """Run the form's own checks on what an engine returns, for each fixture.

    Each fixture is {"answer": answer} for holes_of, or {"piece": piece, "questions": [...], "case": case or None}
    for holes_over. The checks: every hole and the set validate, under the engine's own internal patterns; the order
    is the order of 1.8; the bytes are the same on a second call; no phrase matches an internal pattern; a set with
    an unfinished search carries a limit notice. Returns {"passed": bool, "faults": [sentence], "sets": count}.
    """
    faults = []
    missing = [c for c in CALLS if not callable(getattr(engine, c, None))]
    if missing:
        return {"passed": False, "faults": ["The engine does not implement %s." % ", ".join(missing)], "sets": 0}
    d = engine.describe()
    faults += describe_faults(d)
    internal = list(d.get("internal_patterns") or []) if isinstance(d, dict) else []
    count = 0
    for i, fx in enumerate(fixtures, 1):
        where = "fixture %d" % i

        def call():
            if "answer" in fx:
                return engine.holes_of(fx["answer"])
            return engine.holes_over(fx["piece"], fx["questions"], fx.get("case"))
        try:
            first, second = call(), call()
        except Exception as e:  # an engine's fault is reported, never raised through
            faults.append("The engine raised on %s: %s: %s." % (where, type(e).__name__, e))
            continue
        count += 1
        for f in form.validate(first, internal):
            faults.append("On %s: %s" % (where, f))
        try:
            same = form.canonical(first) == form.canonical(second)
        except form.FormError as e:
            faults.append("On %s the set cannot be written as canonical bytes: %s" % (where, e))
            continue
        if not same:
            faults.append("On %s the engine gave different bytes on a second call." % where)
        if isinstance(first, dict) and isinstance(first.get("holes"), list):
            keys = [h.get("key") for h in first["holes"] if isinstance(h, dict)]
            if keys != [h.get("key") for h in form.sort_holes([h for h in first["holes"] if isinstance(h, dict)])]:
                faults.append("On %s the holes are not in the order of 1.8." % where)
            unfinished = first.get("complete") is False or any(
                isinstance(w, dict) and w.get("complete") is False for w in first.get("ways") or [])
            if unfinished and not first.get("limits") and not first.get("not_mapped"):
                faults.append("On %s the set reports an unfinished search and carries no limit notice." % where)
    # Deduplicate, keeping the first sentence of each, in order.
    seen, out = set(), []
    for f in faults:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return {"passed": not out, "faults": out, "sets": count}
