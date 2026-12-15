"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The harness (specification 3): runs a proposed function for a grade 2 missing computation against the hole's cases and
checks. It is the only part of the package that executes anything supplied from outside.

A function is called with one argument: a read-only mapping from each input's thing to its value (every value a
string). It returns {"value": one of the hole's returns, "grounds": [the input things it used]} or
{"cannot tell": [what is missing]}. Anything else is outside the contract and counts as cannot tell.

Every call is guarded. Where the function can be sent to another process, it runs in one worker process for the
whole run, and a call that passes the time limit ends that process. Where it cannot be sent, a watching thread
abandons a call that passes the time limit. In both cases a function that passed the time limit is not called again
in that run. The harness tests whether a function meets the contract. The function runs with the same rights as the
program that calls it, so it should be code that a named developer has written or reviewed.
"""
import collections.abc
import hashlib
import inspect
import multiprocessing
import pickle
import threading
from decimal import Decimal, InvalidOperation

from . import form, words

STARTUP_SECONDS = 120
UNDECLARED = "an input that is not declared"


class HarnessError(ValueError):
    pass


# --- the guarded call -----------------------------------------------------------------------------------------

class _Recorder(collections.abc.Mapping):
    """A read-only mapping that notes every key read, so that reading an undeclared input can be seen."""

    def __init__(self, data):
        self._d = dict(data)
        self.read = []

    def _note(self, k):
        if k not in self.read:
            self.read.append(k)

    def __getitem__(self, k):
        self._note(k)
        return self._d[k]

    def __iter__(self):
        for k in list(self._d):
            self._note(k)
            yield k

    def __len__(self):
        return len(self._d)

    def __contains__(self, k):
        self._note(k)
        return k in self._d

    def get(self, k, default=None):
        self._note(k)
        return self._d.get(k, default)


def _invoke(fn, msg):
    tag, arg = msg
    rec = _Recorder(arg) if tag == "inputs" else None
    try:
        value = fn(rec if rec is not None else arg)
        return "returned", value, list(rec.read) if rec is not None else []
    except BaseException as e:  # a filler's fault becomes cannot tell, never a value
        return "raised", "%s: %s" % (type(e).__name__, e), list(rec.read) if rec is not None else []


def _serve(conn):
    try:
        fn = pickle.loads(conn.recv_bytes())
    except BaseException as e:
        conn.send(("broken", "%s: %s" % (type(e).__name__, e)))
        return
    conn.send(("ready",))
    while True:
        try:
            msg = conn.recv()
        except (EOFError, OSError):
            return
        if msg is None:
            return
        out = _invoke(fn, msg)
        try:
            conn.send(out)
        except Exception as e:
            conn.send(("raised", "the return could not be sent back: %s" % e, out[2]))


class Runner:
    """Calls one callable many times under a time limit, in a worker process where it can be sent, else a thread."""

    def __init__(self, fn, time_limit, isolate=True):
        self.fn = fn
        self.limit = time_limit
        self.barred = None
        self.proc = self.conn = None
        self.how = "thread"
        if isolate:
            try:
                blob = pickle.dumps(fn)
            except Exception:
                blob = None
            if blob is not None:
                self._start(blob)

    def _start(self, blob):
        ctx = multiprocessing.get_context("spawn")
        parent, child = ctx.Pipe()
        proc = ctx.Process(target=_serve, args=(child,), daemon=True)
        try:
            proc.start()
        except Exception:
            return
        child.close()
        try:
            parent.send_bytes(blob)
            if parent.poll(STARTUP_SECONDS):
                msg = parent.recv()
                if msg[0] == "ready":
                    self.proc, self.conn, self.how = proc, parent, "process"
                    return
        except (EOFError, OSError):
            pass
        proc.terminate()
        proc.join(5)
        parent.close()

    def _bar(self, why):
        self.barred = why

    def call(self, arg, record=False):
        """(status, value, read): status is "returned", "raised", "timed out" or "barred"."""
        if self.barred:
            return "barred", self.barred, []
        msg = ("inputs" if record else "plain", arg)
        limit_words = "the time limit of %s seconds passed" % format(self.limit, "g")
        if self.how == "process":
            try:
                self.conn.send(msg)
                if self.conn.poll(self.limit):
                    return self.conn.recv()
            except (EOFError, OSError, pickle.PicklingError) as e:
                self._bar("the worker process failed: %s" % e)
                self._end()
                return "raised", self.barred, []
            self._bar("%s on an earlier call, so the function is not called again in this run" % limit_words)
            self._end()
            return "timed out", limit_words, []
        box = []
        t = threading.Thread(target=lambda: box.append(_invoke(self.fn, msg)), daemon=True)
        t.start()
        t.join(self.limit)
        if t.is_alive() or not box:
            self._bar("%s on an earlier call, so the function is not called again in this run" % limit_words)
            return "timed out", limit_words, []
        return box[0]

    def _end(self):
        if self.proc is not None:
            self.proc.terminate()
            self.proc.join(5)
            self.conn.close()
            self.proc = self.conn = None

    def close(self):
        if self.proc is not None:
            try:
                self.conn.send(None)
            except (OSError, EOFError):
                pass
            self.proc.join(5)
            self._end()


def guarded(fn, arg, time_limit, isolate=True):
    """One guarded call: (status, value). Used for proposers as for functions."""
    r = Runner(fn, time_limit, isolate)
    try:
        status, value, _ = r.call(arg)
        return status, value
    finally:
        r.close()


# --- the contract ---------------------------------------------------------------------------------------------

def read_return(ret, returns, declared, given):
    """("value", value, grounds) or ("cannot tell", what is missing) or ("outside", reason)."""
    faults = []
    form._json_faults(ret, "", faults)
    if faults:
        return "outside", "the return holds a float or something that is not JSON"
    if not isinstance(ret, dict):
        return "outside", "the return is not an object"
    if set(ret) == {"value", "grounds"}:
        v, g = ret["value"], ret["grounds"]
        if v not in returns:
            return "outside", "the value %s is not one of the returns" % words.q(str(v))
        if not (isinstance(g, list) and g and all(isinstance(x, str) for x in g) and len(set(g)) == len(g)):
            return "outside", "the grounds are not a list of the inputs used"
        stray = [x for x in g if x not in declared]
        if stray:
            return "outside", "the grounds name %s, which is not a declared input" % words.q(stray[0])
        absent = [x for x in g if x not in given]
        if absent:
            return "outside", "the grounds name %s, which was not given" % words.q(absent[0])
        return "value", v, list(g)
    if set(ret) == {"cannot tell"}:
        m = ret["cannot tell"]
        if isinstance(m, list) and m and all(isinstance(x, str) and x.strip() for x in m):
            return "cannot tell", list(m)
        return "outside", "cannot tell is given without naming what is missing"
    return "outside", "the return has fields outside the contract"


def _norm(status, value, returns, declared, given):
    """The return as the report keeps it: the return within the contract, else cannot tell with the reason."""
    if status != "returned":
        reason = {"raised": "the function raised %s" % value, "timed out": value,
                  "barred": value}.get(status, str(value))
        return {"cannot tell": reason}, None
    r = read_return(value, returns, declared, given)
    if r[0] == "value":
        return {"value": r[1], "grounds": r[2]}, r[1]
    if r[0] == "cannot tell":
        return {"cannot tell": r[1]}, None
    return {"cannot tell": "outside the contract: %s" % r[1]}, None


def amount(text):
    """An exact decimal numeral, with optional thousands commas, or None where the notation is not one."""
    if not isinstance(text, str):
        return None
    t = text.strip().replace(",", "")
    try:
        d = Decimal(t)
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def _side(v, comparison, a):
    return {"at least": v >= a, "more than": v > a, "at most": v <= a, "less than": v < a}[comparison]


def source_fingerprint(fn):
    for obj in (fn, type(fn)):
        try:
            src = inspect.getsource(obj)
        except (TypeError, OSError):
            continue
        return "sha256:" + hashlib.sha256(src.encode("utf-8")).hexdigest()
    return None


# --- the run --------------------------------------------------------------------------------------------------

def run(hole, content, engine, time_limit=5, run_unexpected=True, isolate=True):
    """Run a proposed function against a grade 2 hole's cases and checks; return the harness report (specification 3.2).

    content: {"callable", "name", "version"} and optionally "fingerprint". engine supplies clashes(hole, inputs,
    value). run_unexpected is the engine's word on whether a case with no expected value is run.
    """
    if hole.get("kind") != "missing computation" or hole.get("grade") != 2:
        raise HarnessError("The harness runs a function for a grade 2 missing computation only.")
    fn = content.get("callable")
    fp = source_fingerprint(fn) if callable(fn) else None
    function = {"name": content.get("name"), "version": content.get("version"), "fingerprint": fp}
    report = {"form": "harness/1", "hole": hole["key"], "function": function, "passed": False, "cases": [],
              "checks": [], "first_failure": None, "clashes": []}
    if not callable(fn):
        report["first_failure"] = {"case": None, "said": "What was offered is not a function that can be called."}
        return report
    if content.get("fingerprint") is not None and fp is not None and content["fingerprint"] != fp:
        report["first_failure"] = {"case": None, "said": "The fingerprint given for the function does not match "
                                                         "the fingerprint of its source."}
        return report
    if not isinstance(hole["cases"], list) or not isinstance(hole["inputs"], list):
        report["first_failure"] = {"case": None, "said": "The hole's cases or inputs are not worked out, so there "
                                                         "is nothing to run the function against."}
        return report
    returns = hole["returns"]
    declared = [x["thing"] for x in hole["inputs"]]
    cases = [c for c in hole["cases"] if run_unexpected or c["expected"] is not None]
    runner = Runner(fn, time_limit, isolate)
    failures = []
    try:
        first = {}
        reads = {}
        for c in cases:
            status, value, read = runner.call(dict(c["inputs"]), record=True)
            kept, v = _norm(status, value, returns, declared, c["inputs"])
            first[c["name"]] = (kept, v)
            reads[c["name"]] = read
            result, said = "passed", None
            if c["expected"] is None:
                result = "no expected value" if v is not None else "no expected value; cannot tell"
            elif v is None:
                result = "failed: cannot tell where the piece fixes %s" % words.q(c["expected"])
                said = "At the case %s, the function gave no value (%s) where the piece fixes %s." % (
                    words.q(c["name"]), kept["cannot tell"] if isinstance(kept["cannot tell"], str)
                    else "cannot tell, naming %s" % words.join([words.q(x) for x in kept["cannot tell"]]),
                    words.q(c["expected"]))
            elif v != c["expected"]:
                result = "failed: returned %s where the piece fixes %s" % (words.q(v), words.q(c["expected"]))
                said = "At the case %s, the function returned %s where the piece fixes %s." % (
                    words.q(c["name"]), words.q(v), words.q(c["expected"]))
            if v is not None:
                clash = engine.clashes(hole, dict(c["inputs"]), v)
                if clash is not None:
                    report["clashes"].append(clash)
                    if said is None:
                        result = "failed: the value clashes"
                        said = "At the case %s, the value %s clashes with what is held." % (words.q(c["name"]),
                                                                                           words.q(v))
                    first[c["name"]] = (kept, v, "clash")
            report["cases"].append({"name": c["name"], "returned": kept, "expected": c["expected"],
                                    "result": result})
            if said:
                failures.append({"case": c["name"], "said": said})
        named = [x["check"] for x in hole["checks"]]
        for check in form.CHECKS:
            if check not in named:
                continue
            at, detail = _run_check(check, runner, hole, cases, first, reads, returns, declared)
            if at is None and detail is None:
                report["checks"].append({"check": check, "result": "passed", "at": None})
            elif at is None:
                report["checks"].append({"check": check, "result": "not run", "at": None, "why": detail})
            else:
                report["checks"].append({"check": check, "result": "failed", "at": at})
                failures.append({"case": at, "said": "The check %s failed at the case %s: %s." % (
                    words.q(check), words.q(at), detail)})
    finally:
        runner.close()
    report["passed"] = not failures
    report["first_failure"] = failures[0] if failures else None
    return report


def _run_check(check, runner, hole, cases, first, reads, returns, declared):
    """(None, None) for a pass; (None, why) where the check could not run; (case name, detail) for a failure."""
    if check == "same again":
        for c in cases:
            status, value, _ = runner.call(dict(c["inputs"]), record=True)
            kept, _v = _norm(status, value, returns, declared, c["inputs"])
            if form.canonical(kept) != form.canonical(first[c["name"]][0]):
                return c["name"], "called again, it returned something different"
        return None, None
    if check == "inputs only":
        for c in cases:
            stray = [k for k in reads[c["name"]] if k not in declared]
            if stray:
                return c["name"], "it read %s, which is not a declared input" % words.q(str(stray[0]))
            extra = dict(c["inputs"])
            undeclared = [k for k in extra if k not in declared]
            for k in undeclared:
                extra.pop(k)
            if undeclared:
                status, value, _ = runner.call(extra, record=True)
                kept, _v = _norm(status, value, returns, declared, extra)
                if form.canonical(kept) != form.canonical(first[c["name"]][0]):
                    return c["name"], "with the undeclared inputs removed it returned something different"
            planted = dict(c["inputs"])
            planted[UNDECLARED] = "a planted value"
            status, value, _ = runner.call(planted, record=True)
            kept, _v = _norm(status, value, returns, declared, planted)
            if form.canonical(kept) != form.canonical(first[c["name"]][0]):
                return c["name"], "an input that is not declared changed what it returned"
        return None, None
    if check == "missing input":
        for c in cases:
            for thing in declared:
                if thing not in c["inputs"]:
                    continue
                less = {k: v for k, v in c["inputs"].items() if k != thing}
                status, value, _ = runner.call(less, record=True)
                kept, v = _norm(status, value, returns, declared, less)
                named = kept.get("cannot tell")
                if v is not None:
                    return c["name"], "with %s withheld it returned a value" % words.q(thing)
                if not (isinstance(named, list) and thing in named):
                    return c["name"], "with %s withheld it did not return cannot tell naming it" % words.q(thing)
        return None, None
    if check == "threshold side":
        checked = 0
        for t in hole["thresholds"] if isinstance(hole["thresholds"], list) else []:
            a = amount(t["amount"])
            if a is None:
                continue
            groups = _groups(cases, t["input"])
            for others in groups:
                rows = [(amount(c["inputs"][t["input"]]), c) for c in groups[others] if c["expected"] is not None]
                rows = [(v, c) for v, c in rows if v is not None]
                below = [r for r in rows if r[0] < a]
                over = [r for r in rows if r[0] > a]
                near = ([max(below, key=lambda r: r[0])] if below else []) + [r for r in rows if r[0] == a] + \
                       ([min(over, key=lambda r: r[0])] if over else [])
                for v, c in sorted(near, key=lambda r: cases.index(r[1])):
                    checked += 1
                    got = first[c["name"]][1]
                    if got != c["expected"]:
                        side = "on the side where %s is %s %s" % (words.q(t["input"]), t["comparison"],
                                                                   t["amount"]) \
                            if _side(v, t["comparison"], a) else "on the other side of %s %s %s" % (
                                words.q(t["input"]), t["comparison"], t["amount"])
                        return c["name"], "the case lies %s and the function did not return %s" % (
                            side, words.q(c["expected"]))
        return (None, None) if checked else (None, "no case with an expected value lies at a threshold")
    if check == "one change":
        compared = 0
        for thing in declared:
            ts = [(amount(t["amount"]), t["comparison"]) for t in hole["thresholds"]
                  if isinstance(hole["thresholds"], list) and t["input"] == thing and amount(t["amount"]) is not None]
            groups = _groups(cases, thing)
            for others in groups:
                rows = [(amount(c["inputs"][thing]), c) for c in groups[others]]
                rows = sorted([r for r in rows if r[0] is not None], key=lambda r: (r[0], cases.index(r[1])))
                for (v1, c1), (v2, c2) in zip(rows, rows[1:]):
                    a1, a2 = first[c1["name"]][1], first[c2["name"]][1]
                    if a1 is None or a2 is None:
                        continue
                    compared += 1
                    crossed = any(_side(v1, cmp, a) != _side(v2, cmp, a) for a, cmp in ts)
                    if a1 != a2 and not crossed:
                        return c2["name"], "the value changed between %s and %s of %s where no declared threshold " \
                                           "lies" % (c1["inputs"][thing], c2["inputs"][thing], words.q(thing))
        return (None, None) if compared else (None, "no two cases differ in one amount alone")
    if check == "no clash":
        for c in cases:
            if len(first[c["name"]]) > 2:
                return c["name"], "the value returned clashes with what is held"
        return None, None
    raise HarnessError("The check %r is not one of the six." % check)


def _groups(cases, thing):
    """Cases that hold the thing, grouped by the values of every other input (by canonical bytes, in case order)."""
    out = {}
    for c in cases:
        if thing in c["inputs"]:
            others = form.canonical({k: v for k, v in c["inputs"].items() if k != thing})
            out.setdefault(others, []).append(c)
    return out


# --- after it passes (specification 3.3) -----------------------------------------------------------------------------

def fact_hole_for(hole):
    """The missing fact a registered function leaves when it gives no value on a live case."""
    raw = {k: hole[k] for k in ("form", "about", "in", "case", "blocks", "owner", "position")}
    raw.update({"kind": "missing fact", "for_whom": "holder of the case", "thing": hole["thing"],
                "takes": "so or not so" if hole["returns"] == form.SO_OR_NOT_SO else "one of",
                "values": list(hole["returns"]), "unit": None, "needed_by": hole["needed_by"],
                "each_value": {"not worked out": "the registered function gave no value on a live case"},
                "may_be_unknown": True, "standing_wanted": ["source", "firmness"]})
    return form.finish(raw)


class Registered:
    """A function that passed the harness and was registered by a named developer: it supplies facts through the
    guarded call. A live case on which it gives no value yields cannot tell and a missing fact hole for the thing."""

    def __init__(self, hole, content, registered_by, time_limit=5, isolate=True):
        if not (isinstance(registered_by, dict) and registered_by.get("role") == "developer"
                and isinstance(registered_by.get("name"), str) and registered_by["name"].strip()):
            raise HarnessError("A function is registered by a named developer.")
        self.hole = hole
        self.name, self.version = content["name"], content["version"]
        self.runner = Runner(content["callable"], time_limit, isolate)
        self.declared = [x["thing"] for x in hole["inputs"]]
        self.events = []

    def supply(self, inputs):
        status, value, _ = self.runner.call(dict(inputs), record=True)
        kept, v = _norm(status, value, self.hole["returns"], self.declared, inputs)
        if v is None:
            self.events.append({"inputs": dict(inputs), "returned": kept})
            return {"cannot tell": kept["cannot tell"], "hole": fact_hole_for(self.hole)}
        return {"value": v, "grounds": [{"computed by": {"name": self.name, "version": self.version},
                                         "inputs used": {g: inputs[g] for g in kept["grounds"]}}]}

    def close(self):
        self.runner.close()
