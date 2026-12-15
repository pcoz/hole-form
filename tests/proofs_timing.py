"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Larger decision functions for test_proofs.py, and the timing of the two methods for the ways at 10, 20, 40 and 80
unknown facts. Run as a program, it prints one row for each size and method: the time, the calls of the decision
function, whether the search finished, and the number of ways.

In each generated function a few facts decide the question and every other fact changes nothing. The deciding facts
are read as a small rule table in the manner "completions" of ruletables.py, so the function keeps its answers. The
oracle of the ways tries every set of the deciding facts, which is enough because the other facts change nothing.
"""
import itertools
import random
import sys
import time

import support  # noqa: F401

QUESTION = "Is a delivery charge owed?"


class Generated:
    def __init__(self, n, seed, deciding=5):
        rnd = random.Random(seed)
        self.question = QUESTION
        self.facts = [{"name": "fact %d" % i, "takes": "so or not so"} for i in range(n)]
        names = [f["name"] for f in self.facts]
        self.deciding = sorted(rnd.sample(names, min(deciding, n)), key=names.index)
        self.order = names
        self.rules = []
        for _ in range(rnd.randint(2, 4)):
            conds = {x: rnd.choice(["so", "not so"]) for x in rnd.sample(self.deciding, rnd.randint(1, 3))}
            self.rules.append((conds, rnd.choice(["yes", "no"])))
        self.rules.append(({}, rnd.choice(["yes", "no"])))
        self._memo = {}

    def _complete(self, full):
        for conds, answer in self.rules:
            if all(full[x] == v for x, v in conds.items()):
                return answer
        return None

    def outcome(self, mapping):
        key = tuple(mapping.get(x) for x in self.deciding)
        if key not in self._memo:
            free = [x for x in self.deciding if x not in mapping]
            seen = set()
            for vals in itertools.product(["so", "not so"], repeat=len(free)):
                full = {x: mapping[x] for x in self.deciding if x in mapping}
                full.update(zip(free, vals))
                seen.add(self._complete(full))
            self._memo[key] = seen.pop() if len(seen) == 1 else None
        return self._memo[key]

    def decide(self, mapping):
        answer = self.outcome(mapping)
        return None if answer is None else {"settled": True, "answer": answer, "holds": "firmly"}

    def ways(self):
        good = []
        for k in range(1, len(self.deciding) + 1):
            for group in itertools.combinations(self.deciding, k):
                if any(set(g) <= set(group) for g in good):
                    continue
                if all(self.outcome(dict(zip(group, vals))) is not None
                       for vals in itertools.product(["so", "not so"], repeat=k)):
                    good.append(group)
        if self.outcome({}) is not None:
            return []
        return sorted((list(g) for g in good), key=lambda g: (len(g), [self.order.index(x) for x in g]))


def time_one(n, method, seed, limit):
    from holeform import find
    g = Generated(n, seed)
    calls = [0]

    def counted(mapping):
        calls[0] += 1
        return g.decide(mapping)
    t0 = time.perf_counter()
    r = find.ways(counted, g.facts, g.question, method=method, limit=limit)
    t1 = time.perf_counter()
    right = r["ways"] == g.ways() if r["complete"] else all(w in g.ways() for w in r["ways"])
    return t1 - t0, calls[0], r["complete"], len(r["ways"]), right, r["method"]


def main(limit=200000, seeds=(1, 2, 3)):
    print("unknown facts | method | seed | seconds | calls | finished | ways | right | method used")
    for n in (10, 20, 40, 80):
        for method in ("size", "proofs"):
            for seed in seeds:
                sec, calls, done, ways, right, used = time_one(n, method, seed, limit)
                print("%d | %s | %d | %.3f | %d | %s | %d | %s | %s" % (n, method, seed, sec, calls,
                                                                       "yes" if done else "no", ways,
                                                                       "yes" if right else "no", used))
                sys.stdout.flush()


if __name__ == "__main__":
    main()
