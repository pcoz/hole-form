"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Gaps found by calling a decision function (specification 9). The package knows nothing of the rules of the program
that uses it. It finds what is missing by calling that program's decision function many times, with different facts
filled in, and builds the holes from what comes back. A hole found in this way is as reliable as the function.

A **decision function** takes a read-only mapping from fact names to values, in which a fact may be absent, and
returns an **outcome**. An outcome says whether the question is settled, and if so what the answer is and how firmly
it holds. read_outcome() lists the forms an outcome may take.

facts() returns a finished hole set for one or more questions:

- a missing fact for each unknown fact whose value can change the outcome, with each_value filled and the two cases
  that show it in shown_by;
- the ways of settling each question, each a smallest set of facts that settles it for every combination of values;
- a missing rule for a question that stays open whatever facts are supplied, with its cases in shown_by;
- a limit notice, and complete set to false, where the step limit was reached;
- the record of the search: the calls made, and the method that found the ways of each question.

With settle="stable", facts() and ways() count an outcome as settled only when it is stable: when no state reached by
supplying further facts gives another outcome. stable() checks one outcome in this way and reports the smallest groups
of further facts, with their values, that change it, each with the case that shows it.

clashes() returns the smallest sets of statements that cannot stand together, found by calling a consistency
function, each as a clash with one repair for each member.

The ways of a decision function whose settled answers can change back are found by the method "bound", where the
caller supplies a function `unsettled` that returns true only where the question is open and is kept under removal of
facts (specification 9.3).

An amount may be declared by a range and a step in place of thresholds or samples (specification 22). The values of
such an amount are then not fixed. In each state the search visits, the boundaries along the amount are
found by halving (cases.Range), with the other facts of the state held, and the amounts either side of each boundary
are the values tried there. These calls are calls of the decision function and are counted against the limit.

A step is one call of the decision function or of the consistency function. A call repeated with the same facts is
answered from this module's own record and is not counted again.
"""
import collections
import itertools
import math
import sys
import types

from . import RELEASE, cases, form, harness, search

DEFAULT_LIMIT = 100000
METHODS = ("size", "proofs", "bound")
SETTLE = form.SETTLE         # "answered": an answer counts as settled; "stable": only an answer that is stable
PROBE_STATES = 8             # the states seen so far to which one fact is added in one round of _probe
SPREAD_STATES = 2            # the states of each outcome in which _spread varies the facts shown to matter
SORTED_COMBOS = 100000       # the most sets of facts of one size that _relevance puts in order
FACT_FIELDS = ("name", "takes", "values", "unit", "samples", "thresholds", "places", "range", "step", "starts",
               "needed_by", "standing_wanted")
AMOUNT_FIELDS = ("samples", "thresholds", "places", "range", "step", "starts")
CLASH_QUESTION = "Can these statements all stand together?"
NOT_SETTLED_OUTCOME = "not settled"
NOT_SETTLED_HOLDS = "still open"
NO_STATEMENTS = "The decision function does not say which of its statements read this fact."
NO_FORM = "A decision function gives no form for a statement."
ENGINE = {"name": "holeform.find", "version": RELEASE}
RELEVANCE_STAGE = "whether each remaining fact can change the outcome"


class FindError(ValueError):
    pass


Outcome = collections.namedtuple("Outcome", "settled answer holds")
Outcome.__doc__ = "An outcome: whether the question is settled, the answer, and how firmly it holds."
NOT_SETTLED = Outcome(False, None, None)
NOT_SHOWN_OPEN = Outcome(True, "not shown open", "firmly")   # the first stage of the method "bound"


def read_outcome(ret):
    """The outcome a decision function returned, as an Outcome.

    The forms accepted are these:

    - None, the string "cannot tell", or {"cannot tell": ...}: not settled;
    - {"settled": False}: not settled;
    - {"settled": True, "answer": words, "holds": words}: settled, where holds may be left out for "firmly";
    - an Outcome;
    - a non-empty string: settled with that answer, holding firmly;
    - True or False: settled with the answer "yes" or "no", holding firmly.

    Anything else raises FindError, because this module does not guess what a function meant.
    """
    if ret is None:
        return NOT_SETTLED
    if isinstance(ret, Outcome):
        if ret.settled is False:
            return NOT_SETTLED
        if ret.settled is True and _words(ret.answer) and _words(ret.holds):
            return ret
    elif isinstance(ret, bool):
        return Outcome(True, "yes" if ret else "no", "firmly")
    elif isinstance(ret, str):
        if ret == "cannot tell":
            return NOT_SETTLED
        if ret.strip():
            return Outcome(True, ret, "firmly")
    elif isinstance(ret, dict):
        if set(ret) == {"cannot tell"}:
            return NOT_SETTLED
        if "settled" in ret and set(ret) <= {"settled", "answer", "holds"}:
            if ret["settled"] is False:
                return NOT_SETTLED
            if ret["settled"] is True and _words(ret.get("answer")) and _words(ret.get("holds", "firmly")):
                return Outcome(True, ret["answer"], ret.get("holds", "firmly"))
    raise FindError("The decision function returned %r, which is not an outcome. An outcome is None or "
                    "\"cannot tell\" for not settled, an answer in words or True or False, or an object with "
                    "settled, answer and holds." % (ret,))


def _words(v):
    return isinstance(v, str) and bool(v.strip())


# --- the declaration of facts ---------------------------------------------------------------------------------------

class _Fact:
    """One declared fact: its name, what it takes, the values that are tried, and the fields of its hole."""

    def __init__(self, decl, place):
        if not isinstance(decl, dict):
            raise FindError("Fact %d of the declaration is not an object." % (place + 1))
        name = decl.get("name")
        if not _words(name):
            raise FindError("Fact %d of the declaration has no name." % (place + 1))
        stray = sorted(k for k in decl if k not in FACT_FIELDS)
        if stray:
            raise FindError("The fact %s has a field %s that a declared fact does not have." % (name, stray[0]))
        self.name, self.place = name, place
        self.takes = decl.get("takes", "so or not so")
        self.unit = decl.get("unit")
        self.amount = self.takes == "an amount"
        self.range = None
        if self.takes not in form.TAKES:
            raise FindError("The fact %s takes %r. A fact takes %s." % (name, self.takes, ", ".join(form.TAKES)))
        if self.unit is not None and (not self.amount or not _words(self.unit)):
            raise FindError("The fact %s has a unit, which only an amount has." % name)
        for f in AMOUNT_FIELDS:
            if f in decl and not self.amount:
                raise FindError("The fact %s has %s, which only an amount has." % (name, f))
        if self.takes == "so or not so":
            if decl.get("values", form.SO_OR_NOT_SO) != form.SO_OR_NOT_SO:
                raise FindError('The values of %s, which is so or not so, are "so" and "not so".' % name)
            self.values = list(form.SO_OR_NOT_SO)
            self.domain = list(self.values)
        elif self.takes == "one of":
            vs = decl.get("values")
            if not (isinstance(vs, list) and len(vs) >= 2 and all(_words(v) for v in vs)
                    and len(set(vs)) == len(vs)):
                raise FindError("The fact %s is one of a list, and its values are two or more different words."
                                % name)
            self.values = list(vs)
            self.domain = list(vs)
        else:
            if decl.get("values") not in (None, []):
                raise FindError("The fact %s is an amount. Its values are given as samples or thresholds." % name)
            self.values = []
            self.domain = self._ranged(decl) if "range" in decl else self._amounts(decl)
        self.needed_by = decl.get("needed_by")
        self.standing_wanted = decl.get("standing_wanted", ["source"])

    def _ranged(self, decl):
        """An amount declared by its range and step: no fixed values. The values are found in each state."""
        name = self.name
        other = sorted(k for k in ("samples", "thresholds", "places") if k in decl)
        if other:
            raise FindError("The amount %s is declared by a range and a step, and also has %s. Give one or the "
                            "other." % (name, other[0]))
        rg, step = decl.get("range"), decl.get("step")
        if not (isinstance(rg, list) and len(rg) == 2) or step is None:
            raise FindError("The range of %s is [low, high], two amounts as decimal strings, given with its step."
                            % name)
        try:
            self.range = cases.Range(rg[0], rg[1], step, decl.get("starts"), name)
        except cases.CasesError as e:
            raise FindError(str(e))
        return None

    def _amounts(self, decl):
        name = self.name
        for f in ("step", "starts"):
            if f in decl:
                raise FindError("The amount %s has %s, which only an amount declared by a range has." % (name, f))
        places = decl.get("places")
        if places is not None and (isinstance(places, bool) or not isinstance(places, int) or places < 0):
            raise FindError("The places of %s are not a whole number." % name)
        if "samples" in decl:
            got = decl["samples"]
            if not isinstance(got, list) or not got:
                raise FindError("The samples of %s are a list of amounts." % name)
            for s in got:
                if not isinstance(s, str) or harness.amount(s) is None:
                    raise FindError("The sample %r of %s is not an amount written as a decimal string." % (s, name))
            if len(set(got)) != len(got):
                raise FindError("The samples of %s name one amount twice." % name)
            return list(got)
        if "thresholds" in decl:
            ts = decl["thresholds"]
            amounts = []
            for t in ts if isinstance(ts, list) else [None]:
                a = t.get("amount") if isinstance(t, dict) else t
                if not isinstance(a, str) or harness.amount(a) is None:
                    raise FindError("A threshold of %s is not an amount written as a decimal string." % name)
                if isinstance(t, dict) and t.get("comparison", "at least") not in cases.COMPARISONS:
                    raise FindError("A threshold of %s has the comparison %r." % (name, t.get("comparison")))
                amounts.append(a)
            if not amounts:
                raise FindError("The thresholds of %s are empty." % name)
            return cases.samples(amounts, places)
        raise FindError("The amount %s has neither thresholds nor sample values. No amount is invented, so give "
                        "its thresholds or sample values." % name)

    def check_value(self, v):
        if self.amount:
            return isinstance(v, str) and harness.amount(v) is not None
        return v in self.values

    def described(self):
        """The declaration as data, for the piece's fingerprint."""
        return {"name": self.name, "takes": self.takes, "values": self.values, "unit": self.unit,
                "domain": self.domain if self.range is None else self.range.described()}


def declare(facts):
    """The declared facts, checked. Raises FindError naming the first fault."""
    if not isinstance(facts, (list, tuple)) or not facts:
        raise FindError("The facts are declared as a list of objects, one for each fact.")
    out = [_Fact(d, i) for i, d in enumerate(facts)]
    names = [f.name for f in out]
    for n in names:
        if names.count(n) > 1:
            raise FindError("The declaration names the fact %s twice." % n)
    return out


def _known(decl, known):
    known = dict(known or {})
    by_name = {f.name: f for f in decl}
    for k in sorted(known):
        if k not in by_name:
            raise FindError("The known fact %r is not declared." % (k,))
        if not by_name[k].check_value(known[k]):
            raise FindError("The known value %r of %s is not one of its values." % (known[k], k))
    return known


# --- calls and the record of outcomes ---------------------------------------------------------------------------------

class _Stop(Exception):
    """The step limit was reached."""


class _Breach(Exception):
    """The decision function changed a settled answer when more facts were supplied."""


class _Calls:
    def __init__(self, limit):
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise FindError("The limit is a whole number of calls, one or more.")
        self.limit = limit
        self.n = 0

    def spend(self):
        if self.n >= self.limit:
            raise _Stop()
        self.n += 1


def _key(assign):
    return frozenset(assign.items())


def _plus(assign, i, v):
    """The assignment with fact i given the value v."""
    out = dict(assign)
    out[i] = v
    return out


class _Question:
    """One question: its decision function, the facts, what is known, and every outcome worked out so far.

    Two records are kept. The record of calls holds the outcome the decision function returned for each assignment
    {place: value} added to what is known; a call repeated with the same facts is answered from it. The record of
    outcomes holds the outcome the search works with. Where settle is "answered" the two are the same. Where settle
    is "stable", an outcome counts as settled only when it is stable: when every state reached by supplying further
    facts gives the same outcome (specification 14).
    """

    def __init__(self, question, decide, decl, known, calls, settled=None, unsettled=None, settle="answered"):
        self.question, self.decide, self.decl, self.known, self.calls = question, decide, decl, known, calls
        self.settled_cb, self.unsettled_cb = settled, unsettled
        self.settle = settle
        self.unknown = [f.place for f in decl if f.name not in known]
        self.record = {}            # the record of calls
        self.postings = {}          # (place, value) -> the keys of the record of calls that hold it, in order, kept
                                    # under settle "stable", where counterexample() reads it
        self.active = {}            # the record of outcomes
        self.new = collections.deque()   # keys of the record of outcomes not yet looked at by _probe
        self.noted = set()          # keys whose openness has been counted
        self.open_seen = collections.Counter()   # (place, value) -> open outcomes it was part of
        self.open_group = {}        # frozenset of places -> an open assignment over exactly those places
        self.cex = {}               # key -> the key of a state reached from it whose call gave another outcome
        self.stable_keys = []       # keys shown stable, none holding another
        self.interesting = {}       # outcome -> keys whose outcome differs from the outcome with what is known
        self.root = None            # the outcome with what is known
        self.walked = set()
        self.probed = set()
        self.spread = set()
        self.ranged = {i for i in self.unknown if decl[i].range is not None}
        self.range_values = {}      # (place, the state without it) -> the values of a ranged amount in that state

    # -- the values of a fact --------------------------------------------------------------------------------------
    def values(self, i, state):
        """The values of fact i tried in the state {place: value}. For a fact with fixed values they are its declared
        values. For an amount declared by a range they are the amounts either side of each boundary found along it,
        with the other facts of the state held, or its low limit where none is found (specification 22)."""
        if i not in self.ranged:
            return self.decl[i].domain
        base = {p: v for p, v in state.items() if p != i}
        key = (i, _key(base))
        got = self.range_values.get(key)
        if got is None:
            rng = self.decl[i].range
            got = rng.values(lambda k: self.raw(_plus(base, i, rng.at(k))))
            self.range_values[key] = got
        return got

    def value_order(self, i, v):
        """The place of a value among the values of fact i: the place in the declaration, or the amount."""
        if self.decl[i].range is not None:
            return cases.amount(v)
        return self.decl[i].domain.index(v)

    # -- calls ---------------------------------------------------------------------------------------------------
    def raw(self, assign):
        """The outcome the decision function gives with the assignment {place: value} added to what is known."""
        key = _key(assign)
        got = self.record.get(key)
        if got is None:
            self.calls.spend()
            m = dict(self.known)
            m.update({self.decl[i].name: v for i, v in assign.items()})
            try:
                ret = self.decide(types.MappingProxyType(m))
            except Exception as e:  # the function's own fault is named, and the search stops
                raise FindError("The decision function for %r raised %s: %s, given the facts %r." % (
                    self.question, type(e).__name__, e, m))
            got = read_outcome(ret)
            self.record[key] = got
            if self.settle == "stable":
                for pair in key:
                    self.postings.setdefault(pair, {})[key] = None
        return got

    def outcome(self, assign):
        """The outcome the search works with, for the assignment added to what is known."""
        key = _key(assign)
        got = self.active.get(key)
        if got is None:
            got = self.raw(assign) if self.settle == "answered" else self._stable_outcome(assign, key)
            self.active[key] = got
            self.new.append(key)
            if not got.settled:
                self._note_open(key)
        return got

    def _note_open(self, key):
        if key in self.noted:
            return
        self.noted.add(key)
        for pair in key:
            self.open_seen[pair] += 1
        self.open_group.setdefault(frozenset(i for i, _ in key), dict(key))

    # -- stability -------------------------------------------------------------------------------------------------
    def _stable_outcome(self, assign, key):
        o = self.raw(assign)
        if o.settled and self.counterexample(assign, key, o) is not None:
            return NOT_SETTLED
        return o

    def implied(self, key):
        """The outcome of a state that holds a state shown stable, without a call; None where none is known."""
        for t in self.stable_keys:
            if t <= key:
                return self.record[t]
        return None

    def counterexample(self, assign, key, o):
        """The key of a state reached from the assignment whose call gives another outcome than o, or None when the
        assignment's outcome is stable. The record of calls is read first, then the states reached by supplying
        further facts, fewest facts first and one value of each group first. A stable state is remembered, and every
        state that holds it is known to give its outcome."""
        if key in self.cex:
            return self.cex[key]
        if self.implied(key) is not None:
            return None
        pools = [self.postings.get(pair, {}) for pair in key]
        # The keys that hold this one come in the order of the calls whichever pool is read, so the first found does
        # not depend on the order of a set.
        pool = min(pools, key=len) if pools else self.record
        for c in list(pool):
            if key <= c and self.record[c] != o:
                self.cex[key] = c
                return c
        for _, e in self.extensions(assign):
            ekey = _key(e)
            if self.implied(ekey) == o:
                continue
            if self.raw(e) != o:
                self.cex[key] = ekey
                return ekey
        self.stable_keys = [t for t in self.stable_keys if not key <= t] + [key]
        return None

    # -- the order in which values and states are tried ------------------------------------------------------------
    def reps(self, i):
        """The values of fact i with one value of each group first. A group holds the values that gave the same
        outcome in every case tried with each value of the fact: here, with each value added to what is known."""
        dom = self.decl[i].domain
        firsts = {}
        for v in dom:
            firsts.setdefault(self.active.get(frozenset([(i, v)])), v)
        return list(firsts.values())         # in the order of the declaration, as each was first met

    def products(self, combo, base=None):
        """Every assignment of values to the facts of combo: one value of each group of each fact first. An amount
        declared by a range takes the values found in the state of base with the other facts of combo, those with
        fixed values first."""
        if self.ranged and self.ranged.intersection(combo):
            yield from self._ranged_products(combo, base or {})
            return
        reps = [self.reps(i) for i in combo]
        tried = set()
        for vals in itertools.product(*reps):
            tried.add(vals)
            yield vals
        if all(len(r) == len(self.decl[i].domain) for r, i in zip(reps, combo)):
            return
        for vals in itertools.product(*[self.decl[i].domain for i in combo]):
            if vals not in tried:
                yield vals

    def _ranged_products(self, combo, base):
        fixed = [i for i in combo if i not in self.ranged]
        ranged = [i for i in combo if i in self.ranged]

        def nest(state, rest):
            if not rest:
                yield state
                return
            i = rest[0]
            for v in self.values(i, state):
                yield from nest(_plus(state, i, v), rest[1:])
        for vals in (self.products(tuple(fixed)) if fixed else [()]):
            state = dict(base)
            state.update(zip(fixed, vals))
            for full in nest(state, ranged):
                yield tuple(full[i] for i in combo)

    def extensions(self, base):
        """(size, state) for every state reached from base by supplying further facts, fewest facts first."""
        free = [i for i in self.unknown if i not in base]
        for k in range(1, len(free) + 1):
            for combo in itertools.combinations(free, k):
                for vals in self.products(combo, base):
                    e = dict(base)
                    e.update(zip(combo, vals))
                    yield k, e

    def open_first(self, i):
        """The values of fact i, those seen most often in open outcomes first."""
        dom = self.decl[i].domain
        seen = self.open_seen
        return [dom[j] for j in sorted(range(len(dom)), key=lambda j: (-seen[(i, dom[j])], j))]

    # -- settling ------------------------------------------------------------------------------------------------
    def named(self, assign):
        return {self.decl[i].name: v for i, v in sorted(assign.items())}

    def is_settled(self, assign):
        """Whether the assignment settles the question, taking the engine's two shortcuts first where given. Under
        settle "stable" the shortcut settled is not used, because it speaks of the answer and not of its stability."""
        if self.settle == "answered" and self.settled_cb is not None and self.settled_cb(self.named(assign)):
            return True
        if self.unsettled_cb is not None and self.unsettled_cb(self.named(assign)):
            self._note_open(_key(assign))
            return False
        return self.outcome(assign).settled

    def settles(self, group):
        """None when every combination of values of the group settles the question; else one that does not.

        An open assignment over exactly the group, already seen, is returned without a call. Next, each open
        assignment already seen over the group less one fact is tried with that fact added, at the value seen most
        often in open outcomes. Then every combination is tried, the values seen most often in open outcomes first.
        """
        idx = sorted(group)
        seen = self.open_group.get(frozenset(idx))
        if seen is not None:
            return dict(seen)
        if self.ranged.intersection(idx):
            for x in idx:
                base = self.open_group.get(frozenset(i for i in idx if i != x))
                if base is not None:
                    a = _plus(base, x, self.values(x, base)[0] if x in self.ranged else self.open_first(x)[0])
                    if not self.is_settled(a):
                        return a
            for vals in self.products(tuple(idx)):
                a = dict(zip(idx, vals))
                if not self.is_settled(a):
                    return a
            return None
        for x in idx:
            base = self.open_group.get(frozenset(i for i in idx if i != x))
            if base is not None:
                a = _plus(base, x, self.open_first(x)[0])
                if not self.is_settled(a):
                    return a
        for vals in itertools.product(*[self.open_first(i) for i in idx]):
            a = dict(zip(idx, vals))
            if not self.is_settled(a):
                return a
        return None


# --- what each fact can change ----------------------------------------------------------------------------------

def _found(q, res, i, less, more):
    """Record that fact i can change the outcome: the outcomes of less and of more, which differ only in i, differ.
    The pair is kept as the cases that show it, as two states whose calls give different outcomes (specification
    16). Under settle "stable" a pair of stable outcomes is turned into such a pair, with at most two further calls.
    Where the engine passed a shortcut, the two states are called if they have not been."""
    if i in res["relevant"]:
        return
    if q.settle == "stable":
        less, more = _raw_pair(q, less, more, i)
    elif q.settled_cb is not None or q.unsettled_cb is not None:
        # An outcome taken from a shortcut was not called. The two calls are made here, so that the cases shown are
        # in the record of calls.
        if q.raw(less) == q.raw(more):
            raise FindError("A shortcut is wrong for %r: it told the facts %r and %r apart, and the decision "
                            "function gives both the same outcome." % (q.question, q.named(less), q.named(more)))
    res["shown"][i] = (dict(less), dict(more))
    res["relevant"].add(i)


def _raw_pair(q, a, b, t):
    """Two states that differ only in fact t and whose calls give different outcomes, from two states a and b = a
    with t whose stable outcomes differ. Where the calls of a and b agree, both are settled with one answer, b is
    stable and a is not. A state c reached from a then gives another outcome, and c, c with t as in b, and c
    without t give the pair."""
    ra, rb = q.raw(a), q.raw(b)
    if ra != rb:
        return a, b
    c = dict(q.cex[_key(a)])
    if t not in c:
        pair = c, _plus(c, t, b[t])
    else:
        d = {k: v for k, v in c.items() if k != t}
        pair = (d, c) if q.raw(d) != q.raw(c) else (d, _plus(d, t, b[t]))
    for x in pair:
        q.raw(x)
    return pair


def _probe(q, res, targeted=True):
    """Look for facts that can change the outcome among the cases already seen (specification 15).

    Each state whose outcome differs from the outcome with what is known is walked back: its facts not yet shown to
    matter are taken away one at a time while the outcome stays the same, and the first one whose removal changes it
    can change the outcome. Then, where targeted, each fact not yet shown to matter is added to a few of those states,
    taken in turn from each outcome, with each of its values, one value of each of its groups first. Before that, the
    facts already shown to matter are varied in a few of those states (_spread), so that states of other outcomes are
    among them. A fact found here is confirmed by the two calls that show it. A fact not found is left to the full
    search."""
    if res["ways_only"]:
        q.new.clear()
        return
    while q.new:
        key = q.new.popleft()
        o = q.active[key]
        if o == q.root:
            continue
        q.interesting.setdefault(o, []).append(key)
        places = frozenset(i for i, _ in key)
        if places in q.walked or places <= res["relevant"]:
            continue
        q.walked.add(places)
        cur, oc = dict(key), o
        for t in sorted(places):
            if t in res["relevant"]:
                continue
            less = {i: v for i, v in cur.items() if i != t}
            if q.outcome(less) != oc:
                _found(q, res, t, less, cur)
                break
            cur = less
    if not targeted:
        return
    if _spread(q, res):
        _probe(q, res, targeted=False)
    for t in q.unknown:
        if t in res["relevant"]:
            continue
        tried = 0
        buckets = [list(v) for _, v in sorted(q.interesting.items(), key=lambda kv: _outcome_order(kv[0]))]
        place = 0
        while tried < PROBE_STATES and any(buckets):
            bucket = buckets[place % len(buckets)]
            place += 1
            if not bucket:
                continue
            key = bucket.pop(0)
            if (t, key) in q.probed or any(i == t for i, _ in key):
                continue
            q.probed.add((t, key))
            tried += 1
            base = dict(key)
            here = q.outcome(base)
            for (v,) in q.products((t,), base):
                more = _plus(base, t, v)
                if q.outcome(more) != here:
                    _found(q, res, t, base, more)
                    break
            if t in res["relevant"]:
                break


def _spread(q, res):
    """Vary each fact already shown to matter over its values, in the first few states of each outcome seen, so that
    states with other outcomes are seen. Each fact is varied once for each set of facts. Returns whether any call was
    made."""
    made = False
    for _, keys in sorted(q.interesting.items(), key=lambda kv: _outcome_order(kv[0])):
        for key in list(keys[:SPREAD_STATES]):
            places = frozenset(i for i, _ in key)
            for r in sorted(places & res["relevant"]):
                if (r, places) in q.spread:
                    continue
                q.spread.add((r, places))
                for (v,) in q.products((r,), {i: v for i, v in key if i != r}):
                    q.outcome(_plus(dict(key), r, v))
                    made = True
    return made


def _outcome_order(o):
    return (o.settled, o.answer or "", o.holds or "")


# --- the ways -----------------------------------------------------------------------------------------------------

def _confirm(q, res, way):
    """The cases that show each fact of a confirmed way can change the outcome: the way without the fact leaves the
    question open for some values, and the fact with any value then settles it. The calls are mostly in the record."""
    if res["ways_only"]:
        return
    for t in sorted(way):
        if t in res["relevant"]:
            continue
        a = q.settles(way - {t})
        if a is None:
            raise _Breach()
        _found(q, res, t, a, _plus(a, t, q.values(t, a)[0]))


def _ways_by_size(q, res):
    """Smallest settling sets tried by size (search.minimal_sets_by_search). Each set is appended to the ways as it is
    confirmed, so that a stop at the limit keeps the ways already confirmed. Between sizes the cases seen so far are
    read again for facts that can change the outcome."""
    found = res["ways"]
    size = [0]

    def prop(s):
        if len(s) > size[0]:
            size[0] = len(s)
            _probe(q, res)
        ok = bool(s) and q.settles(s) is None
        if ok:
            _confirm(q, res, frozenset(s))
            found.append(frozenset(s))
        _probe(q, res, targeted=False)
        return ok
    sets, complete = search.minimal_sets_by_search(q.unknown, prop, budget=sys.maxsize)
    return [frozenset(s) for s in sets], complete


def _proper_subsets(group):
    items = sorted(group)
    for k in range(1, len(items)):
        for combo in itertools.combinations(items, k):
            yield frozenset(combo)


def _derive(q, unsettled):
    """The sets that every settling set must meet, shown by one assignment that leaves the question open.

    The assignment is first extended, fact by fact in the order of declaration, with the first value of each fact
    that still leaves the question open. The facts that could not be added are the set D: every value of each of them
    settles the question. Two complete assignments are then made that differ in one fact of D. Where their outcomes
    differ, every settling set must contain that fact. Where no such pair is found, every settling set must meet D.
    Both rest on the function keeping its answers, which is checked on the way.
    """
    assign = dict(unsettled)
    rest = []
    for i in q.unknown:
        if i in assign:
            continue
        for v in q.values(i, assign):
            trial = dict(assign)
            trial[i] = v
            if not q.is_settled(trial):
                assign = trial
                break
        else:
            rest.append(i)
    if not rest:
        return [frozenset()]
    base = dict(assign)
    for i in rest:
        base[i] = q.values(i, base)[0]
    ob = q.outcome(base)
    singles = []
    for i in rest:
        _keeps(q, assign, i, base[i], ob)
        for v in q.values(i, base)[1:]:
            other = dict(base)
            other[i] = v
            oc = q.outcome(other)
            _keeps(q, assign, i, v, oc)
            if oc != ob:
                singles.append(frozenset([i]))
                break
    return singles or [frozenset(rest)]


def _keeps(q, assign, i, v, complete_outcome):
    """Raise _Breach if the record shows the assignment with i=v settled to another outcome than its completion."""
    a = dict(assign)
    a[i] = v
    got = q.active.get(_key(a))
    if got is not None and got.settled and got != complete_outcome:
        raise _Breach()


def _sweep(q):
    """Raise _Breach if the record holds a settled outcome that a fuller assignment changed."""
    postings = {}
    keys = list(q.active)
    for n, k in enumerate(keys):
        for pair in k:
            postings.setdefault(pair, set()).add(n)
    for n, k in enumerate(keys):
        o = q.active[k]
        if not o.settled or not k:
            continue
        for m in set.intersection(*[postings[p] for p in k]):
            if m != n and q.active[keys[m]] != o:
                raise _Breach()


def _ways_by_proofs(q, res):
    """Smallest settling sets found from the cases that show a question open (specification 9.3).

    Each assignment that leaves the question open yields sets that every settling set must meet (_derive). The
    smallest sets that meet all of them so far (search.minimal_hitting_sets) are the sets to try. Each is
    tested by the definition. A set that settles the question is checked to be smallest by testing each of its
    proper subsets, and is then a way. A set that fails yields a new assignment, and the search goes on. The
    search ends when every such set settles the question.
    """
    found = res["ways"]
    must_meet = []
    confirmed = set()
    while True:
        hs = sorted(search.minimal_hitting_sets(must_meet), key=lambda h: (len(h), sorted(h)))
        progress = False
        for h in hs:
            if h in confirmed:
                continue
            open_case = q.settles(h)
            if open_case is None:
                for sub in _proper_subsets(h):
                    if q.settles(sub) is None:
                        raise _Breach()
                _confirm(q, res, h)
                confirmed.add(h)
                found.append(h)
                continue
            must_meet.extend(_derive(q, open_case))
            _probe(q, res, targeted=False)
            progress = True
            break
        if not progress:
            _sweep(q)
            return hs, True


class _BoundQuestion(_Question):
    """The question of the first stage of the method "bound". Its outcome for an assignment is "not settled" where
    the caller's function `unsettled` shows the assignment open, and one settled outcome everywhere else. The calls
    of `unsettled` are counted apart from the calls of the decision function, under the same limit."""

    def __init__(self, q):
        _Question.__init__(self, q.question, None, q.decl, q.known, _Calls(q.calls.limit))
        self.shown_open = q.unsettled_cb

    def raw(self, assign):
        key = _key(assign)
        got = self.record.get(key)
        if got is None:
            self.calls.spend()
            named = self.named(assign)
            try:
                is_open = self.shown_open(named)
            except Exception as e:
                raise FindError("The function unsettled for %r raised %s: %s, given the facts %r." % (
                    self.question, type(e).__name__, e, named))
            got = NOT_SETTLED if is_open else NOT_SHOWN_OPEN
            self.record[key] = got
        return got


def _ways_by_bound(q, res):
    """Smallest settling sets of a function whose settled answers can change back (specification 9.3).

    The caller's function `unsettled` returns true only where the question is open, and is kept under removal of
    facts. The first stage finds, by the method of proofs applied to that function alone, the smallest sets of facts
    no assignment of which it shows open. That method is exact here, because what the function does not show open
    stays so when facts are added. Every settling set is such a set, so every way contains one of them. The second
    stage tries the sets that contain one of them, by size (search.minimal_sets_above), each by the definition with
    the decision function. A way found is checked against all of its proper subsets.

    _Breach is raised, and the method "size" is then used, where the first stage cannot be used: with an amount
    declared by a range, whose values are found from the decision function in each state; where `unsettled` does
    not show the question open with what is known; where the first stage sees that `unsettled` is not kept, or
    reaches the limit; and where a proper subset of a way settles the question.
    """
    if q.ranged:
        raise _Breach()
    first = _BoundQuestion(q)
    try:
        first.root = first.outcome({})
        if first.root.settled:
            raise _Breach()
        seeds, _ = _ways_by_proofs(first, _fresh("proofs", ways_only=True))
    except _Stop:
        raise _Breach()
    res["bound"] = {"calls": first.calls.n, "sets": len(seeds)}
    found = res["ways"]
    size = [0]

    def prop(s):
        if len(s) > size[0]:
            size[0] = len(s)
            _probe(q, res)
        ok = bool(s) and q.settles(s) is None
        if ok:
            for sub in _proper_subsets(s):
                if q.settles(sub) is None:
                    raise _Breach()
            _confirm(q, res, frozenset(s))
            found.append(frozenset(s))
        _probe(q, res, targeted=False)
        return ok
    sets, complete = search.minimal_sets_above(q.unknown, prop, seeds, budget=sys.maxsize)
    if not complete:
        raise _Stop()
    return [frozenset(s) for s in sets], True


def _ways(q, method, res):
    res["method"] = method
    if method in ("proofs", "bound"):
        try:
            return _ways_by_proofs(q, res) if method == "proofs" else _ways_by_bound(q, res)
        except _Breach:
            res["method"] = "size"
            res["ways"] = []
            res.pop("bound", None)
    return _ways_by_size(q, res)


# --- the work for one question --------------------------------------------------------------------------------------

def _fresh(method, ways_only=False):
    return {"outcome": None, "rows": {}, "row values": {}, "relevant": set(), "shown": {}, "ways": [],
            "ways_done": False, "finished": False, "method": method, "looked": False,
            "stage": "the outcome with what is known", "stuck": None, "ways_only": ways_only}


def _work(q, method, ways_only=False):
    """Work out one question. Returns what was found, and stops quietly at the step limit.

    The order is: the outcome with what is known; what each value of each unknown fact decides; the facts that the
    cases seen so far show can change the outcome; the ways, with the cases seen read again between sizes; and
    the full search for whether each remaining fact can change the outcome (specification 15)."""
    res = _fresh(method, ways_only)
    try:
        res["outcome"] = out0 = q.root = q.outcome({})
        if out0.settled:
            res["finished"] = res["ways_done"] = True
            return res
        if not ways_only:
            res["stage"] = "what each value of each unknown fact would decide"
            for i in q.unknown:
                vals = q.values(i, {})
                row = [q.outcome({i: v}) for v in vals]
                res["rows"][i] = row
                res["row values"][i] = vals
                for v, o in zip(vals, row):
                    if o != out0:
                        _found(q, res, i, {}, {i: v})
                        break
            res["stage"] = "the ways of settling the question"
            _probe(q, res)
        res["stage"] = "the ways of settling the question"
        res["looked"] = True
        found, _ = _ways(q, method, res)
        res["ways"], res["ways_done"] = list(found), True
        if ways_only:
            res["finished"] = True
            return res
        res["stage"] = RELEVANCE_STAGE
        _probe(q, res)
        _relevance(q, res)
        if not res["relevant"]:
            res["stuck"] = _examples(q)
        res["finished"] = True
    except _Stop:
        pass
    return res


def _relevance(q, res):
    """Settle, for each unknown fact not yet shown to matter, whether some state of knowledge exists in which
    supplying it changes the outcome. States are tried by size, so that the cheapest witnesses come first. Within a
    size, the sets of facts that hold most facts already shown to matter are tried first, in the order of the
    declaration, and one value of each group of each fact is tried before the others."""
    undecided = {i for i in q.unknown if i not in res["relevant"]}
    if not undecided:
        return
    n = len(q.unknown)
    for k in range(2, n + 1):
        combos = itertools.combinations(q.unknown, k)
        if math.comb(n, k) <= SORTED_COMBOS:
            combos = sorted(combos, key=lambda c: -sum(1 for i in c if i in res["relevant"]))
        for combo in combos:
            if not undecided.intersection(combo):
                continue
            for vals in q.products(combo):
                s = dict(zip(combo, vals))
                here = q.outcome(s)
                for t in combo:
                    if t in undecided:
                        less = {i: v for i, v in s.items() if i != t}
                        if q.outcome(less) != here:
                            _found(q, res, t, less, s)
                            undecided.discard(t)
                if not undecided:
                    return
                if not undecided.intersection(combo):
                    break


def _examples(q):
    """Up to two complete cases in which the question stays open: every unknown fact at its first value, and every
    unknown fact at its last value. The search reaches this only when it has shown that no fact can change the
    outcome, so that every complete case leaves the question open."""
    picks = [{}, {}]
    for i in q.unknown:
        picks[0][i] = q.values(i, picks[0])[0]
        picks[1][i] = q.values(i, picks[1])[-1]
    if picks[0] == picks[1]:
        picks = picks[:1]
    out = []
    for a in picks:
        q.outcome(a)
        q.raw(a)
        e = dict(q.known)
        e.update({q.decl[i].name: v for i, v in a.items()})
        out.append({f.name: e[f.name] for f in q.decl})
    return out


# --- building the holes ---------------------------------------------------------------------------------------------

def _piece(piece, version, decl, functions):
    if isinstance(piece, dict):
        return dict(piece)
    name = piece if piece is not None else "decision function"
    if not _words(name):
        raise FindError("The piece is named by a non-empty string, or given as a piece reference.")
    data = {"piece": name, "version": version, "facts": [f.described() for f in decl],
            "functions": [harness.source_fingerprint(fn) for fn in functions]}
    return {"piece": name, "version": version, "fingerprint": form.fingerprint(data)}


def _case(case, known):
    if isinstance(case, dict):
        return dict(case)
    if isinstance(case, str):
        return {"name": case, "fingerprint": form.fingerprint({"case": case})}
    if case is not None:
        raise FindError("A case is named by a string, or given as a case reference.")
    if not known:
        return None
    return {"name": None, "fingerprint": form.fingerprint({"known": known})}


def _questions(decide, question):
    qs = [question] if isinstance(question, str) else list(question) if isinstance(question, (list, tuple)) else None
    if not qs or not all(_words(x) for x in qs) or len(set(qs)) != len(qs):
        raise FindError("The question is a non-empty string, or a list of different questions.")
    if isinstance(decide, dict):
        missing = [x for x in qs if not callable(decide.get(x))]
        if missing:
            raise FindError("No decision function is given for the question %r." % missing[0])
        return qs, [decide[x] for x in qs]
    if not callable(decide):
        raise FindError("The decision function cannot be called.")
    if len(qs) > 1:
        raise FindError("Several questions need a decision function each: give a mapping from question to "
                        "function.")
    return qs, [decide]


def _row(f, question, value, o):
    lead = ("range", "exactly %s" % value) if f.amount else ("value", value)
    return {lead[0]: lead[1], "question": question,
            "outcome": o.answer if o.settled else NOT_SETTLED_OUTCOME,
            "holds": o.holds if o.settled else NOT_SETTLED_HOLDS}


def _assemble(questions, results, decl, piece_ref, case_ref, owner, calls, method, of=None, engine=None,
              internal=(), settle="answered", time=None, meanwhile=None):
    holes, ways_ = [], []
    keys = {}
    for f in decl:
        blocks = [q for q in questions if f.place in results[q]["relevant"] and f.place in results[q]["rows"]]
        if not blocks:
            continue
        rows = [_row(f, q, v, o) for q in blocks
                for v, o in zip(results[q]["row values"][f.place], results[q]["rows"][f.place])]
        shown = [c for q in blocks for c in _shown(results[q], decl, q, f.place)]
        raw = {"form": "hole/1", "kind": "missing fact", "about": [f.name], "in": [piece_ref], "case": case_ref,
               "blocks": [{"question": q, "stands": "open"} for q in blocks], "for_whom": "holder of the case",
               "owner": owner, "position": [f.place], "thing": f.name, "takes": f.takes, "values": list(f.values),
               "unit": f.unit,
               "needed_by": f.needed_by if f.needed_by is not None else {"not worked out": NO_STATEMENTS},
               "each_value": rows, "may_be_unknown": True, "standing_wanted": f.standing_wanted,
               "shown_by": shown}
        if time and f.name in time:
            raw["time"] = form._copy(time[f.name])
        if meanwhile and f.name in meanwhile:
            raw["meanwhile"] = form._copy(meanwhile[f.name])
        h = form.finish(raw, internal)
        holes.append(h)
        keys[f.place] = h["key"]
    for n, q in enumerate(questions):
        r = results[q]
        if r["stuck"]:
            known_order = [f for f in decl if f.name in r["known"]]
            raw = {"form": "hole/1", "kind": "missing rule", "about": [q], "in": [piece_ref], "case": case_ref,
                   "blocks": [{"question": q, "stands": "open"}], "for_whom": "owner", "owner": owner,
                   "position": [n], "target": q,
                   "unsettled": [{"thing": f.name, "value": r["known"][f.name]} for f in known_order],
                   "examples": r["stuck"], "form_wanted": {"not worked out": NO_FORM}, "choice": None,
                   "needed_by": [{"question": q, "stands": "open"}],
                   "shown_by": [_case_words(q, e, r["calls of"](e)) for e in r["stuck"]]}
            h = form.finish(raw, internal)
            holes.append(h)
            ways_.append({"question": q, "ways": [[h["key"]]], "complete": True})
            continue
        if not any(q in [b["question"] for b in h["blocks"]] for h in holes):
            continue
        ways_.append({"question": q, "ways": [[keys[i] for i in sorted(w)] for w in r["ways"]],
                      "complete": r["ways_done"]})
    unfinished = [q for q in questions if not results[q]["finished"]]
    limits = []
    if unfinished:
        limits.append(_notice(questions, results, unfinished, decl, calls, method, holes))
    return form.make_set(of=of or {"questions": list(questions)}, holes=holes, ways=ways_, limits=limits,
                         not_mapped=[], complete=not unfinished, engine=engine or dict(ENGINE), internal=internal,
                         search=_search_record(questions, results, calls, settle))


def _search_record(questions, results, calls, settle):
    """The record of the search (specification 17): the calls of the decision functions, the reading of an answer,
    and for each question the method that found its ways, or null where no search for ways was made."""
    return {"calls": calls.n, "settle": settle,
            "questions": [{"question": q, "method": results[q]["method"] if results[q]["looked"] else None}
                          for q in questions]}


def _case_words(question, facts, o):
    """A case as the format holds it: the question, the facts, and the outcome the decision function gave."""
    return {"question": question, "facts": dict(facts), "outcome": o.answer if o.settled else NOT_SETTLED_OUTCOME,
            "holds": o.holds if o.settled else NOT_SETTLED_HOLDS}


def _shown(r, decl, question, place):
    """The two cases that show the fact at place can change the outcome of the question."""
    less, more = r["shown"][place]
    return [_case_words(question, r["facts of"](a), r["calls of"](r["facts of"](a))) for a in (less, more)]


def _notice(questions, results, unfinished, decl, calls, method, holes):
    remains = []
    for q in unfinished:
        r = results[q]
        left = [f.name for f in decl if f.place in r["unknown"] and f.place not in r["relevant"]]
        if r["stage"] == RELEVANCE_STAGE:
            remains.append("For the question \"%s\", it was not found whether %s can change the outcome." % (
                q, _join(left)))
        else:
            remains.append("For the question \"%s\", the work not done begins with %s." % (q, r["stage"]))
            if r["rows"] and left and len(r["rows"]) == len(r["unknown"]):
                remains.append("For the question \"%s\", it was not found whether %s can change the outcome." % (
                    q, _join(left)))
    steps = [{"step": "Run the search again with a limit of %s calls of the decision function." % format(
        calls.limit * 10, ","), "cost": None}]
    if method == "size" and any(not results[q]["ways_done"] for q in unfinished):
        steps.append({"step": "Find the ways from proofs (method \"proofs\"). It needs fewer calls where the "
                              "decision function keeps its answers when more facts are supplied.", "cost": None})
    return {"form": "limit/1",
            "limit": "The search for missing facts reached its limit of %s calls of the decision function." % format(calls.limit, ","),
            "how_far": {"calls": calls.n, "questions finished": len(questions) - len(unfinished),
                        "missing facts found": sum(1 for h in holes if h["kind"] == "missing fact"),
                        "ways found": sum(len(results[q]["ways"]) for q in questions)},
            "remains": remains, "next_steps": steps, "threshold": None, "ends": None, "width": None,
            "blocks": [{"question": q, "stands": "open"} for q in unfinished]}


def _join(items):
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return "%s and %s" % (", ".join(items[:-1]), items[-1])


# --- the public calls ---------------------------------------------------------------------------------------------

def _check_settle(settle):
    if settle not in SETTLE:
        raise FindError("The option settle is \"answered\" or \"stable\", not %r." % (settle,))


def _run(decide, facts, question, known, limit, method, settled, unsettled, ways_only=False, settle="answered"):
    if method not in METHODS:
        raise FindError("The method is \"size\", \"proofs\" or \"bound\", not %r." % (method,))
    if method == "bound" and unsettled is None:
        raise FindError("The method \"bound\" needs the function unsettled, which returns true only for an "
                        "assignment that leaves the question open and is kept when facts are left out.")
    _check_settle(settle)
    decl = declare(facts)
    known = _known(decl, known)
    questions, functions = _questions(decide, question)
    calls = _Calls(limit)
    results = {}
    by_name = {f.name: f.place for f in decl}
    for q, fn in zip(questions, functions):
        qq = _Question(q, fn, decl, known, calls, settled, unsettled, settle)
        r = _work(qq, method, ways_only) if calls.n < calls.limit else _fresh(method, ways_only)
        r["unknown"] = qq.unknown
        r["known"] = known
        r["facts of"] = lambda a, qq=qq: _facts_of(qq, a)
        r["calls of"] = lambda named, qq=qq: qq.record[_key({by_name[n]: v for n, v in named.items()
                                                            if n not in known})]
        results[q] = r
    return decl, known, questions, functions, calls, results


def _facts_of(q, assign):
    """The facts of a case: what is known with the assignment added, in the order of the declaration."""
    m = dict(q.known)
    m.update({q.decl[i].name: v for i, v in assign.items()})
    return {f.name: m[f.name] for f in q.decl if f.name in m}


def facts(decide, facts, question, known=None, limit=DEFAULT_LIMIT, *, method="size", settled=None,
          unsettled=None, piece=None, version=None, owner=None, case=None, engine=None, settle="answered", time=None,
          meanwhile=None):
    """A finished hole set of what is missing for the question, found by calling decide (specification 9.2).

    decide: the decision function, or for several questions a mapping from question to function.
    facts: the declaration, a list of {"name", "takes", "values"} with, for an amount, "samples" or "thresholds"
    (and optionally "places" and "unit"); optionally "needed_by" (statement references) and "standing_wanted".
    question: the question, or a list of questions.
    known: the facts already supplied, {name: value}.
    limit: the most calls of the decision function that are made.
    method: "size" (the default), "proofs" or "bound" for the ways (specification 9.3). "bound" needs unsettled.
    settled, unsettled: the engine's two shortcuts, each called with an assignment {name: value} of unknown facts.
    settled(assignment) true says the assignment is known to settle the question; unsettled(assignment) true proves
    that it does not. They are used only in the search for ways.
    piece, version, owner, case, engine: the fields of the holes and the set (specification 9.2).
    settle: "answered" (the default), under which an answer the function gives settles the question, or "stable",
    under which an answer settles it only when no further facts can change it (specification 14).
    time: {fact name: the field time of its missing fact} (specification 1.10). The time given for a fact is put on
    that fact's missing fact, where it has one, and on no other hole.
    meanwhile: {fact name: the field meanwhile of its missing fact} (specification 1.11), put on the hole as time is.
    What stands is never worked out here: a decision function does not say.

    A date on the hole of one fact, and what stands while it is not known:

    >>> wanted = {"from": None, "until": "2027-03-05", "at_close": "stays wanted", "if_unfilled": None}
    >>> stands = {"what_stands": "the parcel stays here", "kept_by": None, "ground": "bare fact", "stated_in": [],
    ...           "in_fact": "so", "instead": None, "bears_on": []}
    >>> holes = facts(lambda f: {"so": "yes", "not so": "no"}.get(f.get("it is paid")),
    ...               [{"name": "it is paid", "takes": "so or not so"}], "Is it sent?", piece="dispatch",
    ...               time={"it is paid": {"wanted": wanted, "true_of": None, "good_for": None}},
    ...               meanwhile={"it is paid": stands})
    >>> hole = holes["holes"][0]
    >>> hole["time"]["wanted"]["until"], hole["meanwhile"]["what_stands"]
    ('2027-03-05', 'the parcel stays here')
    """
    names = [f.get("name") for f in facts if isinstance(f, dict)] if isinstance(facts, (list, tuple)) else []
    for field, given in (("time", time), ("meanwhile", meanwhile)):
        if given is not None and (not isinstance(given, dict) or any(n not in names for n in given)):
            raise FindError("The %s is given as a mapping from the name of a declared fact to the field %s of its "
                            "missing fact." % (field, field))
    return _facts_set(decide, facts, question, known, limit, method, settled, unsettled, piece, version, owner,
                      case, engine, settle=settle, time=time, meanwhile=meanwhile)


def _facts_set(decide, facts, question, known, limit, method, settled, unsettled, piece, version, owner, case,
               engine, of=None, internal=(), settle="answered", time=None, meanwhile=None):
    decl, known, questions, functions, calls, results = _run(decide, facts, question, known, limit, method,
                                                             settled, unsettled, settle=settle)
    piece_ref = _piece(piece, version, decl, functions)
    case_ref = _case(case, known)
    return _assemble(questions, results, decl, piece_ref, case_ref, owner, calls, method, of=of, engine=engine,
                     internal=internal, settle=settle, time=time, meanwhile=meanwhile)


def ways(decide, facts, question, known=None, limit=DEFAULT_LIMIT, *, method="size", settled=None, unsettled=None,
         settle="answered"):
    """The ways of settling one question, without the holes (specification 9.3).

    Returns {"outcome": the Outcome with what is known, "ways": [[fact name, ...], ...], "complete": bool,
    "calls": the calls made, "method": the method that found the ways}. The ways are in the library's order: by size,
    then by the place of each fact in the declaration. complete is false where the limit was reached, and the ways
    are then those confirmed so far. settle is as for facts(); under "stable" the outcome is the stable outcome.
    Where the method "bound" found the ways, the result also holds "bound": {"calls": the calls of unsettled in its
    first stage, "sets": the number of sets that stage gave}.
    """
    decl, known, questions, functions, calls, results = _run(decide, facts, question, known, limit, method,
                                                             settled, unsettled, ways_only=True, settle=settle)
    if len(questions) != 1:
        raise FindError("ways() works on one question.")
    r = results[questions[0]]
    out = {"outcome": r["outcome"], "ways": [[decl[i].name for i in sorted(w)] for w in
                                             sorted(r["ways"], key=lambda w: (len(w), sorted(w)))],
           "complete": r["ways_done"], "calls": calls.n, "method": r["method"]}
    if r["method"] == "bound" and "bound" in r:
        out["bound"] = dict(r["bound"])
    return out


# --- the stability check --------------------------------------------------------------------------------------

def stable(decide, facts, question, known=None, limit=DEFAULT_LIMIT):
    """Whether the outcome the decision function gives with what is known is stable (specification 13).

    An outcome is stable when every state reached by supplying further facts, each fact absent or given any of its
    values, gives the same outcome. Where it is not, the smallest groups of further facts with their values that give
    another outcome are found: the groups of the least size, every one of them.

    Returns {"outcome": the Outcome with what is known,
             "case": the case of what is known, {"facts", "outcome", "holds"},
             "stable": True, False, or None where the limit was reached before anything changed the outcome,
             "changes": [{"facts": {name: value}, "outcome": Outcome, "case": {"facts", "outcome", "holds"}}],
             "complete": whether the search finished, "calls": the calls made,
             "limit": a limit notice (limit/1) where the search stopped at the limit, else None}.
    The changes are in order of the facts' places in the declaration and then of their values. Each case holds what
    is known with the group added, and the outcome the decision function gave for it. Where the search stopped, the
    changes are those found so far, each confirmed by its call.

    Showing that an outcome is stable takes one call for each state reached from what is known. Groups of one fact
    are tried first, and the search stops after the size at which the first change is found.
    """
    if not callable(decide):
        raise FindError("The decision function cannot be called.")
    if not _words(question):
        raise FindError("The question is a non-empty string.")
    decl = declare(facts)
    known = _known(decl, known)
    calls = _Calls(limit)
    q = _Question(question, decide, decl, known, calls)
    out = {"outcome": None, "case": None, "stable": None, "changes": [], "complete": False, "calls": 0,
           "limit": None}
    found, least, size = [], None, 0
    try:
        o = q.raw({})
        out["outcome"] = o
        out["case"] = _stable_case(q, {}, o)
        q.root = o
        for size, e in q.extensions({}):
            if least is not None and size > least:
                break
            got = q.raw(e)
            q.active.setdefault(_key(e), got)
            if got != o:
                least = size
                found.append((e, got))
        out["complete"] = True
        out["stable"] = not found
    except _Stop:
        out["stable"] = False if found else None
    found.sort(key=lambda eg: (len(eg[0]), [(i, q.value_order(i, v)) for i, v in sorted(eg[0].items())]))
    out["changes"] = [{"facts": q.named(e), "outcome": got, "case": _stable_case(q, e, got)} for e, got in found]
    out["calls"] = calls.n
    if not out["complete"]:
        out["limit"] = _stable_notice(q, calls, found, size)
    return out


def _stable_case(q, assign, o):
    case = _case_words(q.question, _facts_of(q, assign), o)
    del case["question"]
    return case


def _stable_notice(q, calls, found, size):
    o = q.root
    if found:
        remains = ("Groups of %d further facts were not all tried, so other groups of that size may also change "
                   "the outcome." % size)
    else:
        remains = ("No group of further facts tried so far changes the outcome. Groups of %d further facts and more "
                   "were not all tried, so the outcome is not shown to be stable." % max(size, 1))
    notice = {"form": "limit/1",
              "limit": "The stability check reached its limit of %s calls of the decision function." % format(
                  calls.limit, ","),
              "how_far": {"calls": calls.n, "changes found": len(found), "size reached": size},
              "remains": remains,
              "next_steps": [{"step": "Run the check again with a limit of %s calls of the decision function." %
                                      format(calls.limit * 10, ","), "cost": None}],
              "threshold": None, "ends": None, "width": None,
              "blocks": [{"question": q.question, "stands": "leaning" if o is not None and o.settled else "open"}]}
    form.check(notice)
    return notice


# --- clashes ------------------------------------------------------------------------------------------------------

MEMBER_FIELDS = ("what", "piece", "number", "text", "owner", "source", "firmness")


def _members(statements):
    if not isinstance(statements, (list, tuple)) or not statements:
        raise FindError("The statements are a list of objects, each with what it is and its text.")
    out = []
    for i, s in enumerate(statements):
        if not isinstance(s, dict) or s.get("what") not in form.MEMBER_WHAT or not _words(s.get("text")):
            raise FindError("Statement %d is not an object with what it is (%s) and its text." % (
                i + 1, ", ".join(form.MEMBER_WHAT)))
        stray = sorted(k for k in s if k not in MEMBER_FIELDS)
        if stray:
            raise FindError("Statement %d has a field %s that a statement does not have." % (i + 1, stray[0]))
        out.append({f: s.get(f) for f in MEMBER_FIELDS})
    ids = [form.canonical(form.reduce_member(m)) for m in out]
    if len(set(ids)) != len(ids):
        raise FindError("The statements name one statement twice.")
    return out


def _where(ms):
    whats = {m["what"] for m in ms}
    if "supposition" in whats:
        return "under a supposition"
    if whats == {"statement"}:
        return "within a piece" if len({m["piece"] for m in ms}) == 1 else "across pieces"
    if "statement" in whats:
        return "between the case and the piece"
    if whats == {"report"}:
        return "among reports"
    return "in the case"


def _for_whom(ms):
    whats = [m["what"] for m in ms]
    if all(w == "statement" for w in whats):
        return "owner", []
    if all(w in ("particular", "report") for w in whats):
        return "holder of the case", []
    return "owner", ["holder of the case"]


def clashes(consistent, statements, limit=DEFAULT_LIMIT, *, question=CLASH_QUESTION, piece=None, version=None,
            owner=None, case=None, engine=None):
    """A finished hole set of the smallest sets of statements that cannot stand together (specification 9.4).

    consistent(subset) is called with a list of the statements of a subset, in the order given, and returns True
    when they can stand together. This module takes it that a set that cannot stand together still cannot when
    statements are added. statements: objects with "what" (statement, particular, report or supposition) and "text",
    and optionally "piece", "number", "owner", "source" and "firmness". Each clash lists one repair for each member,
    to withdraw it, and its changes say whether the rest of the statements then stand together, worked out by calling
    consistent again.
    """
    ms = _members(statements)
    calls = _Calls(limit)
    record = {}

    def stands(idx):
        key = frozenset(idx)
        if key not in record:
            calls.spend()
            got = consistent([dict(ms[i]) for i in sorted(key)])
            if not isinstance(got, bool):
                raise FindError("The consistency function returned %r. It returns True or False." % (got,))
            record[key] = got
        return record[key]

    finished = True
    try:
        found, _ = search.paired_minimal_sets(range(len(ms)), lambda s: not stands(s))
    except _Stop:
        finished = False
        found = [k for k, ok in record.items() if not ok and all(record.get(k - {x}) for x in k)]
    found = sorted({frozenset(f) for f in found}, key=lambda f: (len(f), sorted(f)))
    if frozenset() in found:
        raise FindError("The consistency function says that the empty set of statements cannot stand together.")
    pieces = [dict(piece)] if isinstance(piece, dict) else []
    names = [p["piece"] for p in pieces]
    for m in ms:
        if m["piece"] is not None and m["piece"] not in names:
            names.append(m["piece"])
            own = [x for x in ms if x["piece"] == m["piece"]]
            pieces.append({"piece": m["piece"], "version": version,
                           "fingerprint": form.fingerprint([form.reduce_member(x) for x in own])})
    if not pieces:
        name = piece if isinstance(piece, str) else "the statements"
        pieces.append({"piece": name, "version": version,
                       "fingerprint": form.fingerprint([form.reduce_member(x) for x in ms])})
    case_ref = case if isinstance(case, dict) else (
        {"name": case, "fingerprint": form.fingerprint({"case": case})} if isinstance(case, str) else None)
    if case_ref is None and any(m["what"] in ("particular", "report") for m in ms):
        case_ref = {"name": None, "fingerprint": form.fingerprint(
            [form.reduce_member(x) for x in ms if x["what"] in ("particular", "report")])}
    holes = []
    everything = frozenset(range(len(ms)))
    for f in found:
        members = [ms[i] for i in sorted(f)]
        try:
            repairs = []
            for i in sorted(f):
                rest_stands = stands(everything - {i})
                repairs.append({"repair": "withdraw", "member": form.reduce_member(ms[i]), "other": None,
                                "changes": [{"question": question, "from": "no", "to": "yes"}] if rest_stands
                                else []})
        except _Stop:
            finished = False
            continue
        fw, also = _for_whom(members)
        raw = {"form": "hole/1", "kind": "clash", "about": [], "in": pieces, "case": case_ref,
               "blocks": [{"question": question, "stands": "refused"}], "for_whom": fw, "owner": owner,
               "position": sorted(f), "members": members, "where": _where(members), "repairs": repairs,
               "also": also}
        holes.append(form.finish(raw))
    ways_ = [{"question": question, "ways": [[h["key"] for h in holes]], "complete": finished}] if holes else []
    limits = []
    if not finished:
        limits.append({"form": "limit/1",
                       "limit": "The search for clashes reached its limit of %s calls of the consistency function."
                                % format(limit, ","),
                       "how_far": {"calls": calls.n, "clashes found": len(holes)},
                       "remains": "Further sets of statements were not tried, and further clashes may exist.",
                       "next_steps": [{"step": "Run the search again with a limit of %s calls." % format(
                           limit * 10, ","), "cost": None}],
                       "threshold": None, "ends": None, "width": None,
                       "blocks": [{"question": question, "stands": "refused"}]})
    return form.make_set(of={"questions": [question]}, holes=holes, ways=ways_, limits=limits, not_mapped=[],
                         complete=finished, engine=engine or dict(ENGINE),
                         search={"calls": calls.n, "settle": None,
                                 "questions": [{"question": question, "method": "paired minimal sets"}]})
