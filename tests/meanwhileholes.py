"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Shared helpers of the tests of what stands meanwhile: a hole of each of the five kinds that lies in the one piece
"deposits", the well-formed examples of the field meanwhile, and the malformed ones with the sentence that refuses each.
"""
import copy

import support
import timeholes as T
from holeform import form

FP = "sha256:" + "11" * 32
DEPOSITS = {"piece": "deposits", "version": "1", "fingerprint": FP}
S3 = {"what": "statement", "piece": "deposits", "number": 3,
      "text": "While the check-out report is missing, the agent holds the deposit."}
S5 = {"what": "statement", "piece": "deposits", "number": 5,
      "text": "While any matter about a deposit is not settled, the agent holds the deposit."}
ORDER = {"what": "particular", "piece": None, "number": None, "text": "Hold the deposit until the report comes."}
STANDS = "the agent holds the deposit"
INSTEAD = "the landlord holds the deposit"
BEARS = [{"what": "the sum", "value": "1,200 pounds"}, {"what": "interest", "value": "none is earned"}]
KIND_FILES = {"missing fact": "fact-written-notice.json", "missing computation": "computation-two-years.json",
              "missing rule": "rule-early-departure.json", "clash": "clash-within-piece.json"}


def field(**changes):
    """A stated rule that the case shows kept, with the members given changed."""
    out = {"what_stands": STANDS, "kept_by": "the agent", "ground": "stated rule", "stated_in": [S3], "in_fact": "so",
           "instead": None, "bears_on": []}
    out.update(changes)
    return copy.deepcopy(out)


def bare(**changes):
    return field(**dict({"ground": "bare fact", "stated_in": []}, **changes))


def nothing(**changes):
    return field(**dict({"what_stands": None, "kept_by": None, "ground": None, "stated_in": [],
                         "in_fact": "not known"}, **changes))


NOT_WORKED_OUT = {"not worked out": "the engine does not look for what stands"}


def well_formed():
    """(name, field) for each of the five shapes, with each in_fact it allows, with and without the other members."""
    out = []
    for g, rests in (("stated rule", [S3]), ("stated rule", [ORDER]), ("stated rule", [S3, ORDER]),
                     ("general rule", [S5]), ("general rule", [S5, S3])):
        name = "%s on %s" % (g, " and ".join("%s %s" % (r["what"], r["number"]) for r in rests))
        for in_fact, instead in (("so", None), ("not so", None), ("not so", INSTEAD), ("not known", None)):
            for kept in ("the agent", None):
                for bears in ([], BEARS):
                    out.append(("%s, %s, %s, %s, %d" % (name, in_fact, instead, kept, len(bears)),
                                field(ground=g, stated_in=rests, in_fact=in_fact, instead=instead, kept_by=kept,
                                      bears_on=bears)))
    for kept in ("the agent", None):
        for bears in ([], BEARS):
            out.append(("bare fact, %s, %d" % (kept, len(bears)), bare(kept_by=kept, bears_on=bears)))
    out.append(("nothing held", nothing()))
    out.append(("not worked out", copy.deepcopy(NOT_WORKED_OUT)))
    return out


def _without(member):
    out = field()
    del out[member]
    return out


NOTHING = "The field meanwhile says that nothing held says what stands, and then says something of it."


def malformed():
    """(name, field, the faults of the field in order, whether a schema can express it)."""
    m = "the field meanwhile"
    out = [("%s is missing" % f, _without(f), ["The field %s is missing from %s." % (f, m)], True)
           for f in form.MEANWHILE_FIELDS]
    limit = {"form": "limit/1"}
    out += [
        ("no object", "the agent holds the deposit", ["The field meanwhile is not an object."], True),
        ("null", None, ["The field meanwhile is not an object."], True),
        ("an unknown member", field(since="2027-01-04"),
         ["The field meanwhile has a field since that the form does not have."], True),
        ("a ground of another value", field(ground="custom"),
         ['The ground of the field meanwhile is "custom". It is one of "stated rule", "general rule" and '
          '"bare fact".'], True),
        ("a ground and nothing that stands", field(what_stands=None),
         ["The field meanwhile gives a ground and does not say what stands."], True),
        ("what stands and no ground", field(ground=None),
         ["The field meanwhile says what stands and gives no ground. Where no statement says that it is to stand, "
          'the ground is "bare fact".'], True),
        ("bare fact that rests on something", bare(stated_in=[S3]),
         ["The field meanwhile stands on bare fact and names something it rests on. What a statement supports is a "
          "stated rule or a general rule."], True),
        ("a stated rule that rests on nothing", field(stated_in=[]),
         ['The field meanwhile gives the ground "stated rule" and names nothing it rests on.'], True),
        ("a general rule that rests on nothing", field(ground="general rule", stated_in=[]),
         ['The field meanwhile gives the ground "general rule" and names nothing it rests on.'], True),
        ("a general rule that rests on a particular", field(ground="general rule", stated_in=[S5, ORDER]),
         ["The field meanwhile gives a general rule that rests on a particular of the case. An order given in the "
          "case is a stated rule."], True),
        ("a statement of a piece that is not in in", field(stated_in=[dict(S3, piece="tenancies")]),
         ["The reference stated_in[0] of the field meanwhile names the piece tenancies, which is not in the hole's "
          "field in."], False),
        ("a particular of a piece that is not in in", field(stated_in=[dict(ORDER, piece="tenancies")]),
         ["The reference stated_in[0] of the field meanwhile names the piece tenancies, which is not in the hole's "
          "field in."], False),
        ("a statement without its number", field(stated_in=[dict(S3, number=None)]),
         ["The number of the reference stated_in[0] of the field meanwhile is not an integer or a non-empty string."],
         True),
        ("a statement without its piece", field(stated_in=[dict(S3, piece=None)]),
         ["The piece of the reference stated_in[0] of the field meanwhile is not a string."], True),
        ("a reference to a report", field(stated_in=[dict(S3, what="report")]),
         ['The what of the reference stated_in[0] of the field meanwhile is "report". It is one of "statement" and '
          '"particular".'], True),
        ("a reference with another member", field(stated_in=[dict(S3, owner="Dana Levi")]),
         ["The reference stated_in[0] of the field meanwhile has a field owner that the form does not have."], True),
        ("a statement named twice", field(stated_in=[S3, S3]),
         ["The field meanwhile names statement 3 of deposits twice among what it rests on."], False),
        ("a particular named twice", field(stated_in=[ORDER, S3, ORDER]),
         ['The field meanwhile names the particular "Hold the deposit until the report comes." twice among what it '
          "rests on."], False),
        ("bare fact that the case shows otherwise", bare(in_fact="not so"),
         ['The field meanwhile stands on bare fact, and bare fact is what the case shows. Its in_fact is "not so".'],
         True),
        ("bare fact that the case does not show", bare(in_fact="not known"),
         ['The field meanwhile stands on bare fact, and bare fact is what the case shows. Its in_fact is '
          '"not known".'], True),
        ("nothing held, and so in fact", nothing(in_fact="so"), [NOTHING], True),
        ("nothing held, and kept by someone", nothing(kept_by="the agent"), [NOTHING], True),
        ("nothing held, and something instead", nothing(instead=INSTEAD), [NOTHING], True),
        ("nothing held, and something held about it", nothing(bears_on=BEARS), [NOTHING], True),
        ("nothing held, and something it rests on", nothing(stated_in=[S3]), [NOTHING], True),
        ("instead where the case shows it", field(instead=INSTEAD),
         ['The field meanwhile gives instead without "not so"; it is given only where the case shows otherwise.'],
         True),
        ("instead where the case does not say", field(in_fact="not known", instead=INSTEAD),
         ['The field meanwhile gives instead without "not so"; it is given only where the case shows otherwise.'],
         True),
        ("instead on bare fact", bare(instead=INSTEAD),
         ['The field meanwhile gives instead without "not so"; it is given only where the case shows otherwise.'],
         True),
        ("an in_fact of another value", field(in_fact="unknown"),
         ['The in_fact of the field meanwhile is "unknown". It is one of "so", "not so" and "not known".'], True),
        ("an in_fact that is null", field(in_fact=None),
         ['The in_fact of the field meanwhile is null. It is one of "so", "not so" and "not known".'], True),
        ("an empty what_stands", field(what_stands=""),
         ["The what_stands of the field meanwhile is an empty string."], True),
        ("an empty kept_by", field(kept_by=""), ["The kept_by of the field meanwhile is an empty string."], True),
        ("an empty instead", field(in_fact="not so", instead=""),
         ["The instead of the field meanwhile is an empty string."], True),
        ("a stated_in that is no list", field(stated_in=S3), ["The stated_in of the field meanwhile is not a list."],
         True),
        ("a bears_on that is no list", field(bears_on="the sum"),
         ["The bears_on of the field meanwhile is not a list."], True),
        ("a row of bears_on of another shape", field(bears_on=[{"what": "the sum"}]),
         ["The field value is missing from bears_on[0] of the field meanwhile."], True),
        ("a row of bears_on with an empty value", field(bears_on=[{"what": "the sum", "value": ""}]),
         ["The value of bears_on[0] of the field meanwhile is an empty string."], True),
        ("a float", field(bears_on=[{"what": "the sum", "value": 1.5}]),
         ["The value at meanwhile.bears_on[0].value is a float (1.5). The format has no floats, and an exact number "
          "is written as a string."], True),
        ("a reason that is empty", {"not worked out": " "},
         ["The field meanwhile is not worked out and its reason is empty."], False),
        ("a reason that is no string", {"not worked out": 3},
         ["The field meanwhile is not worked out, and its reason is not a string."], True),
        ("a reason beside other members", dict(field(), **NOT_WORKED_OUT),
         ["The field meanwhile is not worked out but carries other fields beside its reason."], True),
        ("a reason that says the engine stopped", {"not worked out": "the search was cut short"},
         ['The field meanwhile gives a limit that was reached as its reason ("the search was cut short"). A hole '
          "says that the engine finished looking, and a limit that was reached is reported in a limit notice."],
         False),
        ("a limit notice as the reason", {"not worked out": limit},
         ["The hole carries a limit notice inside it. A hole says that the engine finished looking, and a limit that "
          "was reached is reported in a limit notice of the set."], True),
    ]
    return [(n, copy.deepcopy(f), faults, seen) for n, f, faults, seen in out]


def _in_deposits(obj, was):
    """The raw hole with each piece it names called deposits, so that every kind lies in one piece."""
    if isinstance(obj, dict):
        return {k: "deposits" if k == "piece" and v in was else _in_deposits(v, was) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_in_deposits(v, was) for v in obj]
    return obj


def raw(kind="missing fact", meanwhile=None, t=None):
    """A hole of the kind as an engine gives it, in the one piece deposits, with the field and the time given."""
    r = T.choice() if kind == "choice" else support.raw_hole(KIND_FILES[kind])
    r = _in_deposits(r, {p["piece"] for p in r["in"]})
    r["in"] = [copy.deepcopy(DEPOSITS)]
    r = T.with_time(r, t)
    if meanwhile is not None:
        r["meanwhile"] = copy.deepcopy(meanwhile)
    return r


def hole(kind="missing fact", meanwhile=None, t=None):
    return form.finish(raw(kind, meanwhile, t))


def refused(r, internal=()):
    try:
        form.finish(r, internal)
    except form.FormError as e:
        return e.faults
    return []
