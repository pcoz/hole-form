"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The results of find.facts and find.ways on the generated functions of ruletables.py, reduced to what
test_regression.py compares with the stored results in fixtures/regression/results.json: the missing facts with their
each_value rows, the missing rules, and the ways. The reduction leaves out the sentences, the cases that show each
hole (shown_by), the record of the search (search), and the version of the engine, which is the name of the release.

Run as a program, it writes the results in the form of the stored file to standard output.
"""
import hashlib
import json
import sys

import support  # noqa: F401  (puts the repository root on the path)
import ruletables
from holeform import find, form

SEEDS = list(range(15000, 15300))
TWO_QUESTIONS = list(range(15500, 15560))
ADDED_HOLE_FIELDS = ("said", "shown_by")
ADDED_SET_FIELDS = ("search",)


def reduced(hole_set):
    """The set without its sentences, its cases shown, the record of its search and the engine's version."""
    s = {k: v for k, v in hole_set.items() if k not in ADDED_SET_FIELDS}
    s["engine"] = {"name": hole_set["engine"]["name"]}
    s["holes"] = [{k: v for k, v in h.items() if k not in ADDED_HOLE_FIELDS} for h in hole_set["holes"]]
    return s


def digest(obj):
    return hashlib.sha256(form.canonical(obj)).hexdigest()


def emit():
    out = {"sets": {}, "ways": {}}
    for seed in SEEDS:
        t = ruletables.Table(seed)
        q = t.questions[0]
        for method in ("size", "proofs"):
            s = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch", method=method)
            out["sets"]["%d %s" % (seed, method)] = digest(reduced(s))
            r = find.ways(t.decide(), t.facts, q, t.known, method=method)
            out["ways"]["%d %s" % (seed, method)] = {"ways": r["ways"], "complete": r["complete"],
                                                     "method": r["method"]}
    for seed in TWO_QUESTIONS:
        t = ruletables.Table(seed, questions=2)
        s = find.facts(t.decide(), t.facts, t.questions, t.known, piece="parcel-dispatch")
        out["sets"]["%d two questions" % seed] = digest(reduced(s))
    return out


if __name__ == "__main__":
    data = {"copyright": "Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.",
            "about": "Expected results of find.facts and find.ways, reduced as tests/regression_results.py "
                     "reduces them."}
    data.update(emit())
    sys.stdout.write(json.dumps(data, indent=1, sort_keys=True) + "\n")
