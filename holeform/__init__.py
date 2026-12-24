"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

hole-form: a standard format in which a reasoning engine reports what it is missing.

A hole is a report of something the engine needs and does not have, written in enough detail that a person or another
program can supply it. This package defines five kinds of hole, the hole set with its ways, and the limit notice. It
also holds proposals and fillings with their checks, the harness that runs a proposed function against a hole's
cases, the ledger of fillings, the views built from holes, and the fixed sentences. The engine finds the holes and
makes every decision about whether a filling closes a hole or clashes (see engine.py).

The package can also find holes for a program that answers a question from a set of facts. It calls the program's
decision function with different facts filled in (find.py), using general searches over sets (search.py). It makes
test cases around thresholds (cases.py), turns a decision function into an engine (wrap.py), and has a command line
(__main__.py). A hole found by calling a function is as reliable as that function.

The search can check whether an answer is stable, can treat an answer as settled only when it is stable, carries with
each hole the cases that show it, and records its method and calls in the hole set.

It finds where a decision function changes its answer along an amount, by halving between starting amounts, also for
an amount worked out from several inputs. An amount may be declared by a range and a step, and the search then finds
its values in each state it visits. A map of the boundaries gives cases that can be stored and run again, and two
functions can be compared on them (cases.py).

The smallest sets with a property that is not kept under adding can be looked for among the sets that contain one of
the sets a caller supplies (search.py), and the ways of a decision function whose settled answers can change back are
found by the method "bound" (find.py).

A hole may carry the span in which a filling is wanted, the time the fact asked for is true of and how long an answer
stays good (times.py). A choice between courses in a case is a kind of hole of its own, addressed to the decider.

A hole of any kind may say what stands while it is open, who keeps it so, and whether a stated rule, a general rule or
bare fact is its ground.

Standard library only.
"""

RELEASE = "hole-form-1.8"

# The two limitations, printed with every view and every acceptance (specification 0 and 5.4).
LIMITS = (
    "Holes depend on what was written and what was asked. An engine can report a hole only for something its rules "
    "mention or a question touches. If a rule was never written about a subject that nobody raised, there is no hole "
    "for it.",
    "A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has not "
    "been closed. A named person has to confirm that a rule says what its owner meant.",
)

from .engine import conform  # noqa: E402  (LIMITS and RELEASE are defined first; the modules read them)

__all__ = ["RELEASE", "LIMITS", "conform"]
