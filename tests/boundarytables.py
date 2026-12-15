"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Generated decision functions of one to four amounts with planted boundaries, and the oracle the tests of boundaries,
boundary maps, differences, ranges and their cost compare with. It imports nothing of the package.

Each amount has a range, a step and a grid of amounts: the low limit, then one step at a time up to the high limit.
Each amount has one to four planted points on its grid, at whole amounts or at decimal amounts, as the step makes
them, each with a comparison "at least" or "more than". A point cuts the grid between two neighbouring amounts: "at
least p" between the amount one step under p and p, "more than p" between p and the amount one step over it. The cuts
of an amount divide its grid into stretches, and a table gives the answer for each combination of stretches. An answer
is "yes", "no", "refer", or "cannot tell".

The function answers only once the first amount is known. Each other amount not stated is taken at its low limit, as
a screen that takes an unstated fact as "no" does.

The function is written with comparisons of decimals. The oracle works with the positions of amounts on the grid and
the positions of the cuts, and never calls the function. Planted points of one amount are at least five steps apart,
and at least three steps from either limit.
"""
import random
from decimal import Decimal

FUNCTIONS = 300
NAMES = ("the order total", "the parcel weight", "the distance", "the days late")
STEPS = ("1", "0.01", "0.5", "0.05", "10", "0.25")
ANSWERS = ("yes", "no", "refer", None)        # None is "cannot tell"
QUESTION = "Is a surcharge owed?"


def places(step):
    return len(step.split(".")[1]) if "." in step else 0


class Amount:
    """One amount: its grid, its planted points and its cuts."""

    def __init__(self, name, rnd, points=None):
        self.name = name
        self.step = rnd.choice(STEPS)
        self.places = places(self.step)
        self.n = rnd.randint(40, 4000)                 # the grid has n + 1 amounts
        self.low_k = rnd.choice((0, 0, rnd.randint(1, 500)))
        count = points if points is not None else rnd.randint(1, 4)
        chosen = []
        tries = 0
        while len(chosen) < count and tries < 1000:
            tries += 1
            k = rnd.randint(3, self.n - 3)
            if all(abs(k - c) >= 5 for c, _ in chosen):
                chosen.append((k, rnd.choice(("at least", "more than"))))
        self.points = sorted(chosen)                   # (grid position relative to the low limit, comparison)

    # -- the grid ------------------------------------------------------------------------------------------------
    def at(self, k):
        """The amount at grid position k (0 is the low limit), as a decimal string."""
        v = (self.low_k + k) * Decimal(self.step)
        return format(v.quantize(Decimal(1).scaleb(-self.places)), "f")

    def position(self, text):
        """The grid position of an amount on the grid."""
        k = Decimal(text) / Decimal(self.step) - self.low_k
        assert k == k.to_integral_value(), text
        return int(k)

    @property
    def low(self):
        return self.at(0)

    @property
    def high(self):
        return self.at(self.n)

    def cuts(self, points=None):
        """The cut positions: a cut at c lies between grid positions c - 1 and c."""
        return sorted(k if cmp == "at least" else k + 1 for k, cmp in (points or self.points))

    def declaration(self, **extra):
        d = {"name": self.name, "takes": "an amount", "range": [self.low, self.high], "step": self.step}
        d.update(extra)
        return d


class Lines:
    """A generated decision function with its oracle."""

    def __init__(self, seed, amounts=None, points=None):
        rnd = random.Random(seed)
        self.seed = seed
        k = amounts if amounts is not None else rnd.randint(1, 4)
        self.amounts = [Amount(NAMES[j], rnd, points) for j in range(k)]
        self.by_name = {a.name: a for a in self.amounts}
        self.table = {}
        for combo in self._stretch_combos():
            self.table[combo] = rnd.choice(ANSWERS)
        self.rnd = rnd

    def _stretch_combos(self, amounts=None):
        out = [()]
        for a in amounts or self.amounts:
            out = [c + (s,) for c in out for s in range(len(a.points) + 1)]
        return out

    @property
    def names(self):
        return [a.name for a in self.amounts]

    def facts(self, **extra):
        return [a.declaration(**extra) for a in self.amounts]

    # -- the function under test -------------------------------------------------------------------------------------
    def decide(self, moved=None, flipped=None, ignored=None, removed=None, written="plain"):
        """The decision function, or a copy of it changed in one planted respect.

        moved = (amount index, point index, steps): that point moved by that many steps.
        flipped = (amount index, point index): its comparison changed between "at least" and "more than".
        ignored = amount index: that amount is always taken at its low limit.
        removed = (amount index, point index): the point removed, the stretch above it answering as the one below.
        written = "plain" or "another way": the same function written with other comparisons.
        """
        plan = []
        for j, a in enumerate(self.amounts):
            pts = []
            for n, (k, cmp) in enumerate(a.points):
                if moved and moved[:2] == (j, n):
                    k += moved[2]
                if flipped and flipped == (j, n):
                    cmp = "more than" if cmp == "at least" else "at least"
                pts.append((Decimal(a.at(k)), cmp, removed == (j, n)))
            plan.append((a.name, Decimal(a.low), pts))
        first = self.amounts[0].name
        table = self.table

        def stretch(x, pts):
            s = 0
            for p, cmp, _ in pts:
                if written == "plain":
                    over = x >= p if cmp == "at least" else x > p
                else:
                    over = not (x < p) if cmp == "at least" else not (x <= p)
                if over:
                    s += 1
            for n, (_, _, is_removed) in enumerate(pts):
                if is_removed and s == n + 1:
                    s = n
            return s

        def decide(facts):
            if first not in facts:
                return None
            combo = []
            for j, (name, low, pts) in enumerate(plan):
                x = Decimal(facts[name]) if name in facts and ignored != j else low
                combo.append(stretch(x, pts))
            answer = table[tuple(combo)]
            return "cannot tell" if answer is None else answer
        return decide

    # -- the oracle ------------------------------------------------------------------------------------------------
    def stretch_of(self, a, k, cuts=None):
        return sum(1 for c in (cuts if cuts is not None else a.cuts()) if c <= k)

    def answer(self, state):
        """The answer for a state {name: amount on the grid}, by positions alone; None for "cannot tell"."""
        if self.amounts[0].name not in state:
            return None
        combo = []
        for a in self.amounts:
            k = a.position(state[a.name]) if a.name in state else 0
            combo.append(self.stretch_of(a, k))
        return self.table[tuple(combo)]

    def boundaries(self, name, held):
        """The true boundaries along the amount with the others held: [(position below, position above,
        answer below, answer above)], ascending."""
        a = self.by_name[name]
        out = []
        for c in a.cuts():
            below = dict(held)
            below[name] = a.at(c - 1)
            above = dict(held)
            above[name] = a.at(c)
            x, y = self.answer(below), self.answer(above)
            if x != y:
                out.append((c - 1, c, x, y))
        return out

    def answers_along(self, name, held):
        """The answer at every grid position of the amount, with the others held."""
        a = self.by_name[name]
        out = []
        for k in range(a.n + 1):
            s = dict(held)
            s[name] = a.at(k)
            out.append(self.answer(s))
        return out

    def states(self, rnd, count):
        """Held facts for a search along each amount: some amounts stated on the grid, the first amount mostly
        stated."""
        out = []
        for _ in range(count):
            s = {}
            for j, a in enumerate(self.amounts):
                if (j == 0 and rnd.random() < 0.85) or (j > 0 and rnd.random() < 0.5):
                    s[a.name] = a.at(rnd.randint(0, a.n))
            out.append(s)
        return out

    def applicant(self, rnd):
        return {a.name: a.at(rnd.randint(0, a.n)) for a in self.amounts}


def words(answer):
    """An answer of the oracle as the outcome words of a case."""
    return "not settled" if answer is None else answer
