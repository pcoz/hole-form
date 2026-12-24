"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The bytes that release 1.7 gave. holes() builds finished holes of the five kinds, with and without time. emit() gives
the sha256 of the canonical bytes, by name, of everything emit_earlier.py emits, of those holes, of sets that hold them,
of their views with and without the present moment, of a result of find.py with time, and of a ledger in time. A ledger
entry and a result of find.py record the name of the release that made them, so as_kept() writes the name of release
1.7 in its place before the bytes are compared.

fixtures/earlier/holes-1.7.jsonl holds the holes in full, one on each line. fixtures/earlier/bytes-1.7.json holds the
digests, and fixtures/earlier/ledger-1.7.jsonl the ledger. test_time_bytes.py compares. Run as a program with the
argument --write, it writes the three files from the package that is imported. The kept files were written so by
release 1.7, and are not to be written again by a later release.
"""
import os
import sys
import tempfile

import support  # noqa: F401  (puts the repository root on the path)
import emit_earlier
import test_time_ledger
import test_time_views
import timeholes as T
from holeform import RELEASE, find, form, views

HOLES = emit_earlier.EARLIER / "holes-1.7.jsonl"
BYTES = emit_earlier.EARLIER / "bytes-1.7.json"
LEDGER = emit_earlier.EARLIER / "ledger-1.7.jsonl"
KEPT_RELEASE = "hole-form-1.7"
D1, D2 = "2027-01-04", "2027-01-08"
T1, T2 = "2027-01-04T09:00:00+02:00", "2027-01-08T17:00:00Z"


def as_kept(b):
    """The bytes b with the name of the present release, as a JSON string, replaced by that of release 1.7."""
    return b.replace(b'"%s"' % RELEASE.encode("ascii"), b'"%s"' % KEPT_RELEASE.encode("ascii"))


def times_for(kind, question):
    """Each time a hole of the kind is given here, by name; None is a hole with no time."""
    row = [T.lapse_row(question)]
    out = {"no time": None,
           "until": T.time(T.wanted(until=D2)),
           "from": T.time(T.wanted(D1)),
           "span lapses": T.time(T.wanted(D1, D2, "lapses", row)),
           "span lapses, nothing settled": T.time(T.wanted(T1, T2, "lapses", [])),
           "lapses, not worked out": T.time(T.wanted(until=T2, at_close="lapses",
                                                     if_unfilled={"not worked out": "no statement says"}))}
    if kind == "missing fact":
        out.update({"true at": T.time(None, {"at": D1}),
                    "true within": T.time(T.wanted(until=D2), {"within": {"from": D1, "until": D2}},
                                          {"amount": "1", "unit": "month"}),
                    "true throughout": T.time(None, {"throughout": {"from": T1, "until": T2}},
                                              {"amount": "6", "unit": "hour"}),
                    "good for": T.time(None, None, {"amount": "30", "unit": "day"})})
    return out


def holes():
    """(name, finished hole) for each hand fixture and a choice, with each time its kind may carry."""
    raws = [(n, support.raw_hole(n)) for n in support.HOLE_FILES] + [("choice", T.choice())]
    for name, raw in raws:
        for t_name, t in times_for(raw["kind"], raw["blocks"][0]["question"]).items():
            yield "%s, %s" % (name, t_name), form.finish(T.with_time(raw, t))


def write_ledger(path):
    """The ledger of the earlier kinds, then a filling in time, an expiry and a lapse."""
    emit_earlier.write_ledger(path)
    ledger, _, _, _ = test_time_ledger.scenario(path)
    ledger.expire("2027-02-04", when=test_time_ledger.LATER)
    ledger.lapse(form.finish(T.choice(t=T.time(T.wanted(until=D2, at_close="lapses", if_unfilled=[T.lapse_row()])))),
                 "2027-01-09", when=test_time_ledger.LATER)
    return ledger


def emit():
    sha = emit_earlier._sha
    out = {"earlier: " + k: v for k, v in emit_earlier.emit().items()}
    for name, h in holes():
        out["hole " + name] = sha(form.canonical(h))
        out["key " + name] = h["key"]
    s = test_time_views.the_set()
    out["set in time"] = sha(form.canonical(s))
    for name, moment in (("without the moment", {}), ("with the moment", {"on": test_time_views.ON})):
        out["readiness " + name] = sha(form.canonical(views.readiness(s, **moment)))
        out["readiness text " + name] = sha(views.readiness_text(s, **moment).encode("utf-8"))
    raws = [T.fact(T.time(T.wanted(until=D2))), T.choice()]
    for r in raws:
        r["case"] = None
    s = test_time_views.make([form.finish(r) for r in raws])
    out["interface"] = sha(form.canonical(views.interface(s)))
    out["interface text"] = sha(views.interface_text(s).encode("utf-8"))
    found = find.facts(test_time_views.send, test_time_views.FACTS, test_time_views.QUESTION, piece="dispatch",
                       time={"the address is checked": T.time(T.wanted(until=D2), {"at": D1},
                                                              {"amount": "2", "unit": "day"})})
    out["find in time"] = sha(as_kept(form.canonical(found)))
    with tempfile.TemporaryDirectory(prefix="hole-form-time-") as tmp:
        path = os.path.join(tmp, "ledger.jsonl")
        write_ledger(path)
        with open(path, "rb") as f:
            out["ledger"] = sha(as_kept(f.read()))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        if RELEASE != KEPT_RELEASE:
            sys.exit("The kept files are those of %s, and the package imported is %s." % (KEPT_RELEASE, RELEASE))
        for p in (HOLES, BYTES, LEDGER):
            if p.exists():
                sys.exit("%s exists. A kept file is not written again." % p.name)
        HOLES.write_bytes(b"".join(form.canonical(h) + b"\n" for _, h in holes()))
        write_ledger(str(LEDGER))
        BYTES.write_bytes(form.canonical(emit()) + b"\n")
