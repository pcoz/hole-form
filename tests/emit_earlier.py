"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The bytes of holes without time, as release 1.6.1 made them. emit() builds every hand fixture, the hand-written sets,
generated holes and sets of the four earlier kinds, their views, a ledger written through the desk, and the results of
find.py, and gives the sha256 of the canonical bytes of each by name. A ledger entry and a result of find.py record the
name of the release that made them. That name differs from release to release, so as_earlier() writes the name of
release 1.6.1 in its place before the bytes are compared. The file fixtures/earlier/bytes-1.6.1.json holds
what release 1.6.1 gave, and fixtures/earlier/ledger-1.6.1.jsonl is the ledger it wrote. test_earlier_bytes.py compares.

Run as a program with the argument --write, it writes both files from the package that is imported. The kept files
were written so by release 1.6.1, and are not to be written again by a later release.
"""
import hashlib
import os
import sys
import tempfile

import support  # noqa: F401  (puts the repository root on the path)
import builder
import emit_find
import planted
import standin
from holeform import RELEASE, fill, form, record, views

EARLIER = support.FIXTURES / "earlier"
BYTES = EARLIER / "bytes-1.6.1.json"
LEDGER = EARLIER / "ledger-1.6.1.jsonl"
ENGINE = {"name": "stand-in", "version": "1"}
EARLIER_RELEASE = "hole-form-1.6.1"

OWNER = {"role": "owner", "name": "Dana Levi"}
HOLDER = {"role": "holder of the case", "name": "Noa Levi"}
PERSON_OWNER = {"role": "owner", "what": "person", "name": "Dana Levi", "version": None}
PERSON_HOLDER = {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}
PERSON_DEV = {"role": "developer", "what": "person", "name": "Omer Tal", "version": None}
MODEL = {"role": "proposer", "what": "model", "name": "a language model", "version": "m-1 2026-12-01"}


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def as_earlier(b):
    """The bytes b with the name of the present release, as a JSON string, replaced by that of release 1.6.1."""
    return b.replace(b'"%s"' % RELEASE.encode("ascii"), b'"%s"' % EARLIER_RELEASE.encode("ascii"))


def _hole(name):
    return form.finish(support.raw_hole(name))


def _p(hole, returns, content, by):
    return {"form": "proposal/1", "for": hole["key"], "returns": returns, "content": content, "by": by, "cost": None}


def write_ledger(path):
    """Fillings of every earlier kind taken through the desk, in a fixed order with fixed times."""
    ledger = record.Ledger(path)
    desk = fill.Desk(standin.CountingEngine(), ledger, time_limit=5.0, isolate=False)
    fact = _hole("fact-kitchen-condition.json")
    rule = _hole("rule-early-departure.json")
    choice = _hole("rule-choice-fair-wear.json")
    grade2 = _hole("computation-two-years.json")
    clash = _hole("clash-within-piece.json")
    amount = _hole("fact-unpaid-rent.json")
    t = ["2026-12-14T10:%02d:00Z" % m for m in range(60)]
    desk.offer(_p(fact, "value", {"value": "damaged", "source": "the check-out report"}, PERSON_HOLDER), fact,
               [fact["key"]], t[0])
    life = desk.offer(_p(rule, "statement", "When the tenant left early and a new tenant took the flat at once, the "
                                            "deposit is returned in full.", PERSON_OWNER), rule, [rule["key"]], t[1])
    life.confirm(OWNER, t[2])
    life.use(t[3])
    life.withdraw(OWNER, t[4])
    desk.offer(_p(choice, "choice", "worn carpet is fair wear", MODEL), choice, [choice["key"]], t[5])
    desk.offer(_p(choice, "choice", "a reading nobody wrote", MODEL), choice, [choice["key"]], t[6])
    desk.offer(_p(grade2, "function", {"callable": planted.right, "name": "two years", "version": "1"}, PERSON_DEV),
               grade2, [grade2["key"]], t[7])
    desk.offer(_p(clash, "repair", 0, MODEL), clash, [clash["key"]], t[8])
    desk.offer(_p(amount, "value", {"value": "1,250.00", "source": "the rent account"}, PERSON_HOLDER), amount,
               [amount["key"]], t[9])
    desk.offer(_p(amount, "value", {"value": "about a thousand"}, PERSON_HOLDER), amount, [amount["key"]], t[10])
    desk.offer(_p(fact, "cannot tell", "the kitchen was not seen", PERSON_HOLDER), fact, [fact["key"]], t[11])
    return ledger


def emit():
    out = {}
    for name in support.HOLE_FILES:
        h = _hole(name)
        out["hole " + name] = _sha(form.canonical(h))
        out["key " + name] = h["key"]
    for name in support.SET_FILES:
        s = support.build_set(name, form)
        out["set " + name] = _sha(form.canonical(s))
        out["readiness " + name] = _sha(form.canonical(views.readiness(s)))
        out["readiness text " + name] = _sha(views.readiness_text(s).encode("utf-8"))
    for seed in range(1, 21):
        qs = builder.QUESTIONS[:5]
        holes = [form.finish(h) for h in builder.Builder(seed).holes(30, qs)]
        out["generated holes %d" % seed] = _sha(b"\n".join(form.canonical(h) for h in holes))
        s = form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                          not_mapped=[], complete=True, engine=ENGINE)
        out["generated set %d" % seed] = _sha(form.canonical(s))
        out["generated readiness %d" % seed] = _sha(form.canonical(views.readiness(s)))
        out["generated readiness text %d" % seed] = _sha(views.readiness_text(s).encode("utf-8"))
        nocase = [form.finish(h) for h in builder.Builder(seed).holes(12, qs, case=None)]
        s2 = form.make_set(of={"questions": qs}, holes=nocase, ways=builder.ways_for(nocase, qs), limits=[],
                           not_mapped=[], complete=True, engine=ENGINE)
        out["generated interface %d" % seed] = _sha(form.canonical(views.interface(s2)))
        out["generated interface text %d" % seed] = _sha(views.interface_text(s2).encode("utf-8"))
    with tempfile.TemporaryDirectory(prefix="hole-form-earlier-") as tmp:
        path = os.path.join(tmp, "ledger.jsonl")
        write_ledger(path)
        with open(path, "rb") as f:
            out["ledger"] = _sha(as_earlier(f.read()))
    out["find"] = _sha(as_earlier(b"\n".join(emit_find.emit())))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        EARLIER.mkdir(exist_ok=True)
        if LEDGER.exists():
            LEDGER.unlink()
        write_ledger(str(LEDGER))
        BYTES.write_bytes(form.canonical(emit()) + b"\n")
