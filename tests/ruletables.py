"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Generated decision functions for the tests of missing facts, ways, limits and bytes, and the oracle those tests
compare with.

Each decision function is built from a random rule table written here. A rule names one to three conditions on the
facts and gives an answer and how firmly it holds. A table is read in one of three manners, chosen at random:

- "completions": the outcome is settled when every way of completing the unknown facts gives the same answer by the
  first rule that applies, and is not settled otherwise. A function read in this manner keeps its answers: once
  settled, supplying more facts leaves the outcome as it is.
- "in order": the rules are read in order. A rule with a condition known to fail is passed over. A rule whose
  conditions are all known to hold gives its answer. A rule with a condition not yet known leaves the outcome not
  settled. This manner also keeps its answers.
- "known only": the first rule whose conditions are all known to hold gives its answer, and rules with unknown
  conditions are passed over. A function read in this manner can change a settled answer when more facts arrive.

Most tables end with a closing rule that has no conditions and always applies, so that every complete case is
answered. The other tables leave some cases unanswered. Some tables also hold rules that cover every value of one or
two facts.

The functions return their outcomes in several plain forms (None, "cannot tell", True or False, a string, or an
object with settled, answer and holds), so that the reading of each form by find.py is exercised.

The oracle works out every result by trying every possibility: every state of knowledge, every set of facts and every
combination of values. It imports nothing of the package. Its rule for the sample amounts of an amount fact is written
here from the specification: for each threshold, one unit in the last declared decimal place under it, the threshold
itself, and one unit over it.
"""
import itertools
import random
from decimal import Decimal

NOT_SETTLED = (False, None, None)

YES_NO = ["so", "not so"]
FACT_NAMES = ["the parcel is paid for", "the address is checked", "the parcel is fragile", "the sender is known",
              "the courier is free", "the label is printed", "the parcel is insured", "the customer is at home",
              "the van is loaded", "the route is open", "the parcel is boxed", "the form is signed"]
CHOICE_FACTS = [("the delivery zone", ["near", "middle", "far"]), ("the service chosen", ["standard", "express"]),
                ("the size band", ["small", "medium", "large"])]
AMOUNT_FACTS = [("the weight of the parcel", "kilogram"), ("the value of the goods", "euro"),
                ("the distance to the address", "kilometre")]
QUESTIONS = ["Is the parcel to be sent today?", "Is a delivery charge owed?"]
ANSWERS = ["yes", "no"]
HOLDS = ["firmly", "normally"]
MANNERS = ["completions", "in order", "known only"]
COMPARE = {"at least": lambda v, a: v >= a, "more than": lambda v, a: v > a, "at most": lambda v, a: v <= a,
           "less than": lambda v, a: v < a}


def places_of(text):
    t = text.replace(",", "")
    return len(t.split(".")[1]) if "." in t else 0


def written(d, places):
    q = Decimal(1).scaleb(-places)
    return format(d.quantize(q), "f")


def sample_amounts(thresholds, places=None):
    """The test's own rule: one unit under each threshold, the threshold and one unit over, ascending, each once."""
    out = {}
    for a in thresholds:
        p = places if places is not None else places_of(a)
        d = Decimal(a.replace(",", ""))
        unit = Decimal(1).scaleb(-p)
        for v in (d - unit, d, d + unit):
            out.setdefault(v, written(v, p))
    return [out[k] for k in sorted(out)]


class Table:
    """One generated decision function with its declaration of facts, what is known, and its own oracle."""

    def __init__(self, seed, questions=1, size=(1, 5), amounts=True):
        rnd = random.Random(seed)
        self.seed = seed
        n = rnd.randint(*size)
        names = rnd.sample(FACT_NAMES, n)
        self.facts = []
        self.domains = {}
        for name in names:
            r = rnd.random()
            if amounts and r < 0.12 and not any(f["takes"] == "an amount" for f in self.facts):
                thing, unit = rnd.choice(AMOUNT_FACTS)
                if any(f["name"] == thing for f in self.facts):
                    thing, unit = name, None
                places = rnd.choice([0, 0, 1, 2])
                base = Decimal(rnd.randint(2, 40))
                ts = [written(base, places)]
                if rnd.random() < 0.3:
                    ts.append(written(base + Decimal(rnd.randint(2, 9)), places))
                decl = {"name": thing, "takes": "an amount", "unit": unit,
                        "thresholds": [{"comparison": rnd.choice(list(COMPARE)), "amount": t} for t in ts]}
                if rnd.random() < 0.5:
                    decl["places"] = places
                    self.domains[thing] = sample_amounts(ts, places)
                else:
                    self.domains[thing] = sample_amounts(ts)
                self.facts.append(decl)
            elif r < 0.3:
                thing, values = rnd.choice(CHOICE_FACTS)
                if any(f["name"] == thing for f in self.facts):
                    thing = name
                self.facts.append({"name": thing, "takes": "one of", "values": list(values)})
                self.domains[thing] = list(values)
            else:
                self.facts.append({"name": name, "takes": "so or not so"})
                self.domains[name] = list(YES_NO)
        self.order = [f["name"] for f in self.facts]
        self.questions = QUESTIONS[:questions]
        self.rules = {}
        self.manner = {}
        for q in self.questions:
            self.manner[q] = rnd.choice(MANNERS)
            rules = []
            for _ in range(rnd.randint(1, 5)):
                conds = []
                for name in rnd.sample(self.order, rnd.randint(1, min(3, n))):
                    decl = self.facts[self.order.index(name)]
                    if decl["takes"] == "an amount":
                        t = rnd.choice(decl["thresholds"])
                        conds.append((name, "amount", (t["comparison"], Decimal(t["amount"].replace(",", "")))))
                    else:
                        conds.append((name, "value", rnd.choice(self.domains[name])))
                rules.append((conds, rnd.choice(ANSWERS), rnd.choice(HOLDS)))
            if rnd.random() < 0.35:
                # Rules that cover every value of one or two facts, so that each such fact alone may settle the
                # question. In the manner "known only" this gives a question several ways.
                for name in rnd.sample(self.order, min(len(self.order), rnd.randint(1, 2))):
                    if self.facts[self.order.index(name)]["takes"] == "an amount":
                        continue
                    for v in self.domains[name]:
                        rules.insert(rnd.randint(0, len(rules)),
                                     ([(name, "value", v)], rnd.choice(ANSWERS), rnd.choice(HOLDS)))
            if rnd.random() < 0.6:
                rules.append(([], rnd.choice(ANSWERS), rnd.choice(HOLDS)))    # a closing rule that always applies
            self.rules[q] = rules
        self.known = {}
        for name in rnd.sample(self.order, rnd.randint(0, min(2, n - 1))):
            self.known[name] = rnd.choice(self.domains[name])
        self.unknown = [x for x in self.order if x not in self.known]
        self._complete = {}

    # -- the decision functions ----------------------------------------------------------------------------------
    def _holds(self, cond, value):
        name, how, want = cond
        if how == "value":
            return value == want
        cmp, a = want
        return COMPARE[cmp](Decimal(value.replace(",", "")), a)

    def _complete_outcome(self, q, full):
        key = (q, tuple(full[x] for x in self.order))
        if key not in self._complete:
            out = NOT_SETTLED
            for conds, answer, holds in self.rules[q]:
                if all(self._holds(c, full[c[0]]) for c in conds):
                    out = (True, answer, holds)
                    break
            self._complete[key] = out
        return self._complete[key]

    def outcome(self, q, mapping):
        """The outcome as a triple (settled, answer, holds), worked out by the table's own manner."""
        manner = self.manner[q]
        if manner == "completions":
            free = [x for x in self.order if x not in mapping]
            seen = set()
            for vals in itertools.product(*[self.domains[x] for x in free]):
                full = dict(mapping)
                full.update(zip(free, vals))
                seen.add(self._complete_outcome(q, full))
                if len(seen) > 1:
                    return NOT_SETTLED
            only = seen.pop()
            return only
        for conds, answer, holds in self.rules[q]:
            states = [None if c[0] not in mapping else self._holds(c, mapping[c[0]]) for c in conds]
            if manner == "in order":
                if False in states:
                    continue
                if None in states:
                    return NOT_SETTLED
                return (True, answer, holds)
            if all(s is True for s in states):
                return (True, answer, holds)
        return NOT_SETTLED

    def decide_for(self, q):
        """The decision function for question q, returning its outcome in a plain form chosen by the mapping."""
        def decide(mapping):
            settled, answer, holds = self.outcome(q, dict(mapping))
            pick = sum(len(k) + len(v) for k, v in mapping.items()) % 5
            if not settled:
                return [None, "cannot tell", {"settled": False}, {"cannot tell": ["more facts"]}, None][pick]
            if holds == "firmly" and pick == 1:
                return answer
            if holds == "firmly" and pick == 2 and answer in ("yes", "no"):
                return answer == "yes"
            return {"settled": True, "answer": answer, "holds": holds}
        decide.__name__ = "decide"
        return decide

    def decide(self):
        """The decision function, or for several questions a mapping from question to function."""
        if len(self.questions) == 1:
            return self.decide_for(self.questions[0])
        return {q: self.decide_for(q) for q in self.questions}

    # -- the oracle ----------------------------------------------------------------------------------------------
    def _known_plus(self, extra):
        m = dict(self.known)
        m.update(extra)
        return m

    def states(self):
        """Every state of knowledge: what is known with any choice of further facts, each absent or given a value."""
        options = [[None] + list(self.domains[x]) for x in self.unknown]
        for vals in itertools.product(*options):
            yield {x: v for x, v in zip(self.unknown, vals) if v is not None}

    def relevant(self, q):
        """The unknown facts whose value can change the outcome in some state of knowledge, in declaration order."""
        out = {}
        for s in self.states():
            here = self.outcome(q, self._known_plus(s))
            for t in s:
                less = {k: v for k, v in s.items() if k != t}
                if self.outcome(q, self._known_plus(less)) != here:
                    out[t] = True
        return [x for x in self.unknown if x in out]

    def each_value(self, q, t):
        rows = []
        for v in self.domains[t]:
            settled, answer, holds = self.outcome(q, self._known_plus({t: v}))
            rows.append((v, answer if settled else "not settled", holds if settled else "still open"))
        return rows

    def settles(self, q, group):
        for vals in itertools.product(*[self.domains[x] for x in group]):
            if not self.outcome(q, self._known_plus(dict(zip(group, vals))))[0]:
                return False
        return True

    def ways(self, q):
        """Every smallest set of unknown facts that settles q for every combination of its values, in the
        library's order: by size, then by the place of each fact in the declaration."""
        good = []
        for k in range(1, len(self.unknown) + 1):
            for group in itertools.combinations(self.unknown, k):
                if any(set(g) <= set(group) for g in good):
                    continue
                if self.settles(q, group):
                    good.append(group)
        good = [g for g in good if not any(set(o) < set(g) for o in good)]
        return sorted((sorted(g, key=self.order.index) for g in good),
                      key=lambda g: (len(g), [self.order.index(x) for x in g]))

    def settled_now(self, q):
        return self.outcome(q, dict(self.known))[0]

    def keeps(self):
        return all(self.manner[q] != "known only" for q in self.questions)


def read_set(hole_set):
    """The content of a finished hole set, in the oracle's terms: for each fact its blocks and rows, and for each
    question its ways as lists of fact names with the complete flag."""
    by_key = {h["key"]: h for h in hole_set["holes"]}
    facts = {}
    for h in hole_set["holes"]:
        if h["kind"] != "missing fact":
            continue
        rows = {}
        for r in h["each_value"]:
            lead = r["range"] if "range" in r else r["value"]
            rows.setdefault(r["question"], []).append((lead, r["outcome"], r["holds"]))
        facts[h["thing"]] = {"blocks": [b["question"] for b in h["blocks"]], "rows": rows, "takes": h["takes"],
                             "values": h["values"], "unit": h["unit"]}
    ways = {w["question"]: ([[by_key[k].get("thing", RULE) for k in way] for way in w["ways"]], w["complete"])
            for w in hole_set["ways"]}
    return facts, ways


RULE = "(the missing rule)"
