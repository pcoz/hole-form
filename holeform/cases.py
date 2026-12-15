"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Test cases around thresholds (specification 10). For each threshold a rule uses, this module makes the cases just
under it, at it and just over it, with the value that the rule's comparison fixes for each. The cases go into the
cases of a grade 2 missing computation, where the harness runs a proposed function against them.

Every amount is a decimal string, and no float is used. The step under and over a threshold is one unit in the last
declared decimal place of the input. An input declares its places with "places". An input that declares none takes
the places written in the threshold's own amount, so that "12.50" gives a step of 0.01 and "730" a step of 1. The
module never invents an amount: every case is a threshold, or a threshold one step away.

A rule is an object:

    {"inputs": [{"thing": name, "places": whole number (optional)}, ...],
     "thresholds": [{"input": name, "comparison": comparison, "amount": decimal string}, ...],
     "combine": "all" or "any" (optional, "all" by default),
     "returns": [the value when the rule holds, the value when it does not] (optional, ["so", "not so"])}

A comparison is "at least", "more than", "at most", "less than" or "equal to". A threshold may compare one input with
another in place of a fixed amount: {"input": name, "comparison": comparison, "other": name, "at": [decimal strings]}.
The values in "at" are the amounts at which the two inputs are compared, and they must be supplied. A rule with such a
threshold holds that one threshold only.

In a rule with two or more inputs, the cases of one threshold hold every other input at a value that makes that
input's thresholds decisive. For "all" the held value makes each of them hold. For "any" it makes each of them fail.
The value is taken from that input's own thresholds: the threshold itself, then one step under, then one step over.
A case that has already been made is not made twice.

The module also finds where a decision function changes its answer along an amount (specification 19). boundaries()
calls the function at a set of starting amounts and halves every gap whose two ends give different answers until the
ends are one step apart. derived_cases() does the same for an amount the developer works out from several inputs,
against thresholds on that amount (specification 20). boundary_map(), regression_cases(), rerun_cases() and
differences() build on boundaries() to map a function, store the cases of the map, run them again and compare two
functions (specification 21). Every amount is a decimal string, and every computation on amounts is exact: positions on
the grid of steps are whole numbers, and worked-out amounts are compared as fractions.
"""
import json
import types
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction

COMPARISONS = ("at least", "more than", "at most", "less than", "equal to")
CONVERSE = {"at least": "at most", "more than": "less than", "at most": "at least", "less than": "more than",
            "equal to": "equal to"}
RULE_FIELDS = ("inputs", "thresholds", "combine", "returns")
SIDES = (("under", -1), ("at", 0), ("over", 1))


class CasesError(ValueError):
    pass


def amount(text, where="the amount"):
    """An exact decimal from a decimal string, with optional thousands commas. Raises CasesError otherwise."""
    if not isinstance(text, str):
        raise CasesError("%s%s is not written as a string. An amount is a decimal string." % (
            where[0].upper(), where[1:]))
    try:
        d = Decimal(text.strip().replace(",", ""))
    except InvalidOperation:
        d = None
    if d is None or not d.is_finite():
        raise CasesError("%s%s, %r, is not a decimal number." % (where[0].upper(), where[1:], text))
    return d


def places_of(text):
    """The decimal places written in an amount: 2 for "12.50", 0 for "730" and for "1,000"."""
    t = text.strip().replace(",", "")
    return len(t.split(".", 1)[1]) if "." in t else 0


def step(places):
    """One unit in the last decimal place: 1 for 0 places, 0.01 for 2."""
    return Decimal(1).scaleb(-places)


def write(value, places):
    """A decimal written with exactly the given places, without thousands commas."""
    return format(value.quantize(step(places)), "f")


def side(value, comparison, other):
    """Whether value stands in the comparison to other."""
    return {"at least": value >= other, "more than": value > other, "at most": value <= other,
            "less than": value < other, "equal to": value == other}[comparison]


def samples(amounts, places=None):
    """The amounts one step under, at and one step over each threshold, ascending, each once, as decimal strings.

    places is the declared places of the input. Where it is None, each threshold's own written places are used.
    """
    out = {}
    for a in amounts:
        p = places if places is not None else places_of(a)
        d = amount(a, "the threshold")
        for _, k in SIDES:
            v = d + k * step(p)
            out.setdefault(v, write(v, p))
    return [out[k] for k in sorted(out)]


class _Rule:
    def __init__(self, rule):
        if not isinstance(rule, dict):
            raise CasesError("A rule is an object with its inputs and thresholds.")
        stray = sorted(k for k in rule if k not in RULE_FIELDS)
        if stray:
            raise CasesError("The rule has a field %s that a rule does not have." % stray[0])
        self.combine = rule.get("combine", "all")
        if self.combine not in ("all", "any"):
            raise CasesError('The combine of a rule is "all" or "any", not %r.' % (self.combine,))
        self.returns = list(rule.get("returns", ["so", "not so"]))
        if len(self.returns) != 2 or not all(isinstance(r, str) and r.strip() for r in self.returns) \
                or self.returns[0] == self.returns[1]:
            raise CasesError("The returns of a rule are two different values: when it holds and when it does not.")
        self.inputs = []
        self.places = {}
        for x in rule.get("inputs") or []:
            if not isinstance(x, dict) or not isinstance(x.get("thing"), str) or not x["thing"].strip():
                raise CasesError("Each input of a rule is an object with its thing.")
            stray = sorted(k for k in x if k not in ("thing", "places", "unit"))
            if stray:
                raise CasesError("The input %s has a field %s that an input does not have." % (x["thing"], stray[0]))
            if x["thing"] in self.places:
                raise CasesError("The rule names the input %s twice." % x["thing"])
            p = x.get("places")
            if p is not None and (isinstance(p, bool) or not isinstance(p, int) or p < 0):
                raise CasesError("The places of %s are not a whole number." % x["thing"])
            self.inputs.append(x["thing"])
            self.places[x["thing"]] = p
        if not self.inputs:
            raise CasesError("A rule has at least one input.")
        self.units = {x["thing"]: x.get("unit") for x in rule["inputs"]}
        ts = rule.get("thresholds")
        if not isinstance(ts, list) or not ts:
            raise CasesError("A rule has at least one threshold.")
        self.thresholds = []
        for i, t in enumerate(ts):
            where = "threshold %d" % (i + 1)
            if not isinstance(t, dict):
                raise CasesError("The %s is not an object." % where)
            if t.get("input") not in self.places:
                raise CasesError("The %s names %r, which is not an input of the rule." % (where, t.get("input")))
            if t.get("comparison") not in COMPARISONS:
                raise CasesError("The comparison of the %s is %r. It is one of %s." % (
                    where, t.get("comparison"), ", ".join(COMPARISONS)))
            if "other" in t:
                if set(t) != {"input", "comparison", "other", "at"}:
                    raise CasesError("The %s compares two inputs and has the fields input, comparison, other "
                                     "and at." % where)
                if t["other"] not in self.places or t["other"] == t["input"]:
                    raise CasesError("The %s compares %s with %r, which is not another input of the rule." % (
                        where, t["input"], t["other"]))
                if not isinstance(t["at"], list) or not t["at"]:
                    raise CasesError("The %s compares two inputs and gives no amounts at which to compare them. "
                                     "The amounts must be supplied." % where)
                for a in t["at"]:
                    amount(a, "an amount of the %s" % where)
            else:
                if set(t) != {"input", "comparison", "amount"}:
                    raise CasesError("The %s has the fields input, comparison and amount." % where)
                amount(t["amount"], "the amount of the %s" % where)
            self.thresholds.append(dict(t))
        if any("other" in t for t in self.thresholds) and len(self.thresholds) != 1:
            raise CasesError("A rule that compares two inputs holds that one threshold only.")

    def places_for(self, thing, written):
        p = self.places[thing]
        return p if p is not None else places_of(written)

    def holds(self, values):
        results = []
        for t in self.thresholds:
            v = amount(values[t["input"]])
            other = amount(values[t["other"]]) if "other" in t else amount(t["amount"])
            results.append(side(v, t["comparison"], other))
        return all(results) if self.combine == "all" else any(results)

    def expected(self, values):
        return self.returns[0] if self.holds(values) else self.returns[1]

    def held(self, thing):
        """The value an input other than the varied one is held at, and its words."""
        own = [t for t in self.thresholds if t["input"] == thing and "other" not in t]
        if not own:
            raise CasesError("The input %s has no threshold of its own, so there is no value to hold it at." % thing)
        want = self.combine == "all"
        for t in own:
            p = self.places_for(thing, t["amount"])
            a = amount(t["amount"])
            for _, k in ((None, 0), (None, -1), (None, 1)):
                v = a + k * step(p)
                if all(side(v, u["comparison"], amount(u["amount"])) == want for u in own):
                    return write(v, p)
        raise CasesError("No value of %s near its thresholds makes every one of them %s." % (
            thing, "hold" if want else "fail"))


def _name(thing, value, side_, mark, held):
    text = "%s at %s, %s" % (thing, value, {"under": "just under %s" % mark, "at": "on the threshold",
                                            "over": "just over %s" % mark}[side_])
    if held:
        text += ", with " + " and ".join("%s at %s" % (h, v) for h, v in held)
    return text


def _why(side_, unit, threshold):
    if side_ == "at":
        return "on the threshold %s" % threshold
    return "one step of %s %s the threshold %s" % (unit, side_, threshold)


def threshold_cases(rule):
    """The cases just under, at and just over each threshold of the rule, in the order of its thresholds.

    Each case is {"name", "inputs", "expected", "why", "follows"} as a missing computation holds it (specification
    1.3). expected is the value the rule fixes. follows is empty, because the rule alone does not say what each value
    means for the questions. Raises CasesError for a rule out of form.
    """
    r = _Rule(rule)
    out, seen = [], set()

    def add(inputs, name, why):
        key = tuple(sorted(inputs.items()))
        if key in seen:
            return
        seen.add(key)
        ordered = {x: inputs[x] for x in r.inputs if x in inputs}
        out.append({"name": name, "inputs": ordered, "expected": r.expected(ordered), "why": why, "follows": []})

    for t in r.thresholds:
        x, cmp = t["input"], t["comparison"]
        if "other" in t:
            y = t["other"]
            for a in t["at"]:
                for varied, fixed, c in ((x, y, cmp), (y, x, CONVERSE[cmp])):
                    p = r.places_for(varied, a)
                    q = r.places_for(fixed, a)
                    held = write(amount(a), q)
                    for side_, k in SIDES:
                        v = write(amount(a) + k * step(p), p)
                        name = "%s at %s, %s %s at %s" % (
                            varied, v, {"under": "just under", "at": "equal to", "over": "just over"}[side_],
                            fixed, held)
                        add({varied: v, fixed: held}, name,
                            _why(side_, write(step(p), p), '"%s %s %s", with %s at %s' % (
                                varied, c, fixed, fixed, held)))
            continue
        p = r.places_for(x, t["amount"])
        a = amount(t["amount"])
        others = [(o, r.held(o)) for o in r.inputs if o != x and any(u["input"] == o for u in r.thresholds)]
        for side_, k in SIDES:
            v = write(a + k * step(p), p)
            inputs = {x: v}
            inputs.update(dict(others))
            add(inputs, _name(x, v, side_, t["amount"], others),
                _why(side_, write(step(p), p), '"%s %s %s"' % (x, cmp, t["amount"])))
    return out


def hole_thresholds(rule, used_by=()):
    """The thresholds of the rule as a missing computation's thresholds field (specification 1.3).

    The format names four comparisons. "equal to" is given as "at least" and "at most" at the same amount, which
    together say the same. A comparison of two inputs is given at each of its amounts, once for each input.
    """
    r = _Rule(rule)
    out = []

    def add(thing, cmp, amt):
        for c in (("at least", "at most") if cmp == "equal to" else (cmp,)):
            out.append({"input": thing, "comparison": c, "amount": amt, "unit": r.units.get(thing),
                        "used_by": list(used_by)})

    for t in r.thresholds:
        if "other" in t:
            for a in t["at"]:
                add(t["input"], t["comparison"], a)
                add(t["other"], CONVERSE[t["comparison"]], a)
        else:
            add(t["input"], t["comparison"], t["amount"])
    return out


# --- boundaries (specification 19) -------------------------------------------------------------------------------

DEFAULT_STARTS = 9   # the starting amounts of a search when none are asked for: an even spread, limits included
STORED_FORM = "boundary-cases/1"


class Range:
    """The amounts of a range on a grid of steps: the low limit, then one step at a time up to the high limit.

    Positions on the grid are whole numbers, 0 for the low limit and n for the high limit, so that halving is exact.
    starts is None for the default spread, a whole number for an even spread of that many amounts, or a list of
    amounts on the grid, which are tried beside the two limits.
    """

    def __init__(self, low, high, step, starts=None, what="the amount"):
        self.what = what
        self.low_text, self.high_text, self.step_text = low, high, step
        self.low = amount(low, "the low limit of %s" % what)
        self.high = amount(high, "the high limit of %s" % what)
        self.step = amount(step, "the step of %s" % what)
        if self.step <= 0:
            raise CasesError("The step of %s is %s. A step is more than zero." % (what, step))
        if self.high <= self.low:
            raise CasesError("The high limit of %s, %s, is not above its low limit, %s." % (what, high, low))
        n = (self.high - self.low) / self.step
        if n != n.to_integral_value():
            raise CasesError("The range of %s, from %s to %s, is not a whole number of steps of %s." % (
                what, low, high, step))
        self.n = int(n)
        self.places = max(places_of(low), places_of(step))
        self.starts_asked = starts
        self.starts = self._starts(starts)

    def _starts(self, starts):
        if starts is None:
            starts = DEFAULT_STARTS
        if isinstance(starts, bool):
            raise CasesError("The starting amounts of %s are a whole number or a list of amounts." % self.what)
        if isinstance(starts, int):
            if starts < 2:
                raise CasesError("An even spread of starting amounts holds at least the two limits.")
            s = starts - 1
            return sorted({(i * self.n * 2 + s) // (2 * s) for i in range(starts)})
        if not isinstance(starts, (list, tuple)):
            raise CasesError("The starting amounts of %s are a whole number or a list of amounts." % self.what)
        return sorted({0, self.n} | {self.position(a) for a in starts})

    def at(self, k):
        """The amount at grid position k, as a decimal string."""
        return write(self.low + k * self.step, self.places)

    def position(self, text):
        """The grid position of an amount. Raises CasesError for an amount off the grid or out of the range."""
        k = (amount(text, "a starting amount of %s" % self.what) - self.low) / self.step
        if k != k.to_integral_value() or not 0 <= k <= self.n:
            raise CasesError("The amount %s is not on the grid of %s, from %s to %s in steps of %s." % (
                text, self.what, self.low_text, self.high_text, self.step_text))
        return int(k)

    def described(self):
        return {"range": [self.low_text, self.high_text], "step": self.step_text,
                "starts": [self.at(k) for k in self.starts]}

    def halve(self, call):
        """(answers, boundaries, unexamined) for call(position) -> answer.

        answers maps each position called to its answer. boundaries lists (k, k + 1) for each boundary found, where
        the answers of k and k + 1 differ. unexamined lists (a, b) for each pair of neighbouring positions called,
        more than one step apart, whose answers agree. Each position is called once."""
        answers = {}

        def get(k):
            if k not in answers:
                answers[k] = call(k)
            return answers[k]
        for k in self.starts:
            get(k)
        stack = list(reversed(list(zip(self.starts, self.starts[1:]))))
        found = []
        while stack:
            a, b = stack.pop()
            if get(a) == get(b):
                continue
            if b - a == 1:
                found.append((a, b))
                continue
            m = (a + b) // 2
            get(m)
            stack.append((m, b))
            stack.append((a, m))
        tried = sorted(answers)
        unexamined = [(a, b) for a, b in zip(tried, tried[1:]) if b - a > 1 and answers[a] == answers[b]]
        return answers, sorted(found), unexamined

    def values(self, call):
        """The amounts either side of each boundary found, ascending; the low limit where none is found."""
        _, found, _ = self.halve(call)
        ks = sorted({k for pair in found for k in pair}) or [0]
        return [self.at(k) for k in ks]


def _find():
    from . import find    # find imports this module, so the import is made when it is first needed
    return find


def _declared(facts, known, name):
    """(the declared facts, the known facts, the declared fact named), checked. Raises CasesError."""
    find = _find()
    try:
        decl = find.declare(facts)
        known = find._known(decl, known)
    except find.FindError as e:
        raise CasesError(str(e))
    fact = next((f for f in decl if f.name == name), None)
    if fact is None or not fact.amount:
        raise CasesError("The amount %r is not declared as an amount." % (name,))
    if name in known:
        raise CasesError("The amount %s is varied, so it is not among the facts held." % name)
    return decl, known, fact


def _case(decl, facts, o):
    """A case as a stability check gives it: the facts in the order of the declaration, and the outcome."""
    find = _find()
    return {"facts": {f.name: facts[f.name] for f in decl if f.name in facts},
            "outcome": o.answer if o.settled else find.NOT_SETTLED_OUTCOME,
            "holds": o.holds if o.settled else find.NOT_SETTLED_HOLDS}


def _held_words(held):
    if not held:
        return "with no other fact stated"
    return "with " + _and(["%s at %s" % kv for kv in held.items()])


def _and(items):
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return "%s and %s" % (", ".join(items[:-1]), items[-1])


def _count(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def boundaries(decide, facts, question, known, amount_name, low=None, high=None, step=None, starts=None):
    """Where the decision function changes its answer along one amount, with the other facts held (specification 19).

    decide: the decision function. facts: its declaration, as find.facts() takes it. question: the question it answers.
    known: the facts held, {name: value}; the amount itself is not among them. amount_name: the amount varied.
    low, high, step: the range and the step, as decimal strings; where they are None, the amount's declared range and
    step are used. starts: a whole number for an even spread of that many starting amounts, the limits among them, or
    a list of amounts tried beside the two limits; where it is None, the declared starts or an even spread of 9.

    The function is called at the starting amounts. Every gap whose two ends give different answers is halved until
    its ends are one step apart. An answer is the outcome as find.read_outcome() reads it, and "cannot tell" is an
    answer like any other. A gap whose ends agree is not examined.

    Returns {"question", "amount", "held", "low", "high", "step", "starts": [amounts], "tried": [amounts],
    "boundaries": [{"below": amount, "above": amount, "cases": [case below, case above]}], "unexamined": [[from, to]],
    "calls", "said"}. Each case is {"facts", "outcome", "holds"}, with the outcome the function gave. Amounts are
    ascending. said is what the result claims and what it does not.
    """
    find = _find()
    decl, held, fact = _declared(facts, known, amount_name)
    declared = getattr(fact, "range", None)
    if low is None and high is None and step is None:
        if declared is None:
            raise CasesError("The amount %s has no declared range, so give its limits and step." % amount_name)
        low, high, step = declared.low_text, declared.high_text, declared.step_text
        if starts is None:
            starts = declared.starts_asked
    elif low is None or high is None or step is None:
        raise CasesError("Give the low limit, the high limit and the step together.")
    rng = Range(low, high, step, starts, amount_name)
    outcomes = {}

    def call(k):
        facts_ = dict(held)
        facts_[amount_name] = rng.at(k)
        o = find.read_outcome(decide(types.MappingProxyType(facts_)))
        outcomes[k] = (facts_, o)
        return o
    answers, found, unexamined = rng.halve(call)
    out = {"question": question, "amount": amount_name, "held": dict(held), "low": rng.at(0), "high": rng.at(rng.n),
           "step": step, "starts": [rng.at(k) for k in rng.starts], "tried": [rng.at(k) for k in sorted(answers)],
           "boundaries": [{"below": rng.at(a), "above": rng.at(b),
                           "cases": [_case(decl, outcomes[k][0], outcomes[k][1]) for k in (a, b)]}
                          for a, b in found],
           "unexamined": [[rng.at(a), rng.at(b)] for a, b in unexamined], "calls": len(answers)}
    out["said"] = _boundaries_said(out)
    return out


def _boundaries_said(r):
    n = r["calls"]
    parts = ["Along %s, from %s to %s in steps of %s, %s, %s of the decision function %s made, one at each amount "
             "tried." % (r["amount"], r["low"], r["high"], r["step"], _held_words(r["held"]), _count(n, "call"),
                         "was" if n == 1 else "were")]
    parts.append("%s of the amounts were starting amounts." % len(r["starts"]))
    if r["boundaries"]:
        parts.append("The answer changes between %s." % _and(
            "%s and %s (from %s to %s)" % (b["below"], b["above"], b["cases"][0]["outcome"], b["cases"][1]["outcome"])
            for b in r["boundaries"]))
        parts.append("Halving finds a boundary in each gap whose ends give different answers. Such a gap may hold "
                     "more boundaries than were found, because each halving keeps the half whose ends differ, and "
                     "boundaries inside the other half are not seen.")
    else:
        parts.append("No two starting amounts gave different answers, so no boundary was found.")
    if r["unexamined"]:
        parts.append("No claim is made about the %s whose ends gave the same answer (%s): %s not examined, and the "
                     "answer may change and change back inside %s." % (
                         "gap" if len(r["unexamined"]) == 1 else "%d gaps" % len(r["unexamined"]),
                         _and("%s to %s" % tuple(g) for g in r["unexamined"]),
                         "it was" if len(r["unexamined"]) == 1 else "they were",
                         "it" if len(r["unexamined"]) == 1 else "them"))
    else:
        parts.append("Every gap between the amounts tried was examined to one step.")
    return " ".join(parts)


# --- thresholds on a worked-out amount (specification 20) -------------------------------------------------------------

def _exact(value):
    """A worked-out amount as a Fraction. A float is refused."""
    if isinstance(value, bool) or isinstance(value, float):
        raise CasesError("The function that works out the amount returned %r. It returns a decimal string, a "
                         "Decimal, a whole number or a Fraction, and no float is taken." % (value,))
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise CasesError("The function that works out the amount returned %s, which is not a number." % value)
        return Fraction(value)
    if isinstance(value, str):
        return Fraction(amount(value, "the amount worked out"))
    raise CasesError("The function that works out the amount returned %r. It returns a decimal string, a Decimal, "
                     "a whole number or a Fraction." % (value,))


def _fraction_text(f, places=0):
    """A fraction as a decimal string, with at least the places given: exact where it ends, else to 30 places."""
    d = f.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    num, den = Decimal(f.numerator), Decimal(f.denominator)
    with localcontext() as c:
        c.prec = 200
        v = num / den
    if d == 1:
        need = max(-v.normalize().as_tuple().exponent, places, 0)
        return format(v.quantize(Decimal(1).scaleb(-need)), "f")
    return format(v.quantize(Decimal(1).scaleb(-30)), "f")


def derived_cases(work_out, inputs, thresholds, along, held, low, high, step, starts=None):
    """Input amounts that put a worked-out amount just under, at and just over each threshold (specification 20).

    work_out: the developer's function. It is called with a read-only mapping from each input to its amount as a
    decimal string, and returns the amount it works out as a decimal string, a Decimal, a whole number or a Fraction.
    inputs: the names of its inputs. thresholds: [{"comparison", "amount"}] on the worked-out amount. along: the input
    varied. held: the amounts of every other input. low, high, step and starts: the range of the input varied, as
    boundaries() takes them.

    For each threshold the input is halved twice: once where the worked-out amount passes from under the threshold to
    not under it, and once where it passes from not over the threshold to over it. Halving assumes that the worked-out
    amount crosses the threshold between two starting amounts. Where it does not, the threshold is reported as not
    reached along that input, with the least and greatest values the worked-out amount took at the amounts tried.

    Returns {"along", "held", "low", "high", "step", "starts", "tried", "calls", "thresholds": [{"comparison",
    "amount", "reached", "least", "greatest", "crossings", "cases": [{"name", "side", "inputs", "worked out",
    "holds"}], "said"}]}. side is "under", "at" or "over". holds says whether the worked-out amount stands in the
    threshold's comparison.
    """
    if not isinstance(inputs, (list, tuple)) or not inputs or not all(isinstance(x, str) and x.strip()
                                                                      for x in inputs) \
            or len(set(inputs)) != len(inputs):
        raise CasesError("The inputs of a worked-out amount are a list of different names.")
    if along not in inputs:
        raise CasesError("The input varied, %r, is not one of the inputs." % (along,))
    held = dict(held or {})
    if set(held) != set(inputs) - {along}:
        missing = sorted(set(inputs) - {along} - set(held))
        raise CasesError("Every input other than %s is held at an amount; %s." % (
            along, "%s is not" % missing[0] if missing else "%s is not an input" % sorted(set(held) - set(inputs))[0]))
    for k, v in held.items():
        amount(v, "the amount held for %s" % k)
    if not isinstance(thresholds, (list, tuple)) or not thresholds:
        raise CasesError("Give at least one threshold on the worked-out amount.")
    checked = []
    for i, t in enumerate(thresholds):
        if not isinstance(t, dict) or set(t) != {"comparison", "amount"} or t["comparison"] not in COMPARISONS:
            raise CasesError("Threshold %d on the worked-out amount is {\"comparison\", \"amount\"}, with a "
                             "comparison among %s." % (i + 1, ", ".join(COMPARISONS)))
        checked.append((t["comparison"], t["amount"], Fraction(amount(t["amount"], "the amount of threshold %d"
                                                                      % (i + 1)))))
    rng = Range(low, high, step, starts, along)
    values = {}

    def value(k):
        if k not in values:
            m = dict(held)
            m[along] = rng.at(k)
            values[k] = _exact(work_out(types.MappingProxyType({x: m[x] for x in inputs})))
        return values[k]

    def inputs_at(k):
        m = dict(held)
        m[along] = rng.at(k)
        return {x: m[x] for x in inputs}

    out_thresholds = []
    for cmp, text, T in checked:
        p = max(places_of(text), rng.places)
        _, under, _ = rng.halve(lambda k: value(k) < T)
        _, over, _ = rng.halve(lambda k: value(k) > T)
        chosen = {}
        for a, b in under[:1]:
            chosen["under"] = a if value(a) < T else b
        for a, b in over[:1]:
            chosen["over"] = a if value(a) > T else b
        sides_ = [k for pair in under + over for k in pair if value(k) == T]
        if not sides_:
            sides_ = [k for k in sorted(values) if values[k] == T]
        if sides_:
            chosen["at"] = sides_[0]
        cs = []
        for side_ in ("under", "at", "over"):
            if side_ not in chosen:
                continue
            k = chosen[side_]
            q = value(k)
            where = {"under": "just under %s", "at": "on the threshold %s", "over": "just over %s"}[side_] % text
            written = _fraction_text(q, p)
            cs.append({"name": "%s at %s: the worked-out amount is %s, %s" % (along, rng.at(k), written, where),
                       "side": side_, "inputs": inputs_at(k), "worked out": written,
                       "holds": _fraction_side(q, cmp, T)})
        least, greatest = min(values.values()), max(values.values())
        entry = {"comparison": cmp, "amount": text, "reached": bool(cs), "least": _fraction_text(least, p),
                 "greatest": _fraction_text(greatest, p), "crossings": max(len(under), len(over)), "cases": cs}
        entry["said"] = _derived_said(entry, along, rng)
        out_thresholds.append(entry)
    return {"along": along, "held": held, "low": rng.at(0), "high": rng.at(rng.n), "step": step,
            "starts": [rng.at(k) for k in rng.starts], "tried": [rng.at(k) for k in sorted(values)],
            "calls": len(values), "thresholds": out_thresholds}


def _fraction_side(q, comparison, T):
    return {"at least": q >= T, "more than": q > T, "at most": q <= T, "less than": q < T,
            "equal to": q == T}[comparison]


def _derived_said(entry, along, rng):
    head = "The threshold %s %s on the worked-out amount" % (entry["comparison"], entry["amount"])
    if not entry["reached"]:
        return ("%s is not reached along %s from %s to %s. At the amounts tried the worked-out amount took values "
                "from %s to %s." % (head, along, rng.at(0), rng.at(rng.n), entry["least"], entry["greatest"]))
    sides_ = [c["side"] for c in entry["cases"]]
    text = "%s is reached along %s, with %s." % (head, along, _and(
        {"under": "a case just under it", "at": "a case on it", "over": "a case just over it"}[s] for s in sides_))
    missing = [s for s in ("under", "at", "over") if s not in sides_]
    if missing:
        text += " No amount tried puts the worked-out amount %s it." % _and(
            {"under": "under", "at": "exactly on", "over": "over"}[s] for s in missing)
    if entry["crossings"] > 1:
        text += (" The worked-out amount crosses the threshold %d times between the amounts tried. The cases are "
                 "taken at the lowest crossing." % entry["crossings"])
    return text


# --- maps, stored cases and comparisons (specification 21) ------------------------------------------------------------

def _ranged(facts, amounts):
    find = _find()
    try:
        decl = find.declare(facts)
    except find.FindError as e:
        raise CasesError(str(e))
    ranged = [f.name for f in decl if getattr(f, "range", None) is not None]
    if amounts is None:
        if not ranged:
            raise CasesError("No amount of the declaration has a range and a step.")
        return ranged
    for a in amounts:
        if a not in ranged:
            raise CasesError("The amount %r is not declared with a range and a step." % (a,))
    return list(amounts)


def boundary_map(decide, facts, question, states, amounts=None):
    """Every boundary found along each amount declared with a range and a step, in each state (specification 21).

    states: a list of the facts held, {name: value}, one for each state. In each state, each such amount that the
    state does not hold is gone through by boundaries() with its declared range, step and starts. amounts names the
    amounts to search, all of them by default.

    Returns {"question", "states", "rows": [the result of boundaries() for each state and amount], "table":
    [{"state", "amount", "below", "above", "answer below", "answer above"}], "cases": [{"facts", "outcome",
    "holds"}], "calls"}. The cases are the two cases of every boundary, each once, in the order of the rows.
    """
    names = _ranged(facts, amounts)
    if not isinstance(states, (list, tuple)) or not states:
        raise CasesError("A map is made over a list of states, each the facts held.")
    rows, table, cases_, seen = [], [], [], set()
    for state in states:
        for name in names:
            if name in (state or {}):
                continue
            r = boundaries(decide, facts, question, state, name)
            rows.append(r)
            for b in r["boundaries"]:
                table.append({"state": dict(r["held"]), "amount": name, "below": b["below"], "above": b["above"],
                              "answer below": b["cases"][0]["outcome"], "answer above": b["cases"][1]["outcome"]})
                for c in b["cases"]:
                    key = json.dumps(c["facts"], sort_keys=True)
                    if key not in seen:
                        seen.add(key)
                        cases_.append(c)
    return {"question": question, "states": [dict(s or {}) for s in states], "rows": rows, "table": table,
            "cases": cases_, "calls": sum(r["calls"] for r in rows)}


def map_text(m):
    """The boundary map as plain text: one line for each boundary, under its state."""
    lines = ["Boundaries of \"%s\": %s in %s, found in %s." % (
        m["question"], _count(len(m["table"]), "boundary", "boundaries"), _count(len(m["states"]), "state"),
        _count(m["calls"], "call"))]
    for state in m["states"]:
        here = [t for t in m["table"] if t["state"] == {k: v for k, v in state.items()}]
        lines.append("%s:" % (_held_words(state)[0].upper() + _held_words(state)[1:]))
        if not here:
            lines.append("  no boundary found")
        for t in here:
            lines.append("  %s: %s gives %s, %s gives %s" % (t["amount"], t["below"], t["answer below"], t["above"],
                                                           t["answer above"]))
    return "\n".join(lines)


def regression_cases(m):
    """The cases of a boundary map in a form that can be stored and run again: plain JSON (specification 21)."""
    return {"form": STORED_FORM, "question": m["question"],
            "cases": [{"facts": dict(c["facts"]), "outcome": c["outcome"], "holds": c["holds"]} for c in m["cases"]]}


def stored_bytes(stored):
    """The bytes of a stored set of cases: the same bytes on every run, with keys sorted and UTF-8 text."""
    _check_stored(stored)
    return (json.dumps(stored, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _check_stored(stored):
    if not isinstance(stored, dict) or stored.get("form") != STORED_FORM or set(stored) != {"form", "question",
                                                                                           "cases"}:
        raise CasesError("A stored set of cases is {\"form\": \"%s\", \"question\", \"cases\"}." % STORED_FORM)
    for c in stored["cases"]:
        if not isinstance(c, dict) or set(c) != {"facts", "outcome", "holds"} or not isinstance(c["facts"], dict):
            raise CasesError("Each stored case is {\"facts\", \"outcome\", \"holds\"}.")


def rerun_cases(stored, decide):
    """Each stored case run again against the function as it now is (specification 21).

    Returns {"question", "cases": the number run, "calls", "changed": [{"facts", "was": {"outcome", "holds"},
    "now": {"outcome", "holds"}}], "said"}. A case has changed when the outcome or how firmly it holds differs.
    """
    find = _find()
    _check_stored(stored)
    changed = []
    for c in stored["cases"]:
        o = find.read_outcome(decide(types.MappingProxyType(dict(c["facts"]))))
        now = {"outcome": o.answer if o.settled else find.NOT_SETTLED_OUTCOME,
               "holds": o.holds if o.settled else find.NOT_SETTLED_HOLDS}
        if now != {"outcome": c["outcome"], "holds": c["holds"]}:
            changed.append({"facts": dict(c["facts"]), "was": {"outcome": c["outcome"], "holds": c["holds"]},
                            "now": now})
    n = len(stored["cases"])
    said = ("%s of %s %s." % (_count(len(changed), "case"), n, "now gives another answer" if len(changed) == 1
                              else "now give another answer")) if changed else \
        "Each of the %s gives the answer stored for it." % _count(n, "case")
    return {"question": stored["question"], "cases": n, "calls": n, "changed": changed, "said": said}


def differences(first, second, facts, question, states, amounts=None):
    """The cases among both functions' boundary cases where the two functions give different answers
    (specification 21).

    A boundary map is made of each function over the same facts and states. Every case of either map is put to both
    functions. Returns {"question", "cases": [{"facts", "first": {"outcome", "holds"}, "second": {"outcome",
    "holds"}}], "tried": [the facts of each case put to both], "cases tried", "calls", "said"}. Cases that neither
    map holds are not tried, so two functions that differ only away from both functions' boundaries are not told
    apart.
    """
    find = _find()
    maps = [boundary_map(fn, facts, question, states, amounts) for fn in (first, second)]
    tried, seen = [], set()
    for m in maps:
        for c in m["cases"]:
            key = json.dumps(c["facts"], sort_keys=True)
            if key not in seen:
                seen.add(key)
                tried.append(dict(c["facts"]))
    found = []
    for facts_ in tried:
        got = []
        for fn in (first, second):
            o = find.read_outcome(fn(types.MappingProxyType(dict(facts_))))
            got.append({"outcome": o.answer if o.settled else find.NOT_SETTLED_OUTCOME,
                        "holds": o.holds if o.settled else find.NOT_SETTLED_HOLDS})
        if got[0] != got[1]:
            found.append({"facts": facts_, "first": got[0], "second": got[1]})
    said = ("The two functions give different answers in %s of the %s tried." % (
        _count(len(found), "case"), len(tried)) if found else
        "The two functions give the same answer in each of the %s tried." % _count(len(tried), "case"))
    said += " Only the boundary cases of the two maps were tried."
    return {"question": question, "cases": found, "tried": tried, "cases tried": len(tried),
            "calls": maps[0]["calls"] + maps[1]["calls"] + 2 * len(tried), "said": said}
