"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The format (specification 1). This module defines the five kinds of hole, the hole set with its ways, and the limit
notice. It validates them, writes their canonical bytes, computes the key and sorts holes into their order.

The field tables below are the one source of the form. Validation, the key, the order and the JSON Schema file
(schema/hole-1.schema.json, made by json_schema()) are all read from them.

Every value is JSON and none is a float. An exact number is a string in the notation of the piece. The bytes this
module emits do not depend on the order of a set or of a dict. canonical() sorts every object's keys. Every list is
either in an order the package sets (holes, ways, needed_by, members, checks) or in the engine's order, which the
package checks where it can (blocks against the questions of the set).
"""
import copy
import hashlib
import json
import re

from . import times, words

HOLE = "hole/1"
HOLE_SET = "hole-set/1"
LIMIT = "limit/1"
NOT_WORKED_OUT = "not worked out"

KINDS = ("clash", "missing rule", "choice", "missing computation", "missing fact")    # the order of 1.8, rule 1
ADDRESSEES = ("owner", "holder of the case", "developer")
# The four parties a hole can be addressed to. The decider has the say over a choice in a case (specification 1.9);
# only a choice is addressed to the decider, and only a choice has a paragraph for the decider in said.
PARTIES = ADDRESSEES + ("decider",)
STANDS = ("open", "refused", "leaning", "supposed")
TAKES = ("so or not so", "one of", "an amount")
SO_OR_NOT_SO = ["so", "not so"]
STANDING = ("source", "firmness")
WHERE = ("within a piece", "across pieces", "in the case", "between the case and the piece", "among reports",
         "under a supposition")
MEMBER_WHAT = ("statement", "particular", "report", "supposition")
REPAIRS = ("hold normally", "make an exception of", "withdraw")
CHECKS = ("same again", "inputs only", "missing input", "threshold side", "one change", "no clash")
COMPARISONS = ("at least", "more than", "at most", "less than")
GRADES = (1, 2, 3)
CANNOT_TELL = "cannot tell"

# The contract of every missing computation, fixed by the package and the same for every hole (specification 1.3).
CONTRACT = {
    "returns": "one of the hole's returns, with grounds naming the inputs it used",
    "or": "cannot tell, naming what is missing",
    "never": "a guess",
}

# --- the field tables -------------------------------------------------------------------------------------------

COMMON = ("form", "kind", "about", "in", "case", "blocks", "for_whom", "owner", "position")
COMPUTED = ("key", "said")
KIND_FIELDS = {
    "missing fact": ("thing", "takes", "values", "unit", "needed_by", "each_value", "may_be_unknown",
                     "standing_wanted"),
    "missing computation": ("thing", "grade", "returns", "inputs", "definition", "contract", "thresholds", "cases",
                            "checks", "needed_by"),
    "missing rule": ("target", "unsettled", "examples", "form_wanted", "choice", "needed_by"),
    "clash": ("members", "where", "repairs", "also"),
    "choice": ("matter", "between", "allowed_by", "decider"),
}
# The fields of each kind that may take {"not worked out": reason} in place of a value (specification 1.1). Identity
# fields, structural fields and the addressee must always be given; a computation's inputs may be not worked out only
# at grade 3 (checked in _computation).
MAY_BE_NOT_WORKED_OUT = {
    "missing fact": ("needed_by", "each_value"),
    "missing computation": ("inputs", "thresholds", "cases", "needed_by"),
    "missing rule": ("unsettled", "examples", "form_wanted", "needed_by"),
    "clash": ("repairs",),
    "choice": ("allowed_by",),
}
IDENTITY_COMMON = ("form", "kind", "in", "case")
IDENTITY = {
    "missing fact": ("thing",),
    "missing computation": ("thing", "grade", "definition"),
    "missing rule": ("target", "unsettled", "choice"),
    "clash": ("members",),
    "choice": ("matter", "between"),
}
MEMBER_IDENTITY = ("what", "piece", "number", "text")
# Fields a hole of a kind may carry or leave out (specifications 16 and 1.10). A hole without them validates, and has
# the bytes, key and sentences it would have had before they existed. shown_by holds the cases that show the hole,
# each with the outcome the decision function gave for it; time holds the span in which a filling is wanted, the time
# the fact asked for is true of, and how long a filling stays good; meanwhile holds what stands while the hole is open
# (specification 1.11), on a hole of any kind.
OPTIONAL_FIELDS = {"missing fact": ("shown_by", "time", "meanwhile"), "missing rule": ("shown_by", "time", "meanwhile"),
                   "missing computation": ("time", "meanwhile"), "clash": ("time", "meanwhile"),
                   "choice": ("time", "meanwhile")}
MEANWHILE_FIELDS = ("what_stands", "kept_by", "ground", "stated_in", "in_fact", "instead", "bears_on")
STATED_RULE, GENERAL_RULE, BARE_FACT = GROUNDS = ("stated rule", "general rule", "bare fact")
IN_FACT = ("so", "not so", "not known")
STATED_IN_WHAT = ("statement", "particular")
CASE_FIELDS = ("question", "facts", "outcome", "holds")
LIMIT_FIELDS = ("form", "limit", "how_far", "remains", "next_steps", "threshold", "ends", "width", "blocks")
SET_FIELDS = ("form", "of", "holes", "ways", "limits", "not_mapped", "complete", "engine")
# A field a hole set may carry or leave out: the record of the search that made it (specification 17).
SET_OPTIONAL = ("search",)
SEARCH_FIELDS = ("calls", "settle", "questions")
SETTLE = ("answered", "stable")
SEARCH_METHODS = ("size", "proofs", "bound", "paired minimal sets")

# Words by which a reason would say that the engine stopped before it finished looking (specification 1.6, rule 3).
STOPPED = re.compile(r"\b(limit|limits|limited|bound|bounds|budget|cut short|stopped|ran out|run out|gave up|"
                     r"unfinished|not finished|timed out|time ran out|too many steps|deadline|cut off)\b", re.I)
SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")


class FormError(ValueError):
    """Raised with every fault found, each a plain sentence."""

    def __init__(self, faults):
        self.faults = list(faults)
        super().__init__(" ".join(self.faults))


# --- canonical bytes ------------------------------------------------------------------------------------------

def _json_faults(obj, path, out):
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, int):
        return
    if isinstance(obj, float):
        out.append("The value at %s is a float (%r). The format has no floats, and an exact number is written as a "
                   "string." % (path or "the top", obj))
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                out.append("The object at %s has a key that is not a string (%r)." % (path or "the top", k))
                continue
            _json_faults(v, "%s.%s" % (path, k) if path else k, out)
        return
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            _json_faults(v, "%s[%d]" % (path, i), out)
        return
    out.append("The value at %s is of type %s, which is not JSON." % (path or "the top", type(obj).__name__))


def _canon(obj):
    """Canonical bytes of an object already known to be JSON without floats."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def canonical(obj):
    """Keys sorted, no white space, UTF-8 kept. Refuses a float or anything that is not JSON."""
    faults = []
    _json_faults(obj, "", faults)
    if faults:
        raise FormError(faults)
    return _canon(obj)


def _copy(obj):
    """A deep copy of JSON data (faster than copy.deepcopy); anything else is copied by copy.deepcopy."""
    try:
        return json.loads(json.dumps(obj, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError):
        return copy.deepcopy(obj)


def _refuse_float(text):
    raise FormError(["The number %s is a float. An exact number is written as a string." % text])


def parse(data):
    """Parse bytes or text of the form. A float is refused."""
    if isinstance(data, (bytes, bytearray)):
        data = bytes(data).decode("utf-8")
    return json.loads(data, parse_float=_refuse_float, parse_constant=_refuse_float)


def fingerprint(obj):
    return "sha256:" + hashlib.sha256(canonical(obj)).hexdigest()


# --- identity and order ---------------------------------------------------------------------------------------

def reduce_member(m):
    return {f: m.get(f) for f in MEMBER_IDENTITY}


def _time_identity(hole):
    """The part of a hole's time that is part of its identity: wanted without if_unfilled, and true_of. None where
    the hole has neither, so that a hole with no time, or with good_for alone, keeps the identity it had."""
    t = hole.get("time")
    if not isinstance(t, dict):
        return None
    w, tof = t.get("wanted"), t.get("true_of")
    if w is None and tof is None:
        return None
    if isinstance(w, dict):
        w = {f: v for f, v in w.items() if f != "if_unfilled"}
    return {"wanted": w, "true_of": tof}


def identity_of(hole):
    ident = {f: hole.get(f) for f in IDENTITY_COMMON}
    kind = hole.get("kind")
    if kind == "clash":
        members = hole.get("members") or []
        ident["members"] = sorted((reduce_member(m) for m in members), key=_canon)
    elif kind == "choice":
        ident["matter"] = hole.get("matter")
        between = hole.get("between")
        ident["between"] = sorted(o.get("option") for o in between if isinstance(o, dict)) \
            if isinstance(between, list) else between
    else:
        for f in IDENTITY.get(kind, ()):
            ident[f] = hole.get(f)
    t = _time_identity(hole)
    if t is not None:
        ident["time"] = t
    return ident


def key_of(hole):
    """The hole's identity (specification 1.7): sha256 of the canonical bytes of its identity fields."""
    return "sha256:" + hashlib.sha256(canonical(identity_of(hole))).hexdigest()


def _element_key(e):
    # An integer before a string; integers by value, strings by code point.
    return (0, e, "") if isinstance(e, int) else (1, 0, e)


def position_key(position):
    return [_element_key(e) for e in position]


def order_key(hole):
    kind = hole.get("kind")
    rank = KINDS.index(kind) if kind in KINDS else len(KINDS)
    return (rank, position_key(hole.get("position") or []), hole.get("key") or key_of(hole))


def sort_holes(holes):
    """The order of 1.8: kind (clash, missing rule, choice, missing computation, missing fact), position, key."""
    return sorted(holes, key=order_key)


def _number_key(n):
    if n is None:
        return (2, 0, "")
    return (0, n, "") if isinstance(n, int) else (1, 0, n)


def _piece_place(hole, piece):
    names = [p.get("piece") for p in hole.get("in") or [] if isinstance(p, dict)]
    return names.index(piece) if piece in names else len(names)


def _statement_order(hole):
    return lambda r: (_piece_place(hole, r["piece"]), _number_key(r["number"]), r["text"])


def _member_order(hole):
    return lambda m: (0 if m["number"] is not None else 1, _piece_place(hole, m["piece"]), _number_key(m["number"]),
                      MEMBER_WHAT.index(m["what"]), m["text"])


# --- validation -----------------------------------------------------------------------------------------------

def _nwo(v):
    return isinstance(v, dict) and set(v) == {NOT_WORKED_OUT}


class _Check:
    def __init__(self, name, internal):
        self.name = name
        self.faults = []
        self.internal = [re.compile(p) for p in internal]

    def fault(self, text):
        text = text.strip()
        if not text.endswith("."):
            text += "."
        self.faults.append(text[0].upper() + text[1:])

    def string(self, v, where, empty=False):
        if not isinstance(v, str):
            self.fault("%s is not a string" % where)
            return False
        if not empty and not v.strip():
            self.fault("%s is an empty string" % where)
            return False
        return True

    def opt_string(self, v, where):
        return v is None or self.string(v, where)

    def integer(self, v, where):
        if isinstance(v, bool) or not isinstance(v, int):
            self.fault("%s is not an integer" % where)
            return False
        return True

    def obj(self, v, where, fields):
        if not isinstance(v, dict):
            self.fault("%s is not an object" % where)
            return False
        ok = True
        for f in fields:
            if f not in v:
                self.fault("The field %s is missing from %s" % (f, where))
                ok = False
        for f in sorted(v):
            if f not in fields:
                self.fault("%s has a field %s that the form does not have" % (where, f))
                ok = False
        return ok

    def lst(self, v, where):
        if not isinstance(v, list):
            self.fault("%s is not a list" % where)
            return False
        return True

    def strings(self, v, where, unique=True, nonempty=False):
        if not self.lst(v, where):
            return False
        ok = all([self.string(x, "%s[%d]" % (where, i)) for i, x in enumerate(v)])
        if ok and unique and len(set(v)) != len(v):
            self.fault("%s holds the same string twice" % where)
            ok = False
        if ok and nonempty and not v:
            self.fault("%s is empty" % where)
            ok = False
        return ok

    def phrases(self, obj, where, skip=()):
        """Refuse any phrase matching an internal pattern the engine registered (specification 1.7)."""
        if not self.internal:
            return
        for path, s in _walk_strings(obj, where, skip):
            for p in self.internal:
                if p.search(s):
                    self.fault("The phrase %s at %s matches a pattern the engine registered as internal (%s). An "
                               "internal identifier is not shown to a person" % (json.dumps(s, ensure_ascii=False),
                                                                                 path, p.pattern))
                    break


def _walk_strings(obj, path, skip):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k in sorted(obj):
            if k in skip:
                continue
            yield "%s key" % path, k
            yield from _walk_strings(obj[k], "%s.%s" % (path, k), skip)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, "%s[%d]" % (path, i), skip)


def _limit_inside(obj):
    if isinstance(obj, dict):
        if obj.get("form") == LIMIT:
            return True
        return any(_limit_inside(v) for v in obj.values())
    if isinstance(obj, list):
        return any(_limit_inside(v) for v in obj)
    return False


LIMIT_INSIDE = ("The hole carries a limit notice inside it. A hole says that the engine finished looking, and a limit "
                "that was reached is reported in a limit notice of the set")


def _value_or_nwo(c, h, field, kind):
    """True when the field holds a value to check further; checks a not-worked-out value in place."""
    v = h[field]
    if isinstance(v, dict) and NOT_WORKED_OUT in v:
        if set(v) != {NOT_WORKED_OUT}:
            c.fault("The field %s is not worked out but carries other fields beside its reason" % field)
            return False
        if field not in MAY_BE_NOT_WORKED_OUT[kind]:
            c.fault("The field %s of a %s must be given and cannot be not worked out" % (field, kind))
            return False
        _reason(c, v[NOT_WORKED_OUT], field)
        return False
    return True


def _reason(c, reason, field):
    """The reason for which a field is not worked out (specification 1.6): words that name no limit reached."""
    if isinstance(reason, dict) and reason.get("form") == LIMIT:
        c.fault("The field %s gives a limit notice as its reason. A hole says that the engine finished looking, "
                "and a limit that was reached is reported in a limit notice of the set" % field)
    elif not isinstance(reason, str):
        c.fault("The field %s is not worked out, and its reason is not a string" % field)
    elif not reason.strip():
        c.fault("The field %s is not worked out and its reason is empty" % field)
    elif STOPPED.search(reason):
        c.fault("The field %s gives a limit that was reached as its reason (%s). A hole says that the engine "
                "finished looking, and a limit that was reached is reported in a limit notice" % (
                    field, json.dumps(reason, ensure_ascii=False)))


def _statement_ref(c, r, where, pieces, empty_ok=False):
    if not c.obj(r, where, ("piece", "number", "text")):
        return False
    ok = c.string(r["piece"], "the piece of %s" % where)
    if ok and r["piece"] not in pieces:
        c.fault("%s names the piece %s, which is not in the hole's field in" % (where, r["piece"]))
        ok = False
    n = r["number"]
    if isinstance(n, bool) or not isinstance(n, (int, str)) or (isinstance(n, str) and not n.strip()):
        c.fault("The number of %s is not an integer or a non-empty string" % where)
        ok = False
    return c.string(r["text"], "the text of %s" % where) and ok


def _statement_refs(c, v, where, pieces):
    if not c.lst(v, where):
        return False
    ok = all([_statement_ref(c, r, "%s[%d]" % (where, i), pieces) for i, r in enumerate(v)])
    if ok:
        seen = [(r["piece"], r["number"]) for r in v]
        if len(set(map(repr, seen))) != len(seen):
            c.fault("%s names one statement twice" % where)
            ok = False
    return ok


def _blocked(c, v, where, nonempty):
    if not c.lst(v, where):
        return False
    ok = True
    for i, b in enumerate(v):
        w = "%s[%d]" % (where, i)
        if c.obj(b, w, ("question", "stands")):
            ok = c.string(b["question"], "the question of %s" % w) and ok
            if b["stands"] not in STANDS:
                c.fault("The stands of %s is %r, not one of %s" % (w, b["stands"], ", ".join(STANDS)))
                ok = False
        else:
            ok = False
    if ok:
        qs = [b["question"] for b in v]
        if len(set(qs)) != len(qs):
            c.fault("%s names one question twice" % where)
            ok = False
        if nonempty and not qs:
            c.fault("%s is empty; a hole blocks at least one question" % where)
            ok = False
    return ok


def _takes_values_unit(c, x, where):
    takes, values, unit = x["takes"], x["values"], x["unit"]
    if takes not in TAKES:
        c.fault("The takes of %s is %r, not one of %s" % (where, takes, ", ".join(TAKES)))
        return
    if not c.strings(values, "the values of %s" % where):
        return
    if takes == "so or not so" and values != SO_OR_NOT_SO:
        c.fault('The values of %s must be ["so", "not so"] for a thing that is so or not so' % where)
    if takes == "one of" and len(values) < 2:
        c.fault("The values of %s must name at least two values for a thing that is one of a list" % where)
    if takes == "an amount" and values:
        c.fault("The values of %s must be empty for an amount" % where)
    if unit is not None:
        c.string(unit, "the unit of %s" % where)
        if takes != "an amount":
            c.fault("The unit of %s must be null for a thing that is not an amount" % where)


def _common(c, h, computed):
    kind = h.get("kind")
    if kind not in KINDS:
        c.fault("The kind %s is not one of the five kinds of hole (%s)" % (json.dumps(kind, ensure_ascii=False),
                                                                          ", ".join(KINDS)))
        return False
    fields = COMMON + KIND_FIELDS[kind] + (COMPUTED if computed else ())
    allowed = fields + OPTIONAL_FIELDS.get(kind, ()) + (() if computed else COMPUTED)
    for f in fields:
        if f not in h:
            c.fault("The field %s is missing from the %s" % (f, kind))
    for f in sorted(h):
        if f not in allowed:
            c.fault("The field %s is not a field of a %s" % (f, kind))
    if c.faults:
        return False
    if h["form"] != HOLE:
        c.fault('The form of the hole is %s, not "%s"' % (json.dumps(h["form"], ensure_ascii=False), HOLE))
    if c.strings(h["about"], "the field about"):
        if kind == "clash" and h["about"]:
            c.fault("The field about of a clash must be empty; its members say what it is about")
        if kind != "clash" and not h["about"]:
            c.fault("The field about of a %s is empty" % kind)
    if c.lst(h["in"], "the field in"):
        if not h["in"]:
            c.fault("The field in is empty; a hole lies in at least one piece")
        for i, p in enumerate(h["in"]):
            w = "the piece reference in[%d]" % i
            if c.obj(p, w, ("piece", "version", "fingerprint")):
                c.string(p["piece"], "the piece of %s" % w)
                c.opt_string(p["version"], "the version of %s" % w)
                if not (isinstance(p["fingerprint"], str) and SHA256.match(p["fingerprint"])):
                    c.fault('The fingerprint of %s is not "sha256:" and 64 hexadecimal digits' % w)
        names = [p.get("piece") for p in h["in"] if isinstance(p, dict)]
        if len(set(map(repr, names))) != len(names):
            c.fault("The field in names one piece twice")
    case = h["case"]
    if case is not None and c.obj(case, "the case reference", ("name", "fingerprint")):
        c.opt_string(case["name"], "the name of the case")
        if not (isinstance(case["fingerprint"], str) and SHA256.match(case["fingerprint"])):
            c.fault('The fingerprint of the case is not "sha256:" and 64 hexadecimal digits')
    _blocked(c, h["blocks"], "the field blocks", nonempty=True)
    if h["for_whom"] not in PARTIES:
        c.fault("The field for_whom is %r, not one of %s" % (h["for_whom"], ", ".join(PARTIES)))
    c.opt_string(h["owner"], "the field owner")
    if c.lst(h["position"], "the field position"):
        for i, e in enumerate(h["position"]):
            if isinstance(e, bool) or not isinstance(e, (int, str)):
                c.fault("The element position[%d] is not an integer or a string" % i)
    if computed:
        if not (isinstance(h["key"], str) and SHA256.match(h["key"])):
            c.fault('The key is not "sha256:" and 64 hexadecimal digits')
        parties = said_parties(h)
        if not c.obj(h["said"], "the field said", parties):
            pass
        else:
            for a in parties:
                c.string(h["said"][a], "the sentence said to the %s" % a)
    if "time" in h:
        _time(c, h)
    if "meanwhile" in h:
        _meanwhile(c, h["meanwhile"], _pieces(h))
    return True


def said_parties(hole):
    """The addressees of the paragraphs of said: the decider beside the three for a choice, the three otherwise."""
    return PARTIES if hole.get("kind") == "choice" else ADDRESSEES


def _instant(c, v, where, seen):
    """A real instant, in the notation of the hole's other instants. seen collects the notations met."""
    if not c.string(v, where):
        return None
    try:
        n = times.check(v)
    except times.TimeError as e:
        c.fault("%s: %s" % (where[0].upper() + where[1:], str(e)))
        return None
    seen.append((n, where))
    return n


def _span(c, v, where, seen, both):
    """A span {"from", "until"}: each end a real instant, from not after until; both ends given where both is true."""
    if not c.obj(v, where, ("from", "until")):
        return
    ok = True
    for e in ("from", "until"):
        if v[e] is None:
            if both:
                c.fault("The end %s of %s is missing; both ends of the span are given" % (e, where))
            continue
        ok = _instant(c, v[e], "the %s of %s" % (e, where), seen) is not None and ok
    if ok and v["from"] is not None and v["until"] is not None:
        try:
            if times.compare(v["from"], v["until"]) > 0:
                c.fault("The from of %s is after its until" % where)
        except times.TimeError:
            pass
    if not both and v["from"] is None and v["until"] is None:
        c.fault("%s gives neither from nor until; at least one is given" % where)


def _rows(c, v, where, qs):
    """Rows {"question", "outcome", "holds"} over questions the hole blocks, or not worked out with a reason."""
    if isinstance(v, dict) and NOT_WORKED_OUT in v:
        reason = v.get(NOT_WORKED_OUT)
        if set(v) != {NOT_WORKED_OUT} or not isinstance(reason, str) or not reason.strip():
            c.fault("%s is not worked out and gives no reason" % where)
        elif STOPPED.search(reason):
            c.fault("%s gives a limit that was reached as its reason. A limit that was reached is reported in a "
                    "limit notice" % where)
        return
    if not c.lst(v, where):
        return
    for i, r in enumerate(v):
        w = "row %d of %s" % (i, where)
        if c.obj(r, w, ("question", "outcome", "holds")):
            if c.string(r["question"], "the question of %s" % w) and r["question"] not in qs:
                c.fault("The question of %s is not among the questions the hole blocks" % w)
            c.string(r["outcome"], "the outcome of %s" % w)
            c.string(r["holds"], "the holds of %s" % w)


def _time(c, h):
    """The field time (specification 1.10)."""
    t = h["time"]
    if not c.obj(t, "the field time", times.TIME_FIELDS):
        return
    if all(t[f] is None for f in times.TIME_FIELDS):
        c.fault("The field time gives none of wanted, true_of and good_for; a hole with no time leaves the field out")
        return
    seen = []
    w = t["wanted"]
    if w is not None and c.obj(w, "the wanted of the field time", times.WANTED_FIELDS):
        _span(c, {"from": w["from"], "until": w["until"]}, "the wanted of the field time", seen, both=False)
        close = w["at_close"]
        if close not in times.AT_CLOSE:
            c.fault('The at_close of the wanted of the field time is %s, not "stays wanted" or "lapses"' %
                    json.dumps(close, ensure_ascii=False))
        elif close == "lapses" and w["until"] is None:
            c.fault('The wanted of the field time lapses with no until; a hole lapses only when its span closes')
        if close == "lapses" and w["until"] is not None:
            if w["if_unfilled"] is None:
                c.fault('The wanted of the field time lapses and does not give if_unfilled, what the lapse settles '
                        '(rows, or not worked out)')
            else:
                _rows(c, w["if_unfilled"], "the if_unfilled of the field time", _questions(h))
        elif w["if_unfilled"] is not None:
            c.fault('The field time gives if_unfilled without "lapses"; it is given only for a hole that lapses')
    tof = t["true_of"]
    if tof is not None:
        if h["kind"] != "missing fact":
            c.fault("The field time gives true_of on a %s; only a missing fact is true of a time" % h["kind"])
        elif not isinstance(tof, dict) or len(tof) != 1 or next(iter(tof)) not in times.TRUE_OF:
            if isinstance(tof, dict) and len([k for k in tof if k in times.TRUE_OF]) > 1:
                c.fault("The true_of of the field time gives %s at once; it takes one form" %
                        " and ".join(k for k in times.TRUE_OF if k in tof))
            else:
                c.fault('The true_of of the field time is not one of {"at": instant}, {"within": span} and '
                        '{"throughout": span}')
        else:
            form_ = next(iter(tof))
            if form_ == "at":
                _instant(c, tof["at"], "the at of the true_of of the field time", seen)
            else:
                _span(c, tof[form_], "the %s of the true_of of the field time" % form_, seen, both=True)
    g = t["good_for"]
    if g is not None:
        if h["kind"] != "missing fact":
            c.fault("The field time gives good_for on a %s; only a missing fact has a filling that goes stale" %
                    h["kind"])
        elif c.obj(g, "the good_for of the field time", ("amount", "unit")):
            a = g["amount"]
            if not (isinstance(a, str) and re.match(r"^[1-9][0-9]*$", a)):
                c.fault("The amount of the good_for of the field time is not a whole number above zero written as "
                        "a string")
            if g["unit"] not in times.TIME_UNITS:
                c.fault("The unit of the good_for of the field time is %s, not one of %s" % (
                    json.dumps(g["unit"], ensure_ascii=False), ", ".join(times.TIME_UNITS)))
            elif g["unit"] not in times.DATE_UNITS and any(n == times.DATE for n, _ in seen):
                c.fault("The unit of the good_for of the field time is %s, and the hole is in dates, which count in "
                        "%s" % (g["unit"], ", ".join(times.DATE_UNITS)))
    kinds = sorted({n for n, _ in seen})
    if len(kinds) > 1:
        c.fault("The field time writes its instants in two notations, a date and a date with a time; every instant "
                "of one hole is in one notation")


def _one_of(c, v, member, values):
    """Whether v is one of the values a member of the field meanwhile takes."""
    if isinstance(v, str) and v in values:
        return True
    c.fault("The %s is %s. It is one of %s" % (member, json.dumps(v, ensure_ascii=False),
                                               words.join([words.q(x) for x in values])))
    return False


def _stated_in(c, v, pieces):
    """What the ground of the field meanwhile is given by: statements, and particulars of the case, each named once."""
    if not c.lst(v, "the stated_in of the field meanwhile"):
        return False
    ok, seen = True, set()
    for i, r in enumerate(v):
        w = "the reference stated_in[%d] of the field meanwhile" % i
        if not c.obj(r, w, MEMBER_IDENTITY) or not _one_of(c, r["what"], "what of %s" % w, STATED_IN_WHAT):
            ok = False
            continue
        if r["what"] == "statement":
            if not _statement_ref(c, {f: r[f] for f in ("piece", "number", "text")}, w, pieces):
                ok = False
                continue
            name = (r["piece"], _number_key(r["number"]))
        else:
            if not _member(c, dict(r, owner=None, source=None, firmness=None), w, pieces):
                ok = False
                continue
            name = _canon(r)
        if name in seen:
            c.fault("The field meanwhile names %s twice among what it rests on" % (
                "statement %s of %s" % (r["number"], r["piece"]) if r["what"] == "statement" else words.member(r)))
            ok = False
        seen.add(name)
    return ok


def _meanwhile(c, m, pieces):
    """The field meanwhile (specification 1.11). It is not told the kind of the hole, and is the same for every kind."""
    if isinstance(m, dict) and NOT_WORKED_OUT in m:
        if set(m) != {NOT_WORKED_OUT}:
            c.fault("The field meanwhile is not worked out but carries other fields beside its reason")
        else:
            _reason(c, m[NOT_WORKED_OUT], "meanwhile")
        return
    if not c.obj(m, "the field meanwhile", MEANWHILE_FIELDS):
        return
    ok = all([c.opt_string(m[f], "the %s of the field meanwhile" % f) for f in ("what_stands", "kept_by", "instead")])
    ok = (m["ground"] is None or _one_of(c, m["ground"], "ground of the field meanwhile", GROUNDS)) and ok
    ok = _one_of(c, m["in_fact"], "in_fact of the field meanwhile", IN_FACT) and ok
    ok = _stated_in(c, m["stated_in"], pieces) and ok
    ok = _bears_on(c, m["bears_on"], "the field meanwhile") and ok
    if not ok:
        return      # how the members stand to one another is checked only where each is well formed
    stands, ground, rests, in_fact = m["what_stands"], m["ground"], m["stated_in"], m["in_fact"]
    if stands is None and ground is not None:
        c.fault("The field meanwhile gives a ground and does not say what stands")
    elif stands is None:
        if in_fact != "not known" or rests or m["bears_on"] or m["kept_by"] is not None or m["instead"] is not None:
            c.fault("The field meanwhile says that nothing held says what stands, and then says something of it")
    elif ground is None:
        c.fault('The field meanwhile says what stands and gives no ground. Where no statement says that it is to '
                'stand, the ground is "bare fact"')
    else:
        if ground == BARE_FACT and rests:
            c.fault("The field meanwhile stands on bare fact and names something it rests on. What a statement "
                    "supports is a stated rule or a general rule")
        if ground != BARE_FACT and not rests:
            c.fault("The field meanwhile gives the ground %s and names nothing it rests on" % words.q(ground))
        if ground == GENERAL_RULE and any(r["what"] == "particular" for r in rests):
            c.fault("The field meanwhile gives a general rule that rests on a particular of the case. An order given "
                    "in the case is a stated rule")
        if ground == BARE_FACT and in_fact != "so":
            c.fault("The field meanwhile stands on bare fact, and bare fact is what the case shows. Its in_fact is %s"
                    % words.q(in_fact))
        if m["instead"] is not None and in_fact != "not so":
            c.fault('The field meanwhile gives instead without "not so"; it is given only where the case shows '
                    'otherwise')


def meanwhile_faults(meanwhile, pieces):
    """The faults of a field meanwhile given alone, as sentences; empty when it is sound (specification 1.11).

    For an engine that reports what stands meanwhile outside a hole. pieces is the list of the names of the pieces a
    statement may be of; on a hole they are the pieces of its field in.

    >>> field = {"what_stands": "the agent holds the deposit", "kept_by": None, "ground": "stated rule",
    ...          "stated_in": [], "in_fact": "so", "instead": None, "bears_on": []}
    >>> meanwhile_faults(field, ["deposits"])
    ['The field meanwhile gives the ground "stated rule" and names nothing it rests on.']
    >>> meanwhile_faults(dict(field, ground="bare fact"), ["deposits"])
    []
    """
    c = _Check("meanwhile", ())
    _json_faults(meanwhile, "meanwhile", c.faults)
    if not c.faults and _limit_inside(meanwhile):
        c.fault(LIMIT_INSIDE)
    if not c.faults:
        _meanwhile(c, meanwhile, list(pieces))
    return c.faults


def _pieces(h):
    return [p["piece"] for p in h["in"] if isinstance(p, dict) and isinstance(p.get("piece"), str)]


def _questions(h):
    return [b["question"] for b in h["blocks"] if isinstance(b, dict) and "question" in b] \
        if isinstance(h["blocks"], list) else []


def _fact(c, h):
    k = "missing fact"
    c.string(h["thing"], "the field thing")
    if isinstance(h["thing"], str) and isinstance(h["about"], list) and h["thing"] not in h["about"]:
        c.fault("The field about does not name the thing of the missing fact")
    _takes_values_unit(c, h, "the missing fact")
    pieces, qs = _pieces(h), _questions(h)
    if _value_or_nwo(c, h, "needed_by", k):
        _statement_refs(c, h["needed_by"], "the field needed_by", pieces)
    if _value_or_nwo(c, h, "each_value", k) and c.lst(h["each_value"], "the field each_value"):
        amount = h["takes"] == "an amount"
        lead = "range" if amount else "value"
        for i, row in enumerate(h["each_value"]):
            w = "the row each_value[%d]" % i
            if c.obj(row, w, (lead, "question", "outcome", "holds")):
                c.string(row[lead], "the %s of %s" % (lead, w))
                if not amount and isinstance(h["values"], list) and row[lead] not in h["values"]:
                    c.fault("The value of %s is not among the values of the missing fact" % w)
                if c.string(row["question"], "the question of %s" % w) and row["question"] not in qs:
                    c.fault("The question of %s is not among the questions the hole blocks" % w)
                c.string(row["outcome"], "the outcome of %s" % w)
                c.string(row["holds"], "the holds of %s" % w)
    if h["may_be_unknown"] is not True:
        c.fault("The field may_be_unknown must be true for every missing fact")
    sw = h["standing_wanted"]
    if c.strings(sw, "the field standing_wanted"):
        if [s for s in STANDING if s in sw] != sw:
            c.fault('The field standing_wanted may hold only "source" and "firmness", in that order')
    if h["for_whom"] != "holder of the case":
        c.fault("The field for_whom of a missing fact must be the holder of the case")
    if "shown_by" in h:
        cases = _cases_shown(c, h, qs)
        if cases is not None and isinstance(h["thing"], str):
            if len(cases) != 2 * len(qs):
                c.fault("The field shown_by of a missing fact must hold two cases for each question the hole blocks")
            else:
                for n, q in enumerate(qs):
                    a, b = cases[2 * n], cases[2 * n + 1]
                    w = "the cases shown_by[%d] and shown_by[%d]" % (2 * n, 2 * n + 1)
                    if a["question"] != q or b["question"] != q:
                        c.fault("%s are not both for the question %s, in the order of blocks" % (
                            w, json.dumps(q, ensure_ascii=False)))
                    rest = [{k: v for k, v in x["facts"].items() if k != h["thing"]} for x in (a, b)]
                    if rest[0] != rest[1] or a["facts"].get(h["thing"]) == b["facts"].get(h["thing"]):
                        c.fault("%s do not differ in the thing of the missing fact alone" % w)
                    if (a["outcome"], a["holds"]) == (b["outcome"], b["holds"]):
                        c.fault("%s give the same outcome, so they do not show that the fact can change it" % w)


def _cases_shown(c, h, qs):
    """The cases of the field shown_by when each is well formed; None otherwise. Faults are recorded."""
    v = h["shown_by"]
    if not c.lst(v, "the field shown_by"):
        return None
    if not v:
        c.fault("The field shown_by is empty. A hole without cases leaves the field out")
        return None
    good = True
    for i, case in enumerate(v):
        w = "the case shown_by[%d]" % i
        if not c.obj(case, w, CASE_FIELDS):
            good = False
            continue
        if c.string(case["question"], "the question of %s" % w) and case["question"] not in qs:
            c.fault("The question of %s is not among the questions the hole blocks" % w)
            good = False
        if isinstance(case["facts"], dict):
            for t in sorted(case["facts"]):
                good = c.string(case["facts"][t], "the value of %s in %s" % (json.dumps(t), w)) and good
        else:
            c.fault("The facts of %s are not an object" % w)
            good = False
        good = c.string(case["outcome"], "the outcome of %s" % w) and good
        good = c.string(case["holds"], "the holds of %s" % w) and good
    return v if good else None


def _computation(c, h):
    k = "missing computation"
    c.string(h["thing"], "the field thing")
    if isinstance(h["thing"], str) and isinstance(h["about"], list) and h["thing"] not in h["about"]:
        c.fault("The field about does not name the thing of the missing computation")
    grade = h["grade"]
    if isinstance(grade, bool) or grade not in GRADES:
        c.fault("The field grade is %r, not 1, 2 or 3" % (grade,))
        grade = None
    returns = h["returns"]
    if c.strings(returns, "the field returns", nonempty=True) and CANNOT_TELL in returns:
        c.fault('The field returns lists "cannot tell", which is always admissible and is not listed')
    returns = returns if isinstance(returns, list) else []
    pieces, qs = _pieces(h), _questions(h)
    things = None
    if isinstance(h["inputs"], dict) and NOT_WORKED_OUT in h["inputs"] and grade in (1, 2):
        c.fault("The field inputs of a grade %d missing computation must be given; only grade 3 may leave it not "
                "worked out" % grade)
    elif _value_or_nwo(c, h, "inputs", k) and c.lst(h["inputs"], "the field inputs"):
        things = []
        for i, x in enumerate(h["inputs"]):
            w = "the input inputs[%d]" % i
            if c.obj(x, w, ("thing", "takes", "values", "unit")):
                if c.string(x["thing"], "the thing of %s" % w):
                    things.append(x["thing"])
                _takes_values_unit(c, x, w)
        if len(set(things)) != len(things):
            c.fault("The field inputs names one thing twice")
    d = h["definition"]
    if grade == 1 and c.obj(d, "the definition of a grade 1 computation", ("equation",)):
        if d["equation"] in (None, "", [], {}):
            c.fault("The equation of the definition is empty")
    elif grade == 2 and c.obj(d, "the definition of a grade 2 computation", ("words", "source")):
        c.string(d["words"], "the words of the definition")
        _statement_ref(c, d["source"], "the source of the definition", pieces)
    elif grade == 3 and c.obj(d, "the definition of a grade 3 computation", ("none",)):
        if d["none"] is not True:
            c.fault("The definition of a grade 3 computation must be {\"none\": true}")
    if h["contract"] != CONTRACT:
        c.fault("The field contract is not the package's contract, which is the same for every hole")
    if _value_or_nwo(c, h, "thresholds", k) and c.lst(h["thresholds"], "the field thresholds"):
        for i, t in enumerate(h["thresholds"]):
            w = "the threshold thresholds[%d]" % i
            if c.obj(t, w, ("input", "comparison", "amount", "unit", "used_by")):
                if c.string(t["input"], "the input of %s" % w) and things is not None and t["input"] not in things:
                    c.fault("The input of %s is not among the declared inputs" % w)
                if t["comparison"] not in COMPARISONS:
                    c.fault("The comparison of %s is %r, not one of %s" % (w, t["comparison"],
                                                                           ", ".join(COMPARISONS)))
                c.string(t["amount"], "the amount of %s" % w)
                c.opt_string(t["unit"], "the unit of %s" % w)
                _statement_refs(c, t["used_by"], "the used_by of %s" % w, pieces)
    if _value_or_nwo(c, h, "cases", k) and c.lst(h["cases"], "the field cases"):
        names = []
        for i, case in enumerate(h["cases"]):
            w = "the case cases[%d]" % i
            if not c.obj(case, w, ("name", "inputs", "expected", "why", "follows")):
                continue
            if c.string(case["name"], "the name of %s" % w):
                names.append(case["name"])
            if isinstance(case["inputs"], dict):
                for t in sorted(case["inputs"]):
                    c.string(case["inputs"][t], "the value of the input %s of %s" % (json.dumps(t), w))
                    if things is not None and t not in things:
                        c.fault("The input %s of %s is not among the declared inputs" % (json.dumps(t), w))
            else:
                c.fault("The inputs of %s are not an object" % w)
            if case["expected"] is not None and case["expected"] not in returns:
                c.fault("The expected value of %s is not among the returns" % w)
            c.string(case["why"], "the why of %s" % w)
            if c.lst(case["follows"], "the follows of %s" % w):
                rows = []
                for j, f in enumerate(case["follows"]):
                    fw = "follows[%d] of %s" % (j, w)
                    if c.obj(f, fw, ("value", "question", "outcome", "holds")):
                        if f["value"] not in returns:
                            c.fault("The value of %s is not among the returns" % fw)
                        if f["question"] not in qs:
                            c.fault("The question of %s is not among the questions the hole blocks" % fw)
                        c.string(f["outcome"], "the outcome of %s" % fw)
                        c.string(f["holds"], "the holds of %s" % fw)
                        rows.append(f)
                boundary = any(a["question"] == b["question"] and a["value"] != b["value"]
                               and a["outcome"] != b["outcome"] for a in rows for b in rows)
                if rows and not boundary:
                    c.fault("The follows of %s show no two values that lead to different outcomes, so it is not a "
                            "boundary case" % w)
        if len(set(names)) != len(names):
            c.fault("The field cases names one case twice")
    if c.lst(h["checks"], "the field checks"):
        names = []
        for i, ch in enumerate(h["checks"]):
            w = "the check checks[%d]" % i
            fields = ("check", "said") if isinstance(ch, dict) and "said" in ch else ("check",)
            if c.obj(ch, w, fields):
                if ch["check"] not in CHECKS:
                    c.fault("The check %r is not one of the six checks of the harness" % (ch["check"],))
                else:
                    names.append(ch["check"])
        if len(set(names)) != len(names):
            c.fault("The field checks names one check twice")
    if _value_or_nwo(c, h, "needed_by", k):
        _statement_refs(c, h["needed_by"], "the field needed_by", pieces)
    want = {1: "holder of the case", 2: "developer", 3: "owner"}.get(grade)
    if want and h["for_whom"] != want:
        c.fault("The field for_whom of a grade %d missing computation must be the %s" % (grade, want))


def _rule(c, h):
    k = "missing rule"
    c.string(h["target"], "the field target")
    if isinstance(h["target"], str) and isinstance(h["about"], list) and h["target"] not in h["about"]:
        c.fault("The field about does not name the target of the missing rule")
    pieces = _pieces(h)
    conds = None
    if _value_or_nwo(c, h, "unsettled", k) and c.lst(h["unsettled"], "the field unsettled"):
        conds = []
        for i, u in enumerate(h["unsettled"]):
            w = "the condition unsettled[%d]" % i
            if c.obj(u, w, ("thing", "value")):
                if c.string(u["thing"], "the thing of %s" % w) and c.string(u["value"], "the value of %s" % w):
                    conds.append(u)
    if _value_or_nwo(c, h, "examples", k) and c.lst(h["examples"], "the field examples"):
        if len(h["examples"]) > 2:
            c.fault("The field examples holds more than two cases")
        for i, e in enumerate(h["examples"]):
            w = "the example examples[%d]" % i
            if not isinstance(e, dict):
                c.fault("%s is not an object" % w)
                continue
            for t in sorted(e):
                c.string(e[t], "the value of %s in %s" % (json.dumps(t), w))
            for u in conds or []:
                if e.get(u["thing"]) != u["value"]:
                    c.fault("%s is not a case of the class: it does not give %s the value %s" % (
                        w, json.dumps(u["thing"]), json.dumps(u["value"])))
    if _value_or_nwo(c, h, "form_wanted", k) and c.lst(h["form_wanted"], "the field form_wanted"):
        for i, f in enumerate(h["form_wanted"]):
            w = "the form form_wanted[%d]" % i
            if c.obj(f, w, ("kind", "about", "to", "said")):
                c.string(f["kind"], "the kind of %s" % w)
                c.strings(f["about"], "the about of %s" % w)
                c.string(f["to"], "the to of %s" % w)
                c.string(f["said"], "the said of %s" % w)
    ch = h["choice"]
    if ch is not None and c.obj(ch, "the field choice", ("readings",)):
        if c.lst(ch["readings"], "the readings of the choice"):
            if len(ch["readings"]) < 2:
                c.fault("The choice holds fewer than two readings")
            values = []
            for i, r in enumerate(ch["readings"]):
                w = "the reading readings[%d]" % i
                if c.obj(r, w, ("value", "text", "cites")):
                    if c.string(r["value"], "the value of %s" % w):
                        values.append(r["value"])
                    c.string(r["text"], "the text of %s" % w)
                    _statement_refs(c, r["cites"], "the cites of %s" % w, pieces)
            if len(set(values)) != len(values):
                c.fault("The choice names one reading twice")
    if _value_or_nwo(c, h, "needed_by", k):
        if _blocked(c, h["needed_by"], "the field needed_by", nonempty=False) and h["needed_by"] != h["blocks"]:
            c.fault("The field needed_by of a missing rule must repeat blocks, so that the hole reads alone")
    if h["for_whom"] != "owner":
        c.fault("The field for_whom of a missing rule must be the owner")
    if "shown_by" in h:
        cases = _cases_shown(c, h, _questions(h))
        if cases is not None and len(cases) > 2:
            c.fault("The field shown_by of a missing rule holds more than two cases")


def _member(c, m, where, pieces):
    if not c.obj(m, where, ("what", "piece", "number", "text", "owner", "source", "firmness")):
        return False
    ok = True
    if m["what"] not in MEMBER_WHAT:
        c.fault("The what of %s is %r, not one of %s" % (where, m["what"], ", ".join(MEMBER_WHAT)))
        ok = False
    if m["piece"] is not None:
        if c.string(m["piece"], "the piece of %s" % where) and m["piece"] not in pieces:
            c.fault("%s names the piece %s, which is not in the hole's field in" % (where, m["piece"]))
    n = m["number"]
    if n is not None and (isinstance(n, bool) or not isinstance(n, (int, str))):
        c.fault("The number of %s is not an integer, a string or null" % where)
        ok = False
    if m["what"] == "statement" and (m["piece"] is None or n is None):
        c.fault("%s is a statement without its piece and number" % where)
        ok = False
    ok = c.string(m["text"], "the text of %s" % where) and ok
    for f in ("owner", "source", "firmness"):
        c.opt_string(m[f], "the %s of %s" % (f, where))
    return ok


def _clash(c, h):
    k = "clash"
    pieces = _pieces(h)
    reduced = []
    if c.lst(h["members"], "the field members"):
        if not h["members"]:
            c.fault("The field members of a clash is empty")
        good = all([_member(c, m, "the member members[%d]" % i, pieces) for i, m in enumerate(h["members"])])
        if good:
            reduced = [reduce_member(m) for m in h["members"]]
            if len({_canon(r) for r in reduced}) != len(reduced):
                c.fault("The field members names one member twice")
            whats = [m["what"] for m in h["members"]]
            if all(w == "statement" for w in whats):
                fw, also = "owner", None
            elif all(w in ("particular", "report") for w in whats):
                fw, also = "holder of the case", None
            else:
                fw, also = "owner", "holder of the case"
            if h["for_whom"] != fw:
                c.fault("The field for_whom of this clash must be the %s, from what its members are" % fw)
            if also and isinstance(h["also"], list) and also not in h["also"]:
                c.fault("The field also of this clash must name the holder of the case, who holds a member")
    if h["where"] not in WHERE:
        c.fault("The field where is %r, not one of %s" % (h["where"], ", ".join(WHERE)))
    qs = _questions(h)
    if _value_or_nwo(c, h, "repairs", k) and c.lst(h["repairs"], "the field repairs"):
        for i, r in enumerate(h["repairs"]):
            w = "the repair repairs[%d]" % i
            fields = ("repair", "member", "other", "changes") + (("said",) if isinstance(r, dict) and "said" in r
                                                                  else ())
            if not c.obj(r, w, fields):
                continue
            if r["repair"] not in REPAIRS:
                c.fault("The repair of %s is %r, not one of %s" % (w, r["repair"], ", ".join(REPAIRS)))
            for f in ("member", "other"):
                v = r[f]
                if v is None and f == "other":
                    continue
                if not c.obj(v, "the %s of %s" % (f, w), MEMBER_IDENTITY):
                    continue
                if reduced and _canon(v) not in {_canon(x) for x in reduced}:
                    c.fault("The %s of %s is not one of the clash's members" % (f, w))
            if r["repair"] == "make an exception of" and r["other"] is None:
                c.fault("%s makes an exception of a member without naming the other member" % w)
            if r["other"] is not None and r["other"] == r["member"]:
                c.fault("%s names one member as both member and other" % w)
            ch = r["changes"]
            if isinstance(ch, dict) and NOT_WORKED_OUT in ch:
                reason = ch.get(NOT_WORKED_OUT)
                if set(ch) != {NOT_WORKED_OUT} or not isinstance(reason, str) or not reason.strip():
                    c.fault("The changes of %s are not worked out and give no reason" % w)
                elif STOPPED.search(reason):
                    c.fault("The changes of %s give a limit that was reached as their reason. A limit that was "
                            "reached is reported in a limit notice" % w)
            elif c.lst(ch, "the changes of %s" % w):
                for j, x in enumerate(ch):
                    xw = "changes[%d] of %s" % (j, w)
                    if c.obj(x, xw, ("question", "from", "to")):
                        if c.string(x["question"], "the question of %s" % xw) and x["question"] not in qs:
                            c.fault("The question of %s is not among the questions the hole blocks" % xw)
                        c.string(x["from"], "the from of %s" % xw)
                        c.string(x["to"], "the to of %s" % xw)
    if c.strings(h["also"], "the field also"):
        for a in h["also"]:
            if a not in ADDRESSEES:
                c.fault("The field also names %r, which is not one of %s" % (a, ", ".join(ADDRESSEES)))
            if a == h["for_whom"]:
                c.fault("The field also names the party already in for_whom")


def _bears_on(c, v, where):
    """What else the engine holds about a course or about what stands, as rows {"what", "value"}: carried, and not
    interpreted."""
    if not c.lst(v, "the bears_on of %s" % where):
        return False
    ok = True
    for j, b in enumerate(v):
        w = "bears_on[%d] of %s" % (j, where)
        if c.obj(b, w, ("what", "value")):
            ok = c.string(b["what"], "the what of %s" % w) and ok
            ok = c.string(b["value"], "the value of %s" % w) and ok
        else:
            ok = False
    return ok


def _choice(c, h):
    """A choice (specification 1.9): more than one course is open in the case, the piece allows each, and the piece
    does not say which is to be taken."""
    k = "choice"
    c.string(h["matter"], "the field matter")
    if isinstance(h["matter"], str) and isinstance(h["about"], list) and h["matter"] not in h["about"]:
        c.fault("The field about does not name the matter of the choice")
    qs, pieces = _questions(h), _pieces(h)
    if c.lst(h["between"], "the field between"):
        if len(h["between"]) < 2:
            c.fault("The field between holds fewer than two courses; a choice is between at least two")
        names = []
        for i, o in enumerate(h["between"]):
            w = "the course between[%d]" % i
            if not c.obj(o, w, ("option", "text", "leads_to", "bears_on")):
                continue
            if c.string(o["option"], "the option of %s" % w):
                names.append(o["option"])
            c.string(o["text"], "the text of %s" % w)
            _rows(c, o["leads_to"], "the leads_to of %s" % w, qs)
            _bears_on(c, o["bears_on"], w)
        if len(set(names)) != len(names):
            c.fault("The field between names one option twice")
    if _value_or_nwo(c, h, "allowed_by", k):
        _statement_refs(c, h["allowed_by"], "the field allowed_by", pieces)
    c.opt_string(h["decider"], "the field decider")
    if h["for_whom"] != "decider":
        c.fault("The field for_whom of a choice must be the decider")


def _hole_faults(h, internal, computed):
    c = _Check("hole", internal)
    _json_faults(h, "", c.faults)
    if c.faults:
        return c.faults
    if not isinstance(h, dict):
        return ["The hole is not an object."]
    if _limit_inside(h):
        c.fault(LIMIT_INSIDE)
    if not _common(c, h, computed):
        return c.faults
    {"missing fact": _fact, "missing computation": _computation, "missing rule": _rule,
     "clash": _clash, "choice": _choice}[h["kind"]](c, h)
    c.phrases(h, "the hole", skip=("key", "position", "fingerprint", "said"))
    return c.faults


def _normalise(h):
    """The package's own orders, the checks' sentences, the repairs' sentences, then the key and the sentences."""
    h = _copy(h)
    h.pop("key", None)
    h.pop("said", None)
    kind = h["kind"]
    if kind in ("missing fact", "missing computation") and isinstance(h["needed_by"], list):
        h["needed_by"] = sorted(h["needed_by"], key=_statement_order(h))
    if kind == "missing computation":
        h["checks"] = [{"check": n, "said": words.CHECK_SAID[n]}
                       for n in CHECKS if n in {x["check"] for x in h["checks"]}]
    if kind == "clash":
        h["members"] = sorted(h["members"], key=_member_order(h))
        if isinstance(h["repairs"], list):
            reps = []
            for r in h["repairs"]:
                r = {f: r[f] for f in ("repair", "member", "other", "changes")}
                r["said"] = words.repair_said(r)
                reps.append(r)
            h["repairs"] = reps
    h["key"] = key_of(h)
    h["said"] = words.said_of(h)
    return h


def finish(raw, internal=()):
    """Validate a hole as an engine gives it and add what the package computes: its key and its sentences.

    A key or sentences written by anyone else are ignored and made again. Raises FormError with every fault found.
    """
    faults = _hole_faults(raw, internal, computed=False)
    if faults:
        raise FormError(faults)
    return _normalise(raw)


def _finished_faults(h, internal):
    faults = _hole_faults(h, internal, computed=True)
    if faults:
        return faults
    want = _normalise(h)
    if _canon(want) == _canon(h):
        return []
    out = []
    if want["key"] != h["key"]:
        out.append("The key given is not the key of the hole's identity fields.")
    if want["said"] != h["said"]:
        out.append("The field said is not the package's sentences for this hole.")
    for f in sorted(h):
        if f not in ("key", "said") and _canon(want[f]) != _canon(h[f]):
            out.append("The field %s is not as the package gives it (its order or its sentences differ)." % f)
    for a in said_parties(h):
        if a in h["said"] and h["key"] in h["said"][a]:
            out.append("The sentence said to the %s holds the key." % a)
    return out


# --- the limit notice -----------------------------------------------------------------------------------------

def _limit_faults(n, internal):
    c = _Check("limit", internal)
    _json_faults(n, "", c.faults)
    if c.faults:
        return c.faults
    if not c.obj(n, "the limit notice", LIMIT_FIELDS):
        return c.faults
    if n["form"] != LIMIT:
        c.fault('The form of the limit notice is %s, not "%s"' % (json.dumps(n["form"], ensure_ascii=False), LIMIT))
    if "kind" in n:
        c.fault("A limit notice has no kind among the four")
    c.string(n["limit"], "the limit of the limit notice")
    if isinstance(n["how_far"], dict):
        for k in sorted(n["how_far"]):
            v = n["how_far"][k]
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                c.fault("The count %s of how_far is not a whole number" % json.dumps(k, ensure_ascii=False))
    else:
        c.fault("The how_far of the limit notice is not an object of counts")
    r = n["remains"]
    if isinstance(r, list):
        c.strings(r, "the remains of the limit notice", nonempty=True)
    else:
        c.string(r, "the remains of the limit notice")
    if c.lst(n["next_steps"], "the next_steps of the limit notice"):
        for i, s in enumerate(n["next_steps"]):
            w = "the step next_steps[%d]" % i
            if c.obj(s, w, ("step", "cost")):
                c.string(s["step"], "the step of %s" % w)
                c.opt_string(s["cost"], "the cost of %s" % w)
    enc = [n["threshold"], n["ends"], n["width"]]
    if any(v is not None for v in enc):
        if any(v is None for v in enc):
            c.fault("An enclosure gives its threshold, its two ends and its width together, or none of them")
        else:
            c.string(n["threshold"], "the threshold of the limit notice")
            c.string(n["width"], "the width of the limit notice")
            if not (c.strings(n["ends"], "the ends of the limit notice", unique=False) and len(n["ends"]) == 2):
                c.fault("The ends of the limit notice are not two strings")
    _blocked(c, n["blocks"], "the blocks of the limit notice", nonempty=False)
    c.phrases(n, "the limit notice")
    return c.faults


# --- the hole set ---------------------------------------------------------------------------------------------

def _set_questions(of):
    if isinstance(of, dict) and set(of) == {"answer"}:
        return [of["answer"]]
    if isinstance(of, dict) and set(of) == {"questions"}:
        return list(of["questions"]) if isinstance(of["questions"], list) else []
    return None


def _way_key(by_key):
    return lambda way: (len(way), [order_key(by_key[k]) for k in way])


def _set_faults(s, internal):
    c = _Check("set", internal)
    _json_faults(s, "", c.faults)
    if c.faults:
        return c.faults
    if not c.obj(s, "the hole set", SET_FIELDS + tuple(f for f in SET_OPTIONAL if isinstance(s, dict) and f in s)):
        return c.faults
    if s["form"] != HOLE_SET:
        c.fault('The form of the hole set is %s, not "%s"' % (json.dumps(s["form"], ensure_ascii=False), HOLE_SET))
    qs = _set_questions(s["of"])
    if qs is None:
        c.fault('The field of is neither {"answer": question} nor {"questions": [question]}')
        qs = []
    elif "answer" in s["of"]:
        c.string(s["of"]["answer"], "the answer's question")
    else:
        c.strings(s["of"]["questions"], "the questions of the set", nonempty=True)
    by_key = {}
    if c.lst(s["holes"], "the holes of the set"):
        for i, h in enumerate(s["holes"]):
            for f in _finished_faults(h, internal) if isinstance(h, dict) else ["It is not an object."]:
                c.fault("The hole holes[%d]: %s" % (i, f))
            if isinstance(h, dict) and isinstance(h.get("key"), str):
                if h["key"] in by_key:
                    c.fault("The set holds one hole twice (holes[%d])" % i)
                by_key[h["key"]] = h
        if not c.faults:
            if [h["key"] for h in sort_holes(s["holes"])] != [h["key"] for h in s["holes"]]:
                c.fault("The holes of the set are not in the order of 1.8 (kind, position, key)")
            for i, h in enumerate(s["holes"]):
                hq = [b["question"] for b in h["blocks"]]
                stray = [x for x in hq if x not in qs]
                if stray:
                    c.fault("The hole holes[%d] blocks a question the set is not of: %s" % (
                        i, json.dumps(stray[0], ensure_ascii=False)))
                elif hq != [x for x in qs if x in hq]:
                    c.fault("The blocks of holes[%d] are not in the engine's order of questions" % i)
    if c.faults:
        return c.faults
    blocked = [x for x in qs if any(x in [b["question"] for b in h["blocks"]] for h in s["holes"])]
    any_incomplete = False
    if c.lst(s["ways"], "the ways of the set"):
        wq = []
        for i, w in enumerate(s["ways"]):
            where = "the ways entry ways[%d]" % i
            if not c.obj(w, where, ("question", "ways", "complete")):
                continue
            wq.append(w["question"])
            if not isinstance(w["complete"], bool):
                c.fault("The complete of %s is not true or false" % where)
            elif not w["complete"]:
                any_incomplete = True
            ways = w["ways"]
            if _nwo(ways):
                reason = ways[NOT_WORKED_OUT]
                if not isinstance(reason, str) or not reason.strip():
                    c.fault("The ways of %s are not worked out and their reason is empty" % where)
                if w["complete"] is True:
                    c.fault("The ways of %s are not worked out, so the entry cannot be complete" % where)
                continue
            if not c.lst(ways, "the ways of %s" % where):
                continue
            blockers = [h["key"] for h in s["holes"] if w["question"] in [b["question"] for b in h["blocks"]]]
            good = True
            for j, way in enumerate(ways):
                if not c.lst(way, "way %d of %s" % (j, where)) or not way:
                    c.fault("Way %d of %s is empty" % (j, where))
                    good = False
                    continue
                if len(set(way)) != len(way):
                    c.fault("Way %d of %s names one hole twice" % (j, where))
                    good = False
                for k in way:
                    if k not in by_key:
                        c.fault("Way %d of %s names a hole that is not in the set" % (j, where))
                        good = False
                    elif k not in blockers:
                        c.fault("Way %d of %s names a hole that does not block the question" % (j, where))
                        good = False
            if not good:
                continue
            for j, way in enumerate(ways):
                if way != sorted(way, key=lambda k: order_key(by_key[k])):
                    c.fault("Way %d of %s is not in the order of 1.8" % (j, where))
            if ways != sorted(ways, key=_way_key(by_key)):
                c.fault("The ways of %s are not in order of size, then position" % where)
            for a in range(len(ways)):
                for b in range(len(ways)):
                    if a != b and set(ways[a]) <= set(ways[b]):
                        c.fault("Way %d of %s holds way %d, so it is not a smallest set" % (b, where, a))
        if wq != blocked:
            c.fault("The ways of the set must have one entry for each blocked question, in the engine's order of "
                    "questions")
    if c.lst(s["limits"], "the limits of the set"):
        for i, n in enumerate(s["limits"]):
            for f in _limit_faults(n, internal):
                c.fault("The limit notice limits[%d]: %s" % (i, f))
            if isinstance(n, dict) and isinstance(n.get("blocks"), list):
                for b in n["blocks"]:
                    if isinstance(b, dict) and b.get("question") not in qs:
                        c.fault("The limit notice limits[%d] blocks a question the set is not of" % i)
    if c.lst(s["not_mapped"], "the not_mapped of the set"):
        for i, x in enumerate(s["not_mapped"]):
            w = "the entry not_mapped[%d]" % i
            if c.obj(x, w, ("from", "said")):
                c.string(x["from"], "the from of %s" % w)
                c.string(x["said"], "the said of %s" % w)
    if not isinstance(s["complete"], bool):
        c.fault("The complete of the set is not true or false")
    elif s["complete"]:
        if s["limits"]:
            c.fault("The set says it is complete and carries a limit notice. A set is complete only where every "
                    "search finished")
        if s["not_mapped"]:
            c.fault("The set says it is complete and has entries not mapped")
        if any_incomplete:
            c.fault("The set says it is complete while a search for ways was cut short")
    else:
        if not s["limits"] and not s["not_mapped"]:
            c.fault("The set reports an unfinished search (complete is false) and carries no limit notice. A set "
                    "with an unfinished search must carry one")
    if any_incomplete and not s["limits"]:
        c.fault("A search for ways was cut short and the set carries no limit notice")
    if c.obj(s["engine"], "the engine of the set", ("name", "version")):
        c.string(s["engine"]["name"], "the name of the engine")
        c.string(s["engine"]["version"], "the version of the engine")
    if "search" in s:
        _search_faults(c, s["search"], qs)
    c.phrases({k: s[k] for k in ("of", "ways", "not_mapped", "engine")}, "the hole set", skip=("ways",))
    return c.faults


def _search_faults(c, x, qs):
    if not c.obj(x, "the search of the set", SEARCH_FIELDS):
        return
    if isinstance(x["calls"], bool) or not isinstance(x["calls"], int) or x["calls"] < 0:
        c.fault("The calls of the search are not a whole number")
    if x["settle"] is not None and x["settle"] not in SETTLE:
        c.fault("The settle of the search is %r, not one of %s or null" % (x["settle"], ", ".join(SETTLE)))
    if c.lst(x["questions"], "the questions of the search"):
        got = []
        for i, e in enumerate(x["questions"]):
            w = "the entry search.questions[%d]" % i
            if c.obj(e, w, ("question", "method")):
                got.append(e["question"])
                if e["method"] is not None and e["method"] not in SEARCH_METHODS:
                    c.fault("The method of %s is %r, not one of %s or null" % (w, e["method"],
                                                                              ", ".join(SEARCH_METHODS)))
        if got != [q for q in qs if q in got] or len(set(got)) != len(got):
            c.fault("The questions of the search are not questions of the set, each once, in the set's order")


def make_set(of, holes, ways, limits, not_mapped, complete, engine, internal=(), search=None):
    """A hole set, with the holes in the order of 1.8 and the ways in the package's order. Raises FormError.

    search, where given, is the record of the search that made the set: {"calls", "settle", "questions": [{"question",
    "method"}]} (specification 17)."""
    holes = sort_holes(_copy(list(holes)))
    by_key = {h.get("key"): h for h in holes if isinstance(h, dict)}
    out_ways = []
    for w in _copy(list(ways)):
        if isinstance(w, dict) and isinstance(w.get("ways"), list) and all(
                isinstance(way, list) and all(k in by_key for k in way) for way in w["ways"]):
            w["ways"] = sorted((sorted(way, key=lambda k: order_key(by_key[k])) for way in w["ways"]),
                               key=_way_key(by_key))
        out_ways.append(w)
    s = {"form": HOLE_SET, "of": _copy(of), "holes": holes, "ways": out_ways,
         "limits": _copy(list(limits)), "not_mapped": _copy(list(not_mapped)),
         "complete": complete, "engine": _copy(engine)}
    if search is not None:
        s["search"] = _copy(search)
    faults = _set_faults(s, internal)
    if faults:
        raise FormError(faults)
    return s


def validate(obj, internal=()):
    """Every fault of a finished hole, a hole set or a limit notice, each a sentence; empty when it is sound."""
    if not isinstance(obj, dict):
        return ["What was given is not an object of the form."]
    form = obj.get("form")
    if form == HOLE_SET:
        return _set_faults(obj, internal)
    if form == LIMIT:
        return _limit_faults(obj, internal)
    return _finished_faults(obj, internal)


def check(obj, internal=()):
    faults = validate(obj, internal)
    if faults:
        raise FormError(faults)
    return obj


def questions_of(hole_set):
    return _set_questions(hole_set["of"]) or []


# --- the JSON Schema, made from the tables above ----------------------------------------------------------------

def _s(t, **kw):
    out = {"type": t}
    out.update(kw)
    return out


def _nwo_schema():
    return {"$ref": "#/$defs/not_worked_out"}


def _field_schemas():
    text = _s("string", minLength=1)
    opt_text = {"anyOf": [text, {"type": "null"}]}
    ref = {"$ref": "#/$defs/statement"}
    refs = _s("array", items=ref)
    blocked = {"$ref": "#/$defs/blocked"}
    member_id = _s("object", properties={"what": {"enum": list(MEMBER_WHAT)},
                                         "piece": opt_text,
                                         "number": {"anyOf": [_s("integer"), text, {"type": "null"}]},
                                         "text": text},
                   required=list(MEMBER_IDENTITY), additionalProperties=False)
    thing_spec = _s("object", properties={"thing": text, "takes": {"enum": list(TAKES)},
                                          "values": _s("array", items=text), "unit": opt_text},
                    required=["thing", "takes", "values", "unit"], additionalProperties=False)
    return {
        "form": {"const": HOLE},
        "about": _s("array", items=text),
        "in": _s("array", minItems=1, items={"$ref": "#/$defs/piece"}),
        "case": {"anyOf": [{"type": "null"}, _s("object", properties={"name": opt_text,
                                                                       "fingerprint": {"$ref": "#/$defs/sha256"}},
                                                 required=["name", "fingerprint"], additionalProperties=False)]},
        "blocks": _s("array", minItems=1, items=blocked),
        "for_whom": {"enum": list(ADDRESSEES)},
        "owner": opt_text,
        "position": _s("array", items={"anyOf": [_s("integer"), _s("string")]}),
        "key": {"$ref": "#/$defs/sha256"},
        "said": _s("object", properties={a: text for a in ADDRESSEES}, required=list(ADDRESSEES),
                   additionalProperties=False),
        "thing": text,
        "takes": {"enum": list(TAKES)},
        "values": _s("array", items=text),
        "unit": opt_text,
        "needed_by": {"anyOf": [refs, _nwo_schema()]},
        "needed_by_blocked": {"anyOf": [_s("array", items=blocked), _nwo_schema()]},
        "each_value": {"anyOf": [_s("array", items=_s("object", properties={
            "value": text, "range": text, "question": text, "outcome": text, "holds": text},
            required=["question", "outcome", "holds"], additionalProperties=False)), _nwo_schema()]},
        "may_be_unknown": {"const": True},
        "standing_wanted": _s("array", items={"enum": list(STANDING)}, uniqueItems=True),
        "grade": {"enum": list(GRADES)},
        "returns": _s("array", minItems=1, items=text, uniqueItems=True),
        "inputs": {"anyOf": [_s("array", items=thing_spec), _nwo_schema()]},
        "definition": {"anyOf": [
            _s("object", properties={"equation": {}}, required=["equation"], additionalProperties=False),
            _s("object", properties={"words": text, "source": ref}, required=["words", "source"],
               additionalProperties=False),
            _s("object", properties={"none": {"const": True}}, required=["none"], additionalProperties=False)]},
        "contract": {"const": CONTRACT},
        "thresholds": {"anyOf": [_s("array", items=_s("object", properties={
            "input": text, "comparison": {"enum": list(COMPARISONS)}, "amount": text, "unit": opt_text,
            "used_by": refs}, required=["input", "comparison", "amount", "unit", "used_by"],
            additionalProperties=False)), _nwo_schema()]},
        "cases": {"anyOf": [_s("array", items=_s("object", properties={
            "name": text, "inputs": _s("object", additionalProperties=_s("string")),
            "expected": {"anyOf": [text, {"type": "null"}]}, "why": text,
            "follows": _s("array", items=_s("object", properties={
                "value": text, "question": text, "outcome": text, "holds": text},
                required=["value", "question", "outcome", "holds"], additionalProperties=False))},
            required=["name", "inputs", "expected", "why", "follows"], additionalProperties=False)), _nwo_schema()]},
        "checks": _s("array", items=_s("object", properties={"check": {"enum": list(CHECKS)}, "said": text},
                                       required=["check"], additionalProperties=False)),
        "target": text,
        "unsettled": {"anyOf": [_s("array", items=_s("object", properties={"thing": text, "value": text},
                                                     required=["thing", "value"], additionalProperties=False)),
                                _nwo_schema()]},
        "examples": {"anyOf": [_s("array", maxItems=2, items=_s("object", additionalProperties=_s("string"))),
                               _nwo_schema()]},
        "form_wanted": {"anyOf": [_s("array", items=_s("object", properties={
            "kind": text, "about": _s("array", items=text), "to": text, "said": text},
            required=["kind", "about", "to", "said"], additionalProperties=False)), _nwo_schema()]},
        "choice": {"anyOf": [{"type": "null"}, _s("object", properties={"readings": _s("array", minItems=2, items=_s(
            "object", properties={"value": text, "text": text, "cites": refs},
            required=["value", "text", "cites"], additionalProperties=False))},
            required=["readings"], additionalProperties=False)]},
        "members": _s("array", minItems=1, items=_s("object", properties={
            "what": {"enum": list(MEMBER_WHAT)}, "piece": opt_text,
            "number": {"anyOf": [_s("integer"), text, {"type": "null"}]}, "text": text,
            "owner": opt_text, "source": opt_text, "firmness": opt_text},
            required=["what", "piece", "number", "text", "owner", "source", "firmness"], additionalProperties=False)),
        "where": {"enum": list(WHERE)},
        "repairs": {"anyOf": [_s("array", items=_s("object", properties={
            "repair": {"enum": list(REPAIRS)}, "member": member_id,
            "other": {"anyOf": [{"type": "null"}, member_id]},
            "changes": {"anyOf": [_s("array", items=_s("object", properties={
                "question": text, "from": text, "to": text}, required=["question", "from", "to"],
                additionalProperties=False)), _nwo_schema()]},
            "said": text}, required=["repair", "member", "other", "changes"], additionalProperties=False)),
            _nwo_schema()]},
        "also": _s("array", items={"enum": list(ADDRESSEES)}, uniqueItems=True),
        "shown_by": _s("array", minItems=1, items=_s("object", properties={
            "question": text, "facts": _s("object", additionalProperties=_s("string")), "outcome": text,
            "holds": text}, required=list(CASE_FIELDS), additionalProperties=False)),
        "time": {"$ref": "#/$defs/time"},
        "meanwhile": {"$ref": "#/$defs/meanwhile"},
        "matter": text,
        "between": _s("array", minItems=2, items=_s("object", properties={
            "option": text, "text": text, "leads_to": {"anyOf": [{"$ref": "#/$defs/rows"}, _nwo_schema()]},
            "bears_on": _s("array", items=_s("object", properties={"what": text, "value": text},
                                             required=["what", "value"], additionalProperties=False))},
            required=["option", "text", "leads_to", "bears_on"], additionalProperties=False)),
        "allowed_by": {"anyOf": [refs, _nwo_schema()]},
        "decider": opt_text,
        "said_choice": _s("object", properties={a: text for a in PARTIES}, required=list(PARTIES),
                          additionalProperties=False),
    }


INSTANT = (r"^[0-9]{4}-[0-9]{2}-[0-9]{2}"
           r"(T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2}))?$")


def _time_schemas():
    """The schemas of the field time (specification 1.10). The schema checks the shape; form.validate() checks that
    each instant is a real date or time, that one hole uses one notation, the order of the ends of a span, and which
    kinds may carry which member."""
    instant = {"$ref": "#/$defs/instant"}
    opt_instant = {"anyOf": [instant, {"type": "null"}]}
    span = _s("object", properties={"from": instant, "until": instant}, required=["from", "until"],
              additionalProperties=False)
    return {
        "instant": _s("string", pattern=INSTANT),
        "rows": _s("array", items=_s("object", properties={"question": _s("string", minLength=1),
                                                           "outcome": _s("string", minLength=1),
                                                           "holds": _s("string", minLength=1)},
                                     required=["question", "outcome", "holds"], additionalProperties=False)),
        "time": _s("object", properties={
            "wanted": {"anyOf": [{"type": "null"}, _s("object", properties={
                "from": opt_instant, "until": opt_instant, "at_close": {"enum": list(times.AT_CLOSE)},
                "if_unfilled": {"anyOf": [{"type": "null"}, {"$ref": "#/$defs/rows"},
                                          {"$ref": "#/$defs/not_worked_out"}]}},
                required=list(times.WANTED_FIELDS), additionalProperties=False)]},
            "true_of": {"anyOf": [{"type": "null"},
                                  _s("object", properties={"at": instant}, required=["at"],
                                     additionalProperties=False),
                                  _s("object", properties={"within": span}, required=["within"],
                                     additionalProperties=False),
                                  _s("object", properties={"throughout": span}, required=["throughout"],
                                     additionalProperties=False)]},
            "good_for": {"anyOf": [{"type": "null"}, _s("object", properties={
                "amount": _s("string", pattern=r"^[1-9][0-9]*$"), "unit": {"enum": list(times.TIME_UNITS)}},
                required=["amount", "unit"], additionalProperties=False)]}},
            required=list(times.TIME_FIELDS), additionalProperties=False),
    }


def _meanwhile_schema():
    """The schema of the field meanwhile (specification 1.11): one of its five shapes. form.validate() also checks
    that a statement is of a piece of the hole's in and that nothing is named twice in stated_in."""
    text = _s("string", minLength=1)
    null = {"type": "null"}
    opt_text = {"anyOf": [text, null]}
    number = {"anyOf": [_s("integer"), text]}
    empty = _s("array", maxItems=0)
    row = _s("object", properties={"what": text, "value": text}, required=["what", "value"],
             additionalProperties=False)
    statement = _s("object", properties={"what": {"const": "statement"}, "piece": text, "number": number, "text": text},
                   required=list(MEMBER_IDENTITY), additionalProperties=False)
    particular = _s("object", properties={"what": {"const": "particular"}, "piece": opt_text,
                                          "number": {"anyOf": [number, null]}, "text": text},
                    required=list(MEMBER_IDENTITY), additionalProperties=False)

    def shape(**props):
        return _s("object", properties=props, required=list(MEANWHILE_FIELDS), additionalProperties=False)

    def rule(ground, rests):
        base = {"what_stands": text, "kept_by": opt_text, "ground": {"const": ground},
                "stated_in": _s("array", minItems=1, items=rests), "bears_on": _s("array", items=row)}
        return [shape(in_fact={"enum": ["so", "not known"]}, instead=null, **base),
                shape(in_fact={"const": "not so"}, instead=opt_text, **base)]

    return {"anyOf": rule(STATED_RULE, {"anyOf": [statement, particular]}) + rule(GENERAL_RULE, statement) + [
        shape(what_stands=text, kept_by=opt_text, ground={"const": BARE_FACT}, stated_in=empty, in_fact={"const": "so"},
              instead=null, bears_on=_s("array", items=row)),
        shape(what_stands=null, kept_by=null, ground=null, stated_in=empty, in_fact={"const": "not known"},
              instead=null, bears_on=empty),
        _nwo_schema()]}


def json_schema():
    """The form as a JSON Schema (Draft 2020-12): a hole of each kind, a limit notice and a hole set."""
    f = _field_schemas()
    text = _s("string", minLength=1)
    defs = {
        "sha256": _s("string", pattern=SHA256.pattern),
        "not_worked_out": _s("object", properties={NOT_WORKED_OUT: text}, required=[NOT_WORKED_OUT],
                             additionalProperties=False),
        "piece": _s("object", properties={"piece": text, "version": {"anyOf": [text, {"type": "null"}]},
                                          "fingerprint": {"$ref": "#/$defs/sha256"}},
                    required=["piece", "version", "fingerprint"], additionalProperties=False),
        "statement": _s("object", properties={"piece": text, "number": {"anyOf": [_s("integer"), text]},
                                              "text": text},
                        required=["piece", "number", "text"], additionalProperties=False),
        "blocked": _s("object", properties={"question": text, "stands": {"enum": list(STANDS)}},
                      required=["question", "stands"], additionalProperties=False),
    }
    defs.update(_time_schemas())
    defs["meanwhile"] = _meanwhile_schema()
    for kind in KINDS:
        props = {}
        for name in COMMON + KIND_FIELDS[kind] + COMPUTED + OPTIONAL_FIELDS.get(kind, ()):
            if name == "kind":
                props[name] = {"const": kind}
            elif name == "needed_by" and kind == "missing rule":
                props[name] = f["needed_by_blocked"]
            elif name == "said" and kind == "choice":
                props[name] = f["said_choice"]
            elif name == "for_whom" and kind == "choice":
                props[name] = {"const": "decider"}
            else:
                props[name] = f[name]
        defs["hole-" + kind.replace(" ", "-")] = _s("object", properties=props,
                                   required=list(COMMON + KIND_FIELDS[kind] + COMPUTED),
                                   additionalProperties=False)
    defs["hole"] = {"anyOf": [{"$ref": "#/$defs/hole-" + k.replace(" ", "-")} for k in KINDS]}
    defs["limit"] = _s("object", properties={
        "form": {"const": LIMIT}, "limit": text,
        "how_far": _s("object", additionalProperties=_s("integer", minimum=0)),
        "remains": {"anyOf": [text, _s("array", minItems=1, items=text)]},
        "next_steps": _s("array", items=_s("object", properties={"step": text,
                                                                 "cost": {"anyOf": [text, {"type": "null"}]}},
                                           required=["step", "cost"], additionalProperties=False)),
        "threshold": {"anyOf": [text, {"type": "null"}]},
        "ends": {"anyOf": [_s("array", minItems=2, maxItems=2, items=text), {"type": "null"}]},
        "width": {"anyOf": [text, {"type": "null"}]},
        "blocks": _s("array", items={"$ref": "#/$defs/blocked"})},
        required=list(LIMIT_FIELDS), additionalProperties=False)
    defs["hole-set"] = _s("object", properties={
        "form": {"const": HOLE_SET},
        "of": {"anyOf": [_s("object", properties={"answer": text}, required=["answer"], additionalProperties=False),
                         _s("object", properties={"questions": _s("array", minItems=1, items=text,
                                                                  uniqueItems=True)},
                            required=["questions"], additionalProperties=False)]},
        "holes": _s("array", items={"$ref": "#/$defs/hole"}),
        "ways": _s("array", items=_s("object", properties={
            "question": text,
            "ways": {"anyOf": [_s("array", items=_s("array", minItems=1, items={"$ref": "#/$defs/sha256"})),
                               {"$ref": "#/$defs/not_worked_out"}]},
            "complete": _s("boolean")}, required=["question", "ways", "complete"], additionalProperties=False)),
        "limits": _s("array", items={"$ref": "#/$defs/limit"}),
        "not_mapped": _s("array", items=_s("object", properties={"from": text, "said": text},
                                           required=["from", "said"], additionalProperties=False)),
        "complete": _s("boolean"),
        "engine": _s("object", properties={"name": text, "version": text}, required=["name", "version"],
                     additionalProperties=False),
        "search": _s("object", properties={
            "calls": _s("integer", minimum=0), "settle": {"enum": list(SETTLE) + [None]},
            "questions": _s("array", items=_s("object", properties={
                "question": text, "method": {"enum": list(SEARCH_METHODS) + [None]}},
                required=["question", "method"], additionalProperties=False))},
            required=list(SEARCH_FIELDS), additionalProperties=False)},
        required=list(SET_FIELDS), additionalProperties=False)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "hole-form/hole-1.schema.json",
        "$comment": "Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE. "
                    "Made by holeform.form.json_schema() from the field tables of form.py. Do not edit it by hand. "
                    "The schema checks the shape of an object. holeform.form.validate() also checks identity, order, "
                    "the separation of holes from limit notices, and the sentences.",
        "title": "The hole format: hole/1, limit/1 and hole-set/1",
        "anyOf": [{"$ref": "#/$defs/hole"}, {"$ref": "#/$defs/limit"}, {"$ref": "#/$defs/hole-set"}],
        "$defs": defs,
    }


def schema_bytes():
    return (json.dumps(json_schema(), indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
