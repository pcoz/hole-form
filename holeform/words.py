"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The fixed sentences (specification 5.3). Each hole gets one paragraph for each of the three addressees, made from
the templates held here and the phrases that come from the engine. A choice gets a fourth paragraph, for the decider.
A hole that carries time gains the sentences of its time (specification 1.10), and one that carries meanwhile the
sentences of what stands while it is open (specification 1.11).

Three rules hold for every sentence made here.
1. A hole is put in the addressee's own terms: the statements of theirs it touches, what it bears on for them, and
   what they would expect either way.
2. Where a hole cannot be put in an addressee's terms, the sentence says "This asks nothing of you." and tells them
   what someone else has been asked.
3. A sentence holds no key, no position, and nothing else the hole carries for programs. The functions here do not
   read the fields key and position.
"""

import re

ADDRESSEES = ("owner", "holder of the case", "developer")
PARTIES = ADDRESSEES + ("decider",)
NOTHING = "This asks nothing of you."
LONG = 5          # more rows than this for one question are said in groups (specification 18)
LONG_LIST = 12    # more values than this are counted when a fact's values are named
RUN = 3           # a run of at least this many amounts with one outcome is said as a run
EXACTLY = re.compile(r"^exactly (\S+)$")

CHECK_SAID = {
    "same again": "Called twice on the same case, the function returns the same result.",
    "inputs only": "The function reads only the declared inputs. An input that is not declared does not change the "
                   "result.",
    "missing input": "With each input withheld in turn, the function returns cannot tell and names that input.",
    "threshold side": "At each threshold, the cases under, at and over it fall on the sides the statement names.",
    "one change": "When one input varies and the others stay fixed, the value changes only where a declared "
                  "threshold is crossed.",
    "no clash": "No case's value clashes with anything held.",
}

ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
            "eleventh", "twelfth")


def ordinal(i):
    """The ordinal of place i, counted from 1, in words for the first twelve."""
    if 1 <= i <= len(ORDINALS):
        return ORDINALS[i - 1]
    tail = "th" if 10 <= i % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(i % 10, "th")
    return "%d%s" % (i, tail)


def q(text):
    return '"%s"' % text


def join(items, last="and"):
    items = list(items)
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return "%s %s %s" % (", ".join(items[:-1]), last, items[-1])


def stop(text):
    """The text ended with a full stop, unless it already ends with its own stop (".", "?" or "!"), inside or outside
    closing quotation marks. A statement's text or a question at the end of a sentence ends the sentence."""
    bare = text.rstrip('"')
    return text if bare.endswith((".", "?", "!")) else text + "."


def sentence(text):
    text = text.strip()
    if not text:
        return ""
    return stop(text[0].upper() + text[1:])


def para(*sentences):
    return " ".join(s for s in (sentence(x) for x in sentences) if s)


def number_words(n):
    return str(n)


def plural(unit):
    """The plural of a unit declared in the singular: "dollar" gives "dollars", "inch" gives "inches"."""
    if unit.endswith(("s", "x", "z", "ch", "sh")):
        return unit + "es"
    if unit.endswith("y") and len(unit) > 1 and unit[-2] not in "aeiou":
        return unit[:-1] + "ies"
    return unit + "s"


def amount(text, unit):
    """An amount with its unit: the unit in the singular for exactly "1", and in the plural otherwise."""
    if not unit:
        return text
    return "%s %s" % (text, unit if text.strip() in ("1", "-1") else plural(unit))


def in_unit(unit):
    return " in %s" % plural(unit) if unit else ""


def statement(ref):
    return "statement %s of %s: %s" % (number_words(ref["number"]), ref["piece"], q(ref["text"]))


def member(m):
    what = m["what"]
    if what == "statement":
        return statement(m)
    text = q(m["text"])
    if what == "particular":
        return "the particular %s%s" % (text, " from %s" % m["source"] if m.get("source") else "")
    if what == "report":
        return "the report %s%s" % (text, " from %s" % m["source"] if m.get("source") else "")
    if m.get("piece") is not None and m.get("number") is not None:
        return "the supposition %s, statement %s of %s" % (text, number_words(m["number"]), m["piece"])
    return "the supposition %s" % text


def nwo(value):
    return isinstance(value, dict) and set(value) == {"not worked out"}


def questions_of(blocks):
    return [b["question"] for b in blocks]


def needed_for(blocks):
    qs = questions_of(blocks)
    if not qs:
        return ""
    word = "question" if len(qs) == 1 else "questions"
    stands = [b["stands"] for b in blocks]
    tail = ""
    if "supposed" in stands or "leaning" in stands:
        tail = " An answer was given to %s, and it rests on something not held." % join(
            [q(b["question"]) for b in blocks if b["stands"] in ("supposed", "leaning")])
    return stop("It is needed for the %s %s" % (word, join([q(x) for x in qs]))) + tail


def case_words(hole):
    case = hole.get("case")
    pieces = join([p["piece"] for p in hole["in"]])
    if case is None:
        return "This concerns any case put to %s." % pieces
    if case.get("name"):
        return "This concerns the case %s under %s." % (q(case["name"]), pieces)
    return "This concerns one case under %s." % pieces


def statements_list(refs, lead):
    if nwo(refs):
        return stop("Which statements read it is not worked out: %s" % refs["not worked out"])
    if not refs:
        return ""
    return stop("%s %s" % (lead, join([statement(r) for r in refs])))


# --- a missing fact -------------------------------------------------------------------------------------------

def _fact_ask(h):
    thing = h["thing"]
    if h["takes"] == "so or not so":
        return "Is it so or not so that %s?" % thing
    if h["takes"] == "one of":
        vs = h["values"]
        if len(vs) > LONG_LIST:
            return "Which value holds for %s? It is one of %d values, from %s to %s." % (thing, len(vs), q(vs[0]),
                                                                                       q(vs[-1]))
        return "Which of these holds for %s: %s?" % (thing, join([q(v) for v in vs], "or"))
    return "What is %s%s? Please give it as an exact number written out." % (thing, in_unit(h.get("unit")))


def _lead(row, unit):
    """The value or range of a row in words, with the unit where the range is an exact amount."""
    if "range" not in row:
        return q(row["value"])
    m = EXACTLY.match(row["range"])
    return "exactly %s" % amount(m.group(1), unit) if m else row["range"]


def _said_row(lead, row):
    return "If it is %s, the answer to %s is %s (%s)." % (lead, q(row["question"]), q(row["outcome"]),
                                                          row["holds"])


def _open(row):
    return row["outcome"] == "not settled" and row["holds"] == "still open"


def _grouped(rows, unit, amount_rows):
    """The rows of one question in groups: each outcome once, with its values, and the values that leave the
    question open as a count. Runs of amounts with one outcome are said by their first and last amount."""
    question = rows[0]["question"]
    open_rows = [r for r in rows if _open(r)]
    out = []
    groups = {}
    for r in rows:
        if not _open(r):
            groups.setdefault((r["outcome"], r["holds"]), []).append(r)
    for (outcome, holds), members in sorted(groups.items(), key=lambda kv: rows.index(kv[1][0])):
        parts = []
        i = 0
        while i < len(members):
            j = i
            while amount_rows and j + 1 < len(members) and rows.index(members[j + 1]) == rows.index(members[j]) + 1:
                j += 1
            run = members[i:j + 1]
            if len(run) >= RUN:
                parts.append("any of the %d amounts tried from %s to %s" % (len(run), _lead(run[0], unit),
                                                                          _lead(run[-1], unit)))
                i = j + 1
            else:
                parts.append(_lead(members[i], unit))
                i += 1
        out.append(_said_row(join(parts, "or"), {"question": question, "outcome": outcome, "holds": holds}))
    if open_rows:
        n = len(open_rows)
        if len(open_rows) == len(rows):
            out.append("With any of its %d values, the answer to %s is not settled (still open)." % (n, q(question)))
        else:
            out.append("With any of the other %d %s, the answer to %s is not settled (still open)." % (
                n, "value" if n == 1 else "values", q(question)))
    return out


def _each_value(h):
    ev = h["each_value"]
    if nwo(ev):
        return "What each value would settle is not worked out: %s." % ev["not worked out"]
    unit = h.get("unit")
    by_question = {}
    for row in ev:
        by_question.setdefault(row["question"], []).append(row)
    out = []
    for question, rows in by_question.items():
        if len(rows) > LONG:
            out.extend(_grouped(rows, unit, h["takes"] == "an amount"))
        else:
            out.extend(_said_row(_lead(row, unit), row) for row in rows)
    return " ".join(out)


def _standing(h):
    want = h["standing_wanted"]
    if want == ["source", "firmness"]:
        return "Please say where the answer comes from and how firm it is."
    if want == ["source"]:
        return "Please say where the answer comes from."
    if want == ["firmness"]:
        return "Please say how firm the answer is."
    return ""


def _fact(h):
    holder = para(_fact_ask(h), case_words(h), needed_for(h["blocks"]), _each_value(h),
                  "You may answer that it is not known" if h["may_be_unknown"] else "",
                  "The hole then stays open" if h["may_be_unknown"] else "",
                  _standing(h))
    short = "the holder of the case has been asked for a fact: %s" % h["thing"]
    owner = para(NOTHING, short, statements_list(h["needed_by"], "It is read by your"),
                 needed_for(h["blocks"]))
    developer = para(NOTHING, short)
    return {"owner": owner, "holder of the case": holder, "developer": developer}


# --- a missing computation ------------------------------------------------------------------------------------

def _inputs(h):
    inputs = h["inputs"]
    if nwo(inputs):
        return "What it is worked out from is not worked out: %s." % inputs["not worked out"]
    if not inputs:
        return "It is worked out from no input of the case."
    parts = []
    for i in inputs:
        if i["takes"] == "an amount":
            parts.append("%s (an amount%s)" % (q(i["thing"]), in_unit(i.get("unit"))))
        elif i["takes"] == "one of":
            parts.append("%s (one of %s)" % (q(i["thing"]), join([q(v) for v in i["values"]], "or")))
        else:
            parts.append("%s (so or not so)" % q(i["thing"]))
    return "It works from %s." % join(parts)


def _thresholds(h):
    ts = h["thresholds"]
    if nwo(ts):
        return "The thresholds are not worked out: %s." % ts["not worked out"]
    if not ts:
        return ""
    parts = []
    for t in ts:
        used = join(["statement %s of %s" % (number_words(r["number"]), r["piece"]) for r in t["used_by"]])
        parts.append("%s %s %s%s" % (q(t["input"]), t["comparison"], amount(t["amount"], t.get("unit")),
                                     ", used by %s" % used if used else ""))
    return "The thresholds the statements use are: %s." % "; ".join(parts)


def _cases(h):
    cs = h["cases"]
    if nwo(cs):
        return "The cases are not worked out: %s." % cs["not worked out"]
    if not cs:
        return ""
    return "It will be run against %d %s: %s." % (len(cs), "case" if len(cs) == 1 else "cases",
                                                  join([q(c["name"]) for c in cs]))


def _checks(h):
    names = [c["check"] for c in h["checks"]]
    if not names:
        return ""
    return "It must pass these checks: %s." % join(names)


def _returns(h):
    return join([q(r) for r in h["returns"]], "or")


def _computation(h):
    thing, grade = h["thing"], h["grade"]
    nb = statements_list(h["needed_by"], "Your piece uses it in")
    if grade == 1:
        holder = para("Nothing is asked of you unless an amount it is worked out from is missing",
                      "%s is worked out from its equation by the checked component" % q(thing),
                      _inputs(h), case_words(h), needed_for(h["blocks"]))
        notice = para(NOTHING, "%s is worked out from its equation by the checked component" % q(thing))
        return {"owner": notice, "holder of the case": holder, "developer": notice}
    if grade == 2:
        d = h["definition"]
        developer = para(
            "A function is wanted that works out %s" % q(thing),
            "It must return one of %s and name the inputs it used as its grounds" % _returns(h),
            "If it cannot work the value out, it must return cannot tell and name what is missing",
            "It must not guess",
            _inputs(h),
            "The piece defines it in these words: %s, from %s" % (q(d["words"]), statement(d["source"])),
            _thresholds(h), _cases(h), _checks(h), needed_for(h["blocks"]),
            "A named developer registers the function before it is used")
        short = "a developer has been asked for a function that works out %s" % q(thing)
        return {"owner": para(NOTHING, short, nb), "holder of the case": para(NOTHING, short),
                "developer": developer}
    owner = para("How is %s worked out?" % q(thing), nb,
                 "The piece does not define it", "Please define it as an equation over things of the piece, or in "
                 "words", "You will be asked to confirm your answer before it is used", needed_for(h["blocks"]))
    short = "the owner has been asked to define %s" % q(thing)
    return {"owner": owner, "holder of the case": para(NOTHING, short),
            "developer": para(NOTHING, short, "A function for it is refused until the owner has defined it")}


# --- a missing rule -------------------------------------------------------------------------------------------

def _class(h):
    u = h["unsettled"]
    if nwo(u):
        return "the cases (the class is not worked out: %s)" % u["not worked out"]
    if not u:
        return "every case"
    return "the cases where %s" % join(["%s is %s" % (q(c["thing"]), q(c["value"])) for c in u])


def _examples(h):
    ex = h["examples"]
    if nwo(ex) or not ex:
        return ""
    parts = []
    for i, e in enumerate(ex, 1):
        given = join(["%s is %s" % (q(t), q(v)) for t, v in sorted(e.items())]) or "nothing is given"
        parts.append("In the %s example, %s." % (ordinal(i), given))
    return "%s In %s, %s could be so and could be not so." % (" ".join(parts), "this example" if len(ex) == 1
                                                              else "each example", q(h["target"]))


def _form_wanted(h):
    fw = h["form_wanted"]
    if nwo(fw):
        return "The form a statement must take is not worked out: %s." % fw["not worked out"]
    if not fw:
        return ""
    return "Please write a statement of this form: %s." % join(
        ["%s (a %s about %s, to %s)" % (q(f["said"]), f["kind"], join([q(a) for a in f["about"]]) or "nothing",
                                         q(f["to"])) for f in fw], "or")


def _rule(h):
    target = h["target"]
    if h["choice"] is not None:
        readings = h["choice"]["readings"]
        parts = []
        for i, r in enumerate(readings, 1):
            cites = join(["statement %s of %s" % (number_words(c["number"]), c["piece"]) for c in r["cites"]])
            parts.append("The %s reading is %s: %s%s" % (ordinal(i), q(r["value"]), q(r["text"]),
                                                         " (citing %s)" % cites if cites else ""))
        owner = para("Which of your written readings is meant for %s?" % q(target), *parts,
                     case_words(h), needed_for(h["blocks"]), "You will be asked to confirm your choice before it "
                     "is used")
        short = "the owner has been asked which written reading is meant for %s" % q(target)
    else:
        owner = para("What holds for %s in %s?" % (q(target), _class(h)),
                     "No fact that could be supplied settles it", _form_wanted(h), _examples(h), case_words(h),
                     needed_for(h["blocks"]), "You will be asked to confirm your statement before it is used")
        short = "the owner has been asked what holds for %s" % q(target)
    return {"owner": owner, "holder of the case": para(NOTHING, short), "developer": para(NOTHING, short)}


# --- a clash --------------------------------------------------------------------------------------------------

def _repair_lead(r):
    m = member(r["member"])
    if r["repair"] == "hold normally":
        return "hold %s normally" % m
    if r["repair"] == "make an exception of":
        return "make an exception of %s for %s" % (m, member(r["other"]))
    return "withdraw %s" % m


def _repair_tail(r):
    ch = r["changes"]
    if nwo(ch):
        tail = "What it would change is not worked out: %s." % ch["not worked out"]
    elif not ch:
        tail = "It changes no answer."
    else:
        tail = " ".join("It changes the answer to %s from %s to %s." % (q(c["question"]), q(c["from"]), q(c["to"]))
                        for c in ch)
    return tail


def repair_said(r):
    return para(_repair_lead(r), _repair_tail(r))


def _repairs(h):
    rs = h["repairs"]
    if nwo(rs):
        return "The repairs are not worked out: %s." % rs["not worked out"]
    if not rs:
        return "No repair can be listed mechanically."
    n = len(rs)
    count = "%s %s can be listed." % (CARDINALS[n - 1].capitalize() if n <= len(CARDINALS) else str(n),
                                      "repair" if n == 1 else "repairs")
    return " ".join([count] + [para("The %s repair would %s" % (ordinal(i), _repair_lead(r)), _repair_tail(r))
                               for i, r in enumerate(rs, 1)])


def _clash(h):
    members = join([member(m) for m in h["members"]])
    main = para("These cannot stand together: %s" % members, "Which is to give way?", _repairs(h),
                "You may also write another repair", "No repair is made until you choose one", case_words(h),
                needed_for(h["blocks"]))
    out = {}
    for who in ADDRESSEES:
        if who == h["for_whom"]:
            out[who] = main
        elif who in h["also"]:
            out[who] = para("You hold a member of a clash put to the %s: %s" % (h["for_whom"], members),
                            "You may be asked to withdraw or confirm it", needed_for(h["blocks"]))
        else:
            out[who] = para(NOTHING, "the %s has been asked which of these is to give way: %s" % (h["for_whom"],
                                                                                                  members))
    return out


# --- a choice -------------------------------------------------------------------------------------------------

def _rows_said(rows, lead, none, nwo_lead):
    if nwo(rows):
        return stop("%s is not worked out: %s" % (nwo_lead, rows["not worked out"]))
    if not rows:
        return none
    return " ".join("%s the answer to %s is %s (%s)." % (lead, q(r["question"]), q(r["outcome"]), r["holds"])
                    for r in rows)


def _course(i, o):
    parts = ["The %s course is %s: %s" % (ordinal(i), q(o["option"]), stop(q(o["text"])))]
    parts.append(_rows_said(o["leads_to"], "Taking it,", "Taking it settles none of the questions.",
                            "What taking it would settle"))
    if o["bears_on"]:
        parts.append("What is also held about it: %s." % "; ".join("%s, %s" % (b["what"], q(b["value"]))
                                                                  for b in o["bears_on"]))
    return " ".join(parts)


def _allowed(h, lead):
    refs = h["allowed_by"]
    if nwo(refs):
        return stop("Which statements leave the courses open is not worked out: %s" % refs["not worked out"])
    if not refs:
        return ""
    return stop("%s %s" % (lead, join([statement(r) for r in refs])))


def _choice(h):
    matter = h["matter"]
    names = join([q(o["option"]) for o in h["between"]], "or")
    decider = para(
        "Which course is to be taken for %s: %s?" % (q(matter), names),
        "The piece allows each of these courses and does not say which is to be taken",
        _allowed(h, "They are left open by"),
        *[_course(i, o) for i, o in enumerate(h["between"], 1)],
        case_words(h), needed_for(h["blocks"]),
        "The piece records %s as the one who has the say" % h["decider"] if h["decider"] else "",
        "A choice you make yourself is used without a further confirmation",
        "A choice proposed by anyone else waits for your confirmation")
    short = "the one who has the say in this case has been asked which course is to be taken for %s: %s" % (
        q(matter), names)
    owner = para(NOTHING, short, _allowed(h, "The courses are left open by your"),
                 "A rule that always makes this choice would be written in the piece as a statement")
    return {"owner": owner, "holder of the case": para(NOTHING, short), "developer": para(NOTHING, short),
            "decider": decider}


# --- time -----------------------------------------------------------------------------------------------------

def _on(instant):
    """An instant with its preposition: on a date, at a date and time."""
    return ("on %s" if len(instant) == 10 else "at %s") % instant


def _wanted(w):
    f, u = w["from"], w["until"]
    if f is not None and u is not None:
        return "An answer is wanted from %s until %s, both included." % (f, u)
    if u is not None:
        return "An answer is wanted by %s." % u
    return "An answer is wanted from %s on." % f


def _close(w):
    if w["until"] is None:
        return ""
    if w["at_close"] == "stays wanted":
        return "If none has come by %s, the hole stays open and is late." % w["until"]
    return " ".join(["If none has come by %s, the hole lapses and is no longer to be filled." % w["until"],
                     _rows_said(w["if_unfilled"], "Then", "The lapse settles none of the questions.",
                                "What the lapse settles")])


def _true_of(t):
    form_ = next(iter(t))
    v = t[form_]
    if form_ == "at":
        return "The answer is to be true %s. Please say with it the time it is true of." % _on(v)
    day = len(v["from"]) == 10
    if form_ == "within":
        return ("The answer is to be true %s from %s until %s. Please say with it the %s it is true of." % (
            "on some day" if day else "at some moment", v["from"], v["until"], "day" if day else "moment"))
    return ("The answer is to be true %s from %s until %s. Please say with it the span it is true throughout." % (
        "on every day" if day else "at every moment", v["from"], v["until"]))


def _time_said(h, own):
    t = h["time"]
    out = []
    if t["wanted"] is not None:
        out.append(_wanted(t["wanted"]))
        if own:
            out.append(_close(t["wanted"]))
    if own and t["true_of"] is not None:
        out.append(_true_of(t["true_of"]))
    if own and t["good_for"] is not None:
        g = t["good_for"]
        if t["true_of"] is None:
            out.append("Please say with the answer the time it is true of.")
        out.append("An answer stays good for %s from the time it is true of. After that the hole opens again." %
                   amount(g["amount"], g["unit"]))
    return " ".join(x for x in out if x)


# --- what stands meanwhile ------------------------------------------------------------------------------------

def _no_statement(pieces):
    """The words by which no statement of the pieces is said to do something; never that there is no rule."""
    return "no statement of %s" % join(pieces, "or") if pieces else "no statement held"


def _by(m):
    """The sentence of the rule on which what stands rests."""
    refs = m["stated_in"]
    if m["ground"] == "stated rule":
        return "It is to stand by %s" % join([member(r) for r in refs])
    return "No statement speaks of this by name. It is to stand by %s, which %s it as one of a kind: %s" % (
        join(["statement %s of %s" % (number_words(r["number"]), r["piece"]) for r in refs]),
        "covers" if len(refs) == 1 else "cover", join([q(r["text"]) for r in refs]))


def _stands_until(time, in_fact):
    """The sentence on when what stands ends, from the span of the hole's time. It says that a thing stands only
    where the case shows it; otherwise it says that this is to stand, as the opening sentence does."""
    w = (time or {}).get("wanted")
    tail = ", and the case shows that it does not" if in_fact == "not so" else ""
    if w is None or w["until"] is None:
        return "No date is set, so it stands for as long as this is open" if in_fact == "so" else \
            "No date is set, so this is to stand for as long as the matter is open" + tail
    if w["at_close"] == "stays wanted":
        return "It goes on standing while the hole is late" if in_fact == "so" else \
            "This is to stand while the hole is late as well" + tail
    return "What stands ends when the hole lapses" if in_fact == "so" else \
        "This is to stand until the hole lapses" + tail


def meanwhile_said(meanwhile, own, time=None, pieces=()):
    """The sentences of a field meanwhile (specification 1.11), as they stand at the end of a paragraph of said.

    own: true for the hole's own addressee and for the owner, who are told what stands, who keeps it so, on what
    ground, whether the case shows it, what else is held about it and when it ends; false for any other addressee, who
    is told what stands and nothing else. time: the hole's field time, or None. pieces: the names of the pieces that
    were looked through, which the sentences on bare fact and on nothing held name.

    >>> field = {"what_stands": "the agent holds the deposit", "kept_by": None, "ground": "bare fact",
    ...          "stated_in": [], "in_fact": "so", "instead": None, "bears_on": []}
    >>> meanwhile_said(field, False)
    'While this is open, the agent holds the deposit.'
    >>> meanwhile_said(field, True, pieces=["deposits"]).split(". ")[1:3]
    ['No statement of deposits says that it is to stand', 'It stands on bare fact']

    A general rule that the case shows broken, with what else is held about it:

    >>> rule = {"what": "statement", "piece": "deposits", "number": 5, "text": "Whoever has the money keeps it."}
    >>> broken = dict(field, ground="general rule", stated_in=[rule], in_fact="not so", instead="the landlord has it",
    ...               bears_on=[{"what": "interest", "value": "none is earned"}])
    >>> meanwhile_said(broken, True).split(" The case shows otherwise: ")[1]
    'the landlord has it. Held about it: interest: none is earned. No date is set, so this is to stand for as long as \
the matter is open, and the case shows that it does not.'

    Nothing held says what stands, and a field that is not worked out:

    >>> meanwhile_said(dict(field, what_stands=None, ground=None, in_fact="not known"), False)
    'Nothing held says what stands while this is open.'
    >>> meanwhile_said({"not worked out": "the account cannot be read"}, True)
    'What stands while this is open is not worked out: the account cannot be read.'
    """
    m = meanwhile
    if nwo(m):
        lead = "What stands while this is open is not worked out"
        return para("%s: %s" % (lead, m["not worked out"]) if own else lead)
    if m["what_stands"] is None:
        lead = "Nothing held says what stands while this is open"
        return para("%s: %s speaks of it, and the case does not say" % (lead, _no_statement(pieces)) if own else lead)
    so = m["in_fact"] == "so"
    stands = "While this is open, %s%s" % ("" if so else "this is to stand: ", m["what_stands"])
    if not own:
        return para(stands)
    kept = "%s %s it so" % (m["kept_by"], "keeps" if so else "is to keep") if m["kept_by"] else ""
    if m["ground"] == "bare fact":
        ground, shown = "%s says that it is to stand. It stands on bare fact" % _no_statement(pieces), ""
    else:
        ground = _by(m)
        shown = {"so": "The case shows that it does stand so",
                 "not known": "The case does not say whether it does stand so",
                 "not so": "The case shows otherwise%s" % (": %s" % m["instead"] if m["instead"] else "")}[m["in_fact"]]
    held = "Held about it: %s" % "; ".join("%s: %s" % (b["what"], b["value"]) for b in m["bears_on"]) \
        if m["bears_on"] else ""
    return para(stands, kept, ground, shown, held, _stands_until(time, m["in_fact"]))


def said_of(hole):
    """The sentences of a hole by addressee. Reads only the fields that phrases come from; never key or position."""
    kind = hole["kind"]
    if kind == "missing fact":
        out = _fact(hole)
    elif kind == "missing computation":
        out = _computation(hole)
    elif kind == "missing rule":
        out = _rule(hole)
    elif kind == "choice":
        out = _choice(hole)
    else:
        out = _clash(hole)
    if isinstance(hole.get("time"), dict):
        for who in list(out):
            extra = _time_said(hole, who == hole["for_whom"])
            if extra:
                out[who] = "%s %s" % (out[who], extra)
    if "meanwhile" in hole:
        pieces = [p["piece"] for p in hole["in"]]
        for who in list(out):
            out[who] = "%s %s" % (out[who], meanwhile_said(hole["meanwhile"], who in ("owner", hole["for_whom"]),
                                                           hole.get("time"), pieces))
    return out


def short_name(hole):
    """A hole named by the piece's phrases, for listings and views."""
    kind = hole["kind"]
    if kind in ("missing fact", "missing computation"):
        return "%s: %s" % (kind, q(hole["thing"]))
    if kind == "missing rule":
        return "%s: %s" % ("missing rule (a choice between readings)" if hole["choice"] else kind, q(hole["target"]))
    if kind == "choice":
        return "choice: %s" % q(hole["matter"])
    return "clash: %s" % join([member(m) for m in hole["members"]])


def listed(holes):
    """Each hole named by its phrases and by its ordinal within the listing: "the second of five"."""
    n = len(holes)
    count = CARDINALS[n - 1] if 1 <= n <= len(CARDINALS) else str(n)
    return ["the %s of %s, %s" % (ordinal(i), count, short_name(h)) for i, h in enumerate(holes, 1)]


CARDINALS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
