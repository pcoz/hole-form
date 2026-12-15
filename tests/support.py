"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Shared helpers of the tests: where the fixtures are, how a fixture file is read, and how the hand-written hole sets,
which name holes by fixture file, are turned into hole sets through the package.

Each fixture file is an object holding the copyright heading (JSON has no comments) beside its content: "hole"
(a hole as an engine gives it, before finish() adds key and said), "limit" (a limit notice) or "set" (a hole set
whose holes, limits and ways name fixture files). A planted malformed hole adds "plant" (what is wrong) and "fault"
(a word the refusal must contain).
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HOLE_FILES = sorted(p.name for p in FIXTURES.glob("*.json")
                    if not p.name.startswith(("set-", "limit-")))
LIMIT_FILES = sorted(p.name for p in FIXTURES.glob("limit-*.json"))
SET_FILES = sorted(p.name for p in FIXTURES.glob("set-*.json"))
MALFORMED_FILES = sorted(p.name for p in (FIXTURES / "malformed").glob("*.json"))

# The patterns a stand-in engine registers as its internal identifiers (specification 1.7).
INTERNAL = [r"\bh[0-9a-f]{8}\b", r"\bmem#[0-9]+\b", r"\bslot:[A-Z]{3}[0-9]+\b"]


def read(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def raw_hole(name):
    return read(FIXTURES / name)["hole"]


def raw_limit(name):
    return read(FIXTURES / name)["limit"]


def malformed(name):
    return read(FIXTURES / "malformed" / name)


def build_set(name, form):
    """Finish each named hole through the package and make the set, turning fixture names into keys."""
    spec = read(FIXTURES / name)["set"]
    finished = {n: form.finish(raw_hole(n)) for n in spec["holes"]}
    ways = [{"question": w["question"],
             "ways": [[finished[n]["key"] for n in way] for way in w["ways"]],
             "complete": w["complete"]} for w in spec["ways"]]
    return form.make_set(of=spec["of"], holes=[finished[n] for n in spec["holes"]], ways=ways,
                         limits=[raw_limit(n) for n in spec["limits"]], not_mapped=spec["not_mapped"],
                         complete=spec["complete"], engine=spec["engine"])


def python_env(**extra):
    env = dict(os.environ)
    env.pop("HOLE_FORM_HOME", None)
    env.update(extra)
    return env
