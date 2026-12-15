"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Larger decision functions for test_search_cost.py, with their oracle, and the measurement of the searches on them.

Each function has from 15 to 40 facts. A region takes 50 values, an income has 50 thresholds (150 sample amounts), a
second list of 50 values and several flags and short lists complete the declaration. The function answers early: once
the region and the income are known it answers, and it takes an unstated household size as "1" and an unstated flag as
"not so". Supplying the size or the flag later can therefore change the answer. Two regions are not covered, and the
question stays open in them whatever else is known. Four facts decide the answer, and every other fact changes nothing.

Because the other facts change nothing, the oracle works over the four deciding facts alone, trying every state of
them. A search over all the facts has to show that each of the others changes nothing, which takes one call for each
state of the other facts, and that is beyond any limit here. The searches are expected to stop at the limit and say so,
except where a result needs only the deciding facts.

Run as a program, the file measures the searches of whichever package is first on the path and prints one row for each
function and search: the facts, the calls, the seconds, whether the search finished, and whether its result agrees with
the oracle. Give the folder of another copy of the package as the first argument to measure that copy.
"""
import itertools
import random
import sys
import time

QUESTION = "What does the screen find for this household?"
REGIONS = ["R%02d" % i for i in range(50)]
COUNTIES = ["C%02d" % i for i in range(50)]
SIZES = [str(i) for i in range(1, 10)]
NOT_SETTLED = (False, None, None)


class Large:
    def __init__(self, n, seed):
        rnd = random.Random(seed)
        self.n, self.seed = n, seed
        self.thresholds = sorted(rnd.sample(range(1000, 9000, 20), 50))
        self.facts = [{"name": "the region", "takes": "one of", "values": list(REGIONS)},
                      {"name": "the monthly income", "takes": "an amount", "unit": "dollar", "places": 0,
                       "thresholds": [{"comparison": "at most", "amount": str(a)} for a in self.thresholds]},
                      {"name": "the county", "takes": "one of", "values": list(COUNTIES)},
                      {"name": "the household size", "takes": "one of", "values": list(SIZES)}]
        k = 0
        while len(self.facts) < n:
            if rnd.random() < 0.7:
                self.facts.append({"name": "flag %d" % k, "takes": "so or not so"})
            else:
                self.facts.append({"name": "list %d" % k, "takes": "one of", "values": ["a", "b", "c"]})
            k += 1
        flags = [f["name"] for f in self.facts if f["name"].startswith("flag")]
        self.flag = rnd.choice(flags)
        rnd.shuffle(self.facts)
        self.order = [f["name"] for f in self.facts]
        self.deciding = ["the region", "the monthly income", "the household size", self.flag]
        self.uncovered = rnd.sample(REGIONS, 2)
        self.limits = {s: self.thresholds[10 + 3 * i] for i, s in enumerate(SIZES)}
        self.high = self.thresholds[45]
        self.domains = {"the region": list(REGIONS), "the household size": list(SIZES),
                        self.flag: ["so", "not so"],
                        "the monthly income": self.samples()}

    def samples(self):
        out = set()
        for a in self.thresholds:
            out.update((a - 1, a, a + 1))
        return [str(a) for a in sorted(out)]

    def outcome(self, m):
        region, income = m.get("the region"), m.get("the monthly income")
        if region is None or income is None or region in self.uncovered:
            return NOT_SETTLED
        size = m.get("the household size", "1")
        if m.get(self.flag, "not so") == "so":
            ok = int(income) <= self.high
        else:
            ok = int(income) <= self.limits[size]
        return (True, "eligible" if ok else "ineligible", "firmly")

    def decide(self, m):
        settled, answer, _ = self.outcome(m)
        return answer if settled else None

    # -- the oracle, over the deciding facts --------------------------------------------------------------------
    # The deciding facts' values fall into classes that this construction treats alike: a region is covered or not,
    # an income lies on one side or the other of each limit, and each size and each flag value is its own class. The
    # oracle tries one value of each class, and spreads each result over the class where it lists values.
    def cls(self, fact, v):
        if fact == "the region":
            return v in self.uncovered
        if fact == "the monthly income":
            return tuple(int(v) <= a for a in sorted(set(self.limits.values()) | {self.high}))
        return v

    def reps(self, fact):
        out = {}
        for v in self.domains[fact]:
            out.setdefault(self.cls(fact, v), v)
        return list(out.values())

    def members(self, fact, v):
        return [w for w in self.domains[fact] if self.cls(fact, w) == self.cls(fact, v)]

    def states(self, base, facts):
        free = [x for x in facts if x not in base]
        for vals in itertools.product(*[[None] + self.reps(x) for x in free]):
            s = dict(base)
            s.update({x: v for x, v in zip(free, vals) if v is not None})
            yield s

    def stability(self, known):
        here = self.outcome(known)
        changes = [(s, o) for s in self.states(known, self.deciding) for o in [self.outcome(s)] if o != here]
        if not changes:
            return here, True, []
        least = min(len(s) - len(known) for s, _ in changes)
        out = []
        for s, o in changes:
            if len(s) - len(known) == least:
                extra = [x for x in self.order if x in s and x not in known]
                for vals in itertools.product(*[self.members(x, s[x]) for x in extra]):
                    out.append((dict(zip(extra, vals)), o))
        return here, False, out

    def ways(self, known):
        if self.outcome(known)[0]:
            return []
        free = [x for x in self.deciding if x not in known]
        good = []
        for k in range(1, len(free) + 1):
            for group in itertools.combinations(free, k):
                if any(set(g) <= set(group) for g in good):
                    continue
                if all(self.outcome(dict(known, **dict(zip(group, vals))))[0]
                       for vals in itertools.product(*[self.reps(x) for x in group])):
                    good.append(group)
        return sorted((sorted(g, key=self.order.index) for g in good),
                      key=lambda g: (len(g), [self.order.index(x) for x in g]))

    def relevant(self, known):
        if self.outcome(known)[0]:
            return []
        free = [x for x in self.deciding if x not in known]
        out = set()
        for s in self.states(known, free):
            for t in free:
                if t not in s:
                    here = self.outcome(s)
                    if any(self.outcome(dict(s, **{t: v})) != here for v in self.reps(t)):
                        out.add(t)
        return [x for x in self.order if x in out]


CASES = [(n, seed) for n in (15, 20, 30, 40) for seed in (1, 2, 3)]


def answered_state(g):
    """A state in which the screen has answered: a covered region and an income."""
    region = next(r for r in REGIONS if r not in g.uncovered)
    return {"the region": region, "the monthly income": str(g.limits["1"] + 1)}


def measure(find, row, cases=CASES):
    has_stable = hasattr(find, "stable")
    for n, seed in cases:
        g = Large(n, seed)
        calls = [0]

        def counted(m):
            calls[0] += 1
            return g.decide(m)
        for label, known in (("nothing known", {}), ("region and income known", answered_state(g))):
            runs = [("facts", lambda: find.facts(counted, g.facts, QUESTION, known))]
            runs.append(("ways", lambda: find.ways(counted, g.facts, QUESTION, known)))
            if has_stable and known:
                runs.append(("stable", lambda: find.stable(counted, g.facts, QUESTION, known)))
            for name, fn in runs:
                calls[0] = 0
                t0 = time.perf_counter()
                r = fn()
                secs = time.perf_counter() - t0
                row(n, seed, label, name, r, secs, g, known, calls[0])


def agrees(g, known, name, r):
    """Whether the result agrees with the oracle: equal where it finished, and holding nothing false where not."""
    if name == "ways":
        want = g.ways(known)
        return r["ways"] == want if r["complete"] else all(w in want for w in r["ways"])
    if name == "stable":
        here, stable, smallest = g.stability(known)
        want = sorted((sorted(e.items()), o) for e, o in smallest)
        got = sorted((sorted(c["facts"].items()), (c["outcome"].settled, c["outcome"].answer, c["outcome"].holds))
                     for c in r["changes"])
        if r["complete"]:
            return r["stable"] == stable and got == want
        return r["stable"] is not True and all(x in want for x in got)
    rel = g.relevant(known)
    found = [h["thing"] for h in r["holes"] if h["kind"] == "missing fact"]
    if r["complete"]:
        return found == rel
    return all(x in rel for x in found)


def main():
    if len(sys.argv) > 1:
        sys.path.insert(0, sys.argv[1])
    else:
        import support  # noqa: F401
    from holeform import RELEASE, find
    print("%s | facts | seed | state | search | calls | seconds | finished | missing facts | agrees" % RELEASE)

    def row(n, seed, label, name, r, secs, g, known, calls):
        missing = sum(1 for h in r.get("holes", []) if h["kind"] == "missing fact") if name == "facts" else "-"
        print("%s | %d | %d | %s | %s | %s | %.2f | %s | %s | %s" % (
            RELEASE, n, seed, label, name, calls, secs, "yes" if r["complete"] else "no", missing,
            "yes" if agrees(g, known, name, r) else "no"))
        sys.stdout.flush()
    measure(find, row)


if __name__ == "__main__":
    main()
