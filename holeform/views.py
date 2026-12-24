"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Views built from holes (specification 5). The interface of a piece over a set of questions is given as a table, a
JSON Schema and a list of tools, all made from one list of rows. The readiness report counts what still blocks each
question. Each view is a pure function of a hole set and, for readiness, a ledger. No view calls the engine, and
each prints the two limitations.

A view names a hole by the piece's phrases and, within one listing, by its ordinal. Keys and positions are not
printed.
"""
import re

from . import LIMITS, form, times, words

SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"


NOTHING_HELD = "nothing held"


class ViewError(ValueError):
    pass


# --- the interface (5.1) --------------------------------------------------------------------------------------

def property_name(phrase):
    """Lower case, runs of other characters to one underscore, no underscore at either end."""
    name = re.sub(r"[^a-z0-9]+", "_", phrase.lower()).strip("_")
    return name or "fact"


def _takes_words(x):
    if x["takes"] == "an amount":
        return "an amount" + words.in_unit(x.get("unit"))
    if x["takes"] == "one of":
        return "one of %s" % words.join([words.q(v) for v in x["values"]], "or")
    return "so or not so"


def rows(hole_set):
    """The facts a host must supply, one row each, in the order of the holes (1.8), from one source."""
    form.check(hole_set)
    for h in hole_set["holes"]:
        if h["case"] is not None:
            raise ViewError("The interface is made from a hole set with no case. This set holds a hole of a case.")
    questions = form.questions_of(hole_set)
    out, by_thing = [], {}

    def add(thing, spec, needed_by, blocks, worked_out_from):
        if thing in by_thing:
            row = by_thing[thing]
            for r in needed_by:
                if r not in row["needed_by"]:
                    row["needed_by"].append(r)
            for q in blocks:
                if q not in row["questions"]:
                    row["questions"].append(q)
            row["questions"] = [q for q in questions if q in row["questions"]]
            for w in worked_out_from:
                if w not in row["worked_out_from"]:
                    row["worked_out_from"].append(w)
            return
        row = {"fact": thing, "takes": spec["takes"], "values": list(spec["values"]), "unit": spec["unit"],
               "needed_by": list(needed_by), "questions": [q for q in questions if q in blocks],
               "supplied_by": "holder of the case", "worked_out_from": list(worked_out_from)}
        by_thing[thing] = row
        out.append(row)

    for h in hole_set["holes"]:
        blocks = [b["question"] for b in h["blocks"]]
        nb = h["needed_by"] if isinstance(h.get("needed_by"), list) and h["kind"] != "missing rule" else []
        if h["kind"] == "missing fact":
            add(h["thing"], h, nb, blocks, [])
        elif h["kind"] == "missing computation" and h["grade"] in (1, 2) and isinstance(h["inputs"], list):
            for x in h["inputs"]:
                add(x["thing"], x, nb, blocks, [h["thing"]])
    names, used = [], set()
    for row in out:
        base = property_name(row["fact"])
        name, n = base, 1
        while name in used:
            n += 1
            name = "%s_%d" % (base, n)
        used.add(name)
        names.append(name)
        row["name"] = name
        row["needed"] = ("for every question" if row["questions"] == questions else
                         "for %s" % words.join([words.q(q) for q in row["questions"]]))
    return out


def _description(row):
    parts = ["The fact %s takes %s." % (words.q(row["fact"]), _takes_words(row))]
    if row["needed_by"]:
        parts.append(words.stop("It is needed by %s" % words.join([words.statement(r) for r in row["needed_by"]])))
    if row["worked_out_from"]:
        parts.append(words.stop("It is used to work out %s" % words.join([words.q(t) for t in row["worked_out_from"]])))
    parts.append(words.stop("It is needed %s" % row["needed"]))
    parts.append("A holder of the case who does not know it may say so.")
    return " ".join(parts)


def _property(row):
    p = {"title": row["fact"], "description": _description(row), "type": "string"}
    if row["takes"] == "an amount":
        if row["unit"]:
            p["x-unit"] = row["unit"]
    else:
        p["enum"] = list(row["values"])
    return p


def interface(hole_set):
    """The interface as a table, a JSON Schema (Draft 2020-12) and a list of tools, made from one list of rows."""
    rs = rows(hole_set)
    table = [{"fact": r["fact"], "takes": _takes_words(r),
              "needed_by": ["statement %s of %s: %s" % (r2["number"], r2["piece"], r2["text"])
                            for r2 in r["needed_by"]],
              "for the questions": list(r["questions"]), "needed": r["needed"], "supplied by": r["supplied_by"],
              "worked out from": list(r["worked_out_from"])} for r in rs]
    schema = {
        "$schema": SCHEMA_DIALECT,
        "title": "The facts a host must supply",
        "description": "The schema has one property for each fact. No property is required, because the holder of "
                       "the case may not know a fact. " + " ".join(LIMITS),
        "type": "object",
        "properties": {r["name"]: _property(r) for r in rs},
        "additionalProperties": False,
        "x-order": [r["name"] for r in rs],
        "x-needed-for": {r["name"]: list(r["questions"]) for r in rs},
        "x-limits": list(LIMITS),
    }
    tools = [{"name": r["name"], "description": "Fetch this fact from the holder of the case. " + _description(r),
              "inputSchema": {"type": "object", "properties": {r["name"]: _property(r)},
                              "additionalProperties": False}} for r in rs]
    return {"table": table, "schema": schema, "tools": tools, "limits": list(LIMITS)}


def interface_text(hole_set):
    view = interface(hole_set)
    n = len(view["table"])
    lines = ["A host must supply %d %s." % (n, "fact" if n == 1 else "facts"), ""]
    for i, row in enumerate(view["table"], 1):
        lines.append("%d. %s" % (i, row["fact"]))
        lines.append("   Takes: %s." % row["takes"])
        if row["needed_by"]:
            lines.append(words.stop("   Needed by: %s" % "; ".join(row["needed_by"])))
        if row["worked out from"]:
            lines.append(words.stop("   Used to work out: %s" % "; ".join(row["worked out from"])))
        lines.append(words.stop("   For the questions: %s" % "; ".join(row["for the questions"])))
        lines.append(words.stop("   Needed %s" % row["needed"]))
        lines.append("   Supplied by: the %s." % row["supplied by"])
    lines += ["", "Limitations"] + ["- %s" % x for x in LIMITS]
    return "\n".join(lines) + "\n"


# --- the readiness report (5.2) ---------------------------------------------------------------------------------

def rank(hole_set):
    """Holes ranked for the next filling: by the questions each settles alone, then by the questions it lies on a
    way to settling, then in the order of 1.8."""
    singles, on_way = {}, {}
    for w in hole_set["ways"]:
        if not isinstance(w["ways"], list):
            continue
        for k in {k for way in w["ways"] for k in way}:
            on_way[k] = on_way.get(k, 0) + 1
        for k in {way[0] for way in w["ways"] if len(way) == 1}:
            singles[k] = singles.get(k, 0) + 1
    holes = hole_set["holes"]
    order = {h["key"]: i for i, h in enumerate(holes)}
    return sorted(holes, key=lambda h: (-singles.get(h["key"], 0), -on_way.get(h["key"], 0), order[h["key"]])), \
        singles, on_way


def _standings(holes, at, on):
    """Where each hole stands in time at the present moment: at for holes in dates and times, on for holes in dates.
    None where no moment is given."""
    if at is None and on is None:
        return None
    if at is not None and times.notation(at) != times.DATE_TIME:
        raise ViewError("The moment at is %r, which is not a date and time with its offset." % (at,))
    if on is not None and times.notation(on) != times.DATE:
        raise ViewError("The date on is %r, which is not a calendar date (YYYY-MM-DD)." % (on,))
    out = {}
    for h in holes:
        own = times.notation_of(h)
        w = (times.time_of(h) or {}).get("wanted")
        if w is None or own is None:
            out[h["key"]] = "wanted"
            continue
        now = on if own == times.DATE else at
        if now is None:
            raise ViewError("The hole set holds a hole whose span is in %s, and %s was not given." % (
                "dates" if own == times.DATE else "dates and times", "on" if own == times.DATE else "at"))
        out[h["key"]] = times.standing(h, now)
    return out


def readiness(hole_set, ledger=None, since=0, at=None, on=None):
    """The readiness report of a hole set: counts, questions, the next filling, ready, the trail and the two
    limitations. With the present moment given (at, a date and time; on, a date), each hole is named with where it
    stands in time, the counts gain the holes not yet wanted, late and lapsed, and the part due lists the holes with
    an until. Where a hole carries meanwhile, the counts gain the grounds, and the part meanwhile lists what stands
    (specification 5.2).

    >>> stands = {"what_stands": "the parcel stays here", "kept_by": None, "ground": "bare fact", "stated_in": [],
    ...           "in_fact": "so", "instead": None, "bears_on": []}
    >>> from holeform import find
    >>> wanted = {"from": None, "until": "2027-03-05", "at_close": "lapses", "if_unfilled": []}
    >>> holes = find.facts(lambda f: {"so": "yes", "not so": "no"}.get(f.get("it is paid")),
    ...                   [{"name": "it is paid", "takes": "so or not so"}], "Is it sent?", piece="dispatch",
    ...                   time={"it is paid": {"wanted": wanted, "true_of": None, "good_for": None}},
    ...                   meanwhile={"it is paid": stands})
    >>> report = readiness(holes, on="2027-03-06")
    >>> report["due"][0]["until"], report["due"][0]["stands"]
    ('2027-03-05', 'lapsed')
    >>> report["counts"]["meanwhile"]["bare fact"], report["meanwhile"][0]["what_stands"]
    (1, 'the parcel stays here')
    """
    form.check(hole_set)
    holes = hole_set["holes"]
    questions = form.questions_of(hole_set)
    names = dict(zip([h["key"] for h in holes], words.listed(holes)))
    present = {h["kind"] for h in holes}
    kinds = [k for k in form.KINDS if k != "choice" or k in present]
    parties = list(form.ADDRESSEES) + (["decider"] if "choice" in present else [])
    counts = {"by kind": {k: sum(1 for h in holes if h["kind"] == k) for k in kinds},
              "by party": {a: sum(1 for h in holes if h["for_whom"] == a) for a in parties},
              "limit notices": len(hole_set["limits"]),
              "not mapped": len(hole_set["not_mapped"])}
    standings = _standings(holes, at, on)
    if standings is not None:
        counts["in time"] = {s: sum(1 for h in holes if standings[h["key"]] == s)
                             for s in ("not yet wanted", "late", "lapsed")}
    qrows = []
    for q in questions:
        blocking = [h for h in holes if q in [b["question"] for b in h["blocks"]]]
        blockers = [names[h["key"]] for h in blocking]
        limits = [n["limit"] for n in hole_set["limits"] if q in [b["question"] for b in n["blocks"]]]
        state = "not reached" if limits else "blocked" if blockers else "ready"
        row = {"question": q, "stands": state, "holes": blockers, "limits": limits}
        if standings is not None:
            row["in time"] = [standings[h["key"]] for h in blocking]
        qrows.append(row)
    ranked, singles, on_way = rank(hole_set)
    if standings is not None:
        ranked = [h for h in ranked if standings[h["key"]] in ("wanted", "late")]
    exact = all(w["complete"] for w in hole_set["ways"])
    nxt = None
    if ranked:
        top = ranked[0]
        if hole_set["limits"]:
            said = ("The hole set carries a limit notice. The ranking rests on what was found before the search "
                    "stopped, and no filling is named as the best.")
        elif exact:
            said = "No other single filling would settle more questions."
        else:
            said = "The search for ways was not complete for every question. The ranking is therefore approximate."
        nxt = {"hole": names[top["key"]], "to": top["for_whom"],
               "settles alone": singles.get(top["key"], 0), "on a way to": on_way.get(top["key"], 0),
               "exact": exact, "limited": bool(hole_set["limits"]), "said": said}
    ready = (not holes and not hole_set["limits"] and hole_set["complete"] and not hole_set["not_mapped"])
    trail = []
    if ledger is not None:
        for e in ledger.entries[since:]:
            if e["closes"] or e["opens"]:
                trail.append({"entry": e["entry"], "kind": e["kind"], "closed": len(e["closes"]),
                              "opened": len(e["opens"]),
                              "by": (e["confirmed_by"] or {}).get("name") or e["proposed_by"].get("name"),
                              "when": e["when"]})
    out = {"counts": counts, "questions": qrows, "next": nxt, "ready": ready, "trail": trail,
           "limits": list(LIMITS)}
    if standings is not None:
        out["due"] = _due(holes, names, standings)
    if any("meanwhile" in h for h in holes):
        out["meanwhile"] = _meanwhile(holes, names)
        counts["meanwhile"] = _meanwhile_counts(holes)
    return out


def _meanwhile_state(m):
    """The ground of a field meanwhile, or that nothing is held, or that it is not worked out."""
    return form.NOT_WORKED_OUT if words.nwo(m) else NOTHING_HELD if m["ground"] is None else m["ground"]


def _meanwhile_counts(holes):
    ms = [h["meanwhile"] for h in holes if "meanwhile" in h]
    counts = {s: sum(1 for m in ms if _meanwhile_state(m) == s)
              for s in form.GROUNDS + (NOTHING_HELD, form.NOT_WORKED_OUT)}
    counts["not so in fact"] = sum(1 for m in ms if m.get("in_fact") == "not so")
    return counts


def _meanwhile(holes, names):
    """The holes that carry meanwhile: those whose case shows otherwise, then nothing held, bare fact, general rule,
    stated rule and not worked out, each in the order of the set. The four members are null where not worked out."""
    order = (NOTHING_HELD, form.BARE_FACT, form.GENERAL_RULE, form.STATED_RULE, form.NOT_WORKED_OUT)
    listed = [h for h in holes if "meanwhile" in h]
    listed.sort(key=lambda h: (h["meanwhile"].get("in_fact") != "not so",
                               order.index(_meanwhile_state(h["meanwhile"]))))
    return [dict({"hole": names[h["key"]], "to": h["for_whom"]},
                 **{f: h["meanwhile"].get(f) for f in ("what_stands", "kept_by", "ground", "in_fact")})
            for h in listed]


def _due(holes, names, standings):
    """The holes that carry an until, soonest first: those in dates, then those in dates and times, each in order of
    until and then in the order of the set."""
    rows = []
    for i, h in enumerate(holes):
        w = (times.time_of(h) or {}).get("wanted")
        if w is None or w["until"] is None:
            continue
        kind, value, _ = times.parse(w["until"])
        rows.append(((0 if kind == times.DATE else 1, value, i),
                     {"hole": names[h["key"]], "to": h["for_whom"], "until": w["until"],
                      "at close": w["at_close"], "stands": standings[h["key"]]}))
    return [r for _, r in sorted(rows, key=lambda x: x[0])]


def _meanwhile_words(m):
    if m["what_stands"] is None:
        return "not worked out" if m["in_fact"] is None else "nothing held says what stands"
    parts = [m["what_stands"]]
    if m["kept_by"] is not None:
        parts.append("%skept so by %s" % ("" if m["in_fact"] == "so" else "to be ", m["kept_by"]))
    parts.append(m["ground"])
    if m["ground"] != form.BARE_FACT:
        parts.append({"so": "so in fact", "not so": "not so in fact",
                      "not known": "the case does not say whether it does"}[m["in_fact"]])
    return "; ".join(parts)


def _holes(n):
    return "1 hole" if n == 1 else "%d holes" % n


def readiness_text(hole_set, ledger=None, since=0, at=None, on=None):
    r = readiness(hole_set, ledger, since, at, on)
    c = r["counts"]
    lines = ["Readiness: %s." % ("ready" if r["ready"] else "not ready"), "",
             "Holes by kind: %s." % "; ".join("%s %d" % (k, n) for k, n in c["by kind"].items()),
             "Holes by party: %s." % "; ".join("the %s %d" % (k, n) for k, n in c["by party"].items()),
             "Limit notices: %d. Not mapped: %d." % (c["limit notices"], c["not mapped"])]
    if "in time" in c:
        lines.append("Holes in time: %s." % "; ".join("%s %d" % (k, n) for k, n in c["in time"].items()))
    if "meanwhile" in c:
        lines.append("What stands meanwhile: %s." % "; ".join("%s %d" % (k, n) for k, n in c["meanwhile"].items()))
    lines.append("")
    for row in r["questions"]:
        lines.append("%s: %s" % (row["stands"][0].upper() + row["stands"][1:], row["question"]))
        for i, h in enumerate(row["holes"]):
            if "in time" in row and row["in time"][i] != "wanted":
                h = "%s (%s)" % (h, row["in time"][i])
            lines.append(words.stop("   Blocked by %s" % h))
        for x in row["limits"]:
            lines.append("   Limit reached: %s" % x)
    if r["next"]:
        n = r["next"]
        lines += ["", "%s: %s, from the %s. %s" % ("First in the ranking" if n["limited"] else "Next filling",
                                                   n["hole"], n["to"], n["said"])]
    if r.get("due"):
        lines += ["", "Due, soonest first:"]
        for d in r["due"]:
            lines.append("- %s, from the %s, by %s (%s; at the close it %s)." % (
                d["hole"], d["to"], d["until"], d["stands"], d["at close"]))
    if r.get("meanwhile"):
        lines += ["", "What stands while each is open:"]
        for m in r["meanwhile"]:
            lines.append(words.stop("- %s, from the %s: %s" % (m["hole"], m["to"], _meanwhile_words(m))))
    if r["trail"]:
        lines.append("")
    for t in r["trail"]:
        lines.append("At %s the %s entry for a %s from %s closed %s and opened %s." % (
            t["when"], t["entry"], t["kind"], t["by"], _holes(t["closed"]), _holes(t["opened"])))
    lines += ["", "Limitations"] + ["- %s" % x for x in LIMITS]
    return "\n".join(lines) + "\n"
