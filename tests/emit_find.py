"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Run in a fresh process under each hash seed by test_find_bytes.py. Builds results of find.py (missing facts by both
methods, with several questions, under limits, clashes, and the sets of a wrapped engine) and writes the canonical
bytes of each, as hex, one per line, to standard output.
"""
import sys

import support  # noqa: F401  (puts the repository root on the path)
import ruletables
import test_clashes
import test_wrap
from holeform import find, form


def emit():
    out = []
    for i in range(40):
        t = ruletables.Table(24000 + i, questions=1 + i % 2)
        for method in ("size", "proofs"):
            out.append(form.canonical(find.facts(t.decide(), t.facts, t.questions, t.known, method=method,
                                                 piece="parcel-dispatch")))
        out.append(form.canonical(find.facts(t.decide(), t.facts, t.questions, t.known, limit=7,
                                             piece="parcel-dispatch")))
        if len(t.questions) == 1:
            r = find.ways(t.decide(), t.facts, t.questions[0], t.known, method="proofs")
            out.append(form.canonical({"ways": r["ways"], "complete": r["complete"], "calls": r["calls"]}))
    for i in range(40):
        g = test_clashes.Generated(24500 + i)
        out.append(form.canonical(find.clashes(g.consistent, g.statements, piece="leave-rules")))
        out.append(form.canonical(find.clashes(g.consistent, g.statements, limit=4, piece="leave-rules")))
    e = test_wrap.made()
    out.append(form.canonical(e.holes_over("tenancy-deposit", e.questions)))
    out.append(form.canonical(e.holes_over("tenancy-deposit", [test_wrap.KEEP],
                                           {"name": "Flat 4", "facts": {"the rent was paid in full": "so"}})))
    return out


if __name__ == "__main__":
    for b in emit():
        sys.stdout.write(b.hex() + "\n")
