"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Run in a fresh process under each hash seed by test_canonical_bytes.py. Builds the hand-written hole sets and a set of
generated holes through the package and writes the canonical bytes of each, as hex, one per line, to standard output.
"""
import sys

import support  # puts the repository root on the path
import builder
from holeform import form, views


def emit():
    out = []
    for name in support.SET_FILES:
        out.append(form.canonical(support.build_set(name, form)))
    for seed in (11, 12, 13):
        b = builder.Builder(seed)
        qs = builder.QUESTIONS[:5]
        holes = [form.finish(h) for h in b.holes(25, qs)]
        s = form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                          not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
        out.append(form.canonical(s))
        nocase = [form.finish(h) for h in builder.Builder(seed).holes(12, qs, case=None)]
        s2 = form.make_set(of={"questions": qs}, holes=nocase, ways=builder.ways_for(nocase, qs), limits=[],
                           not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
        out.append(form.canonical(views.interface(s2)))
        out.append(form.canonical(views.readiness(s2)))
    return out


if __name__ == "__main__":
    for b in emit():
        sys.stdout.write(b.hex() + "\n")
