"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Generated decision functions whose settled answers can change back, for the tests of the method "bound", each with
a function `unsettled` that has the two properties the method "bound" asks for, and the oracle those tests compare
with.

A function is built over a number of facts, of which some are deciding and the rest change nothing. It holds a few
**keys**. A key is either a set of deciding facts or a pattern that gives values to a few deciding facts. An
assignment **opens the table** when it supplies every fact of a key of the first kind, or holds a pattern of the
second kind. Supplying more facts never closes the table again.

- With the table closed, the question is not settled.
- With the table open and every deciding fact supplied, the question is settled.
- With the table open and some deciding fact not supplied, the question is settled for a share of the assignments
  and not settled for the rest. The choice is fixed for each assignment and does not depend on the assignments
  around it. A settled answer can therefore be followed by "not settled" when one more fact is supplied, and by
  another answer when a further one is.

`unsettled(assignment)` returns true when the table is closed, by the function's own keys or, in half of the
functions, by its keys with one more key added. The second form shows fewer assignments open and is also correct. In
both forms it returns true only where the question is not settled, and a table closed for an assignment is closed
for every assignment made from it by leaving facts out.

The oracle tries every set of deciding facts by the definition: a set settles the question when every combination of
values of its facts gives a settled outcome, and a way is a set that settles it and has no proper subset that does.
It imports nothing of the package.
"""
import itertools
import random

QUESTION = "Is the parcel to be sent today?"
YES_NO = ["so", "not so"]
BANDS = ["near", "middle", "far"]


class Changing:
    def __init__(self, seed, n=None, deciding=None):
        rnd = random.Random(seed)
        self.seed = seed
        self.question = QUESTION
        n = rnd.randint(3, 7) if n is None else n
        self.facts = []
        for i in range(n):
            if rnd.random() < 0.3:
                self.facts.append({"name": "fact %d" % i, "takes": "one of", "values": list(BANDS)})
            else:
                self.facts.append({"name": "fact %d" % i, "takes": "so or not so"})
        self.names = [f["name"] for f in self.facts]
        self.values = {f["name"]: f.get("values", YES_NO) for f in self.facts}
        k = n if deciding is None else min(deciding, n)
        self.deciding = sorted(rnd.sample(self.names, k), key=self.names.index)
        self.keys = [self._key(rnd) for _ in range(rnd.randint(1, 3))]
        self.share = rnd.choice([0.5, 0.7, 0.9])
        self.loose = rnd.random() < 0.5
        self.extra = self._key(rnd)
        self._memo = {}

    def _key(self, rnd):
        chosen = rnd.sample(self.deciding, rnd.randint(1, min(3, len(self.deciding))))
        if rnd.random() < 0.3:
            return ("pattern", {x: rnd.choice(self.values[x]) for x in chosen})
        return ("facts", frozenset(chosen))

    @staticmethod
    def _opens(key, mapping):
        kind, what = key
        if kind == "facts":
            return all(x in mapping for x in what)
        return all(mapping.get(x) == v for x, v in what.items())

    def open_table(self, mapping):
        return any(self._opens(key, mapping) for key in self.keys)

    def outcome(self, mapping):
        """The answer, or None where the question is not settled."""
        part = tuple((x, mapping[x]) for x in self.deciding if x in mapping)
        if part not in self._memo:
            if not self.open_table(mapping):
                got = None
            else:
                draw = random.Random(repr((self.seed, part)))
                full = len(part) == len(self.deciding)
                got = draw.choice(["yes", "no"]) if full or draw.random() < self.share else None
            self._memo[part] = got
        return self._memo[part]

    def decide(self, mapping):
        answer = self.outcome(mapping)
        return None if answer is None else {"settled": True, "answer": answer, "holds": "firmly"}

    def unsettled(self, assignment):
        if self.open_table(assignment):
            return False
        return not (self.loose and self._opens(self.extra, assignment))

    # -- the oracle ------------------------------------------------------------------------------------------------
    def assignments(self, group):
        group = sorted(group, key=self.names.index)
        for vals in itertools.product(*[self.values[x] for x in group]):
            yield dict(zip(group, vals))

    def settles(self, group):
        return all(self.outcome(a) is not None for a in self.assignments(group))

    def ways(self):
        """The ways, in the library's order: by size, then by the place of each fact in the declaration."""
        good = []
        for k in range(1, len(self.deciding) + 1):
            for combo in itertools.combinations(self.deciding, k):
                s = frozenset(combo)
                if any(g <= s for g in good):
                    continue
                if self.settles(s):
                    good.append(s)
        return [sorted(g, key=self.names.index) for g in
                sorted(good, key=lambda g: (len(g), sorted(self.names.index(x) for x in g)))]

    def changes_back(self):
        """Whether some settled outcome is followed by another outcome when one more deciding fact is supplied."""
        for k in range(0, len(self.deciding)):
            for combo in itertools.combinations(self.deciding, k):
                for a in self.assignments(combo):
                    here = self.outcome(a)
                    if here is None:
                        continue
                    for x in self.deciding:
                        if x in a:
                            continue
                        for v in self.values[x]:
                            b = dict(a)
                            b[x] = v
                            if self.outcome(b) != here:
                                return True
        return False
