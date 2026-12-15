"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Worked-out amounts. On 200 generated worked-out amounts, each a function of two to six inputs (sums,
differences, products with fixed rates, minimum and maximum, and a deduction that applies above a floor), with one to
three thresholds: the returned inputs put the worked-out amount on the stated side of each threshold by an oracle's
exact arithmetic, and the amounts just under and just over differ from the threshold by at most one step of the chosen
input's effect. A threshold the worked-out amount cannot reach along the chosen input is reported as such.

Each worked-out amount is a tree of the six kinds of node. The developer's function, which cases.derived_cases calls,
works it out with decimals. The oracle works it out with fractions, from the same tree, and tries every amount of the
chosen input's grid. "One step of the chosen input's effect" is read in this way: the input amount of the case just
under is one step from an amount that puts the worked-out amount at or over the threshold, and the case just over
likewise.
"""
import random
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

import support  # noqa: F401
from holeform import cases

AMOUNTS_WORKED_OUT = 200
NAMES = ("the gross income", "the rent", "the utility bills", "the medical costs", "the earned income",
         "the child care costs")
RATES = ("0.2", "1.5", "0.75", "3", "0.5")
STEPS = ("1", "0.01", "0.5", "5")


class WorkedOut:
    """A generated worked-out amount of two to six inputs, with grids for its inputs and thresholds."""

    def __init__(self, seed):
        rnd = random.Random(seed)
        self.seed = seed
        k = rnd.randint(2, 6)
        self.inputs = list(NAMES[:k])
        self.grid = {}
        for name in self.inputs:
            step = rnd.choice(STEPS)
            n = rnd.randint(20, 600)
            low_k = rnd.choice((0, rnd.randint(0, 200)))
            self.grid[name] = (Decimal(step), low_k, n)
        nodes = [("input", name) for name in self.inputs]
        rnd.shuffle(nodes)
        while len(nodes) > 1:
            a = nodes.pop()
            kind = rnd.choice(("sum", "difference", "rate", "min", "max", "floor"))
            if kind == "rate":
                nodes.append(("rate", rnd.choice(RATES), a))
            elif kind == "floor":
                nodes.append(("floor", str(rnd.randint(0, 300)), a))
            else:
                b = nodes.pop(rnd.randrange(len(nodes)))
                nodes.append((kind, a, b))
        self.tree = nodes[0]
        self.along = rnd.choice(self.inputs)
        self.held = {x: self.at(x, rnd.randint(0, self.grid[x][2])) for x in self.inputs if x != self.along}
        values = [self.exact(self.at_along(k)) for k in range(self.grid[self.along][2] + 1)]
        self.thresholds = []
        for _ in range(rnd.randint(1, 3)):
            kind = rnd.random()
            if kind < 0.45:
                amount = values[rnd.randrange(len(values))]           # met exactly on the grid
            elif kind < 0.8:
                lo, hi = min(values), max(values)
                amount = lo + (hi - lo) * Fraction(rnd.randint(1, 999), 1000) + Fraction(1, 300)
            else:
                amount = max(values) + rnd.randint(1, 500) if rnd.random() < 0.5 else min(values) - rnd.randint(1, 500)
            self.thresholds.append({"comparison": rnd.choice(cases.COMPARISONS),
                                    "amount": decimal_text(amount)})
        self.values = values

    def at(self, name, k):
        step, low_k, _ = self.grid[name]
        return format((low_k + k) * step, "f")

    def at_along(self, k):
        s = dict(self.held)
        s[self.along] = self.at(self.along, k)
        return s

    def position(self, amount):
        step, low_k, _ = self.grid[self.along]
        return int(Decimal(amount) / step) - low_k

    # -- the oracle: fractions ------------------------------------------------------------------------------------
    def exact(self, inputs, node=None):
        node = node or self.tree
        kind = node[0]
        if kind == "input":
            return Fraction(Decimal(inputs[node[1]]))
        if kind == "rate":
            return Fraction(Decimal(node[1])) * self.exact(inputs, node[2])
        if kind == "floor":
            return max(self.exact(inputs, node[2]) - Fraction(Decimal(node[1])), Fraction(0))
        a, b = self.exact(inputs, node[1]), self.exact(inputs, node[2])
        return {"sum": a + b, "difference": a - b, "min": min(a, b), "max": max(a, b)}[kind]

    # -- the developer's function: decimals ---------------------------------------------------------------------------
    def function(self):
        tree = self.tree

        def work(node, inputs):
            kind = node[0]
            if kind == "input":
                return Decimal(inputs[node[1]])
            if kind == "rate":
                return Decimal(node[1]) * work(node[2], inputs)
            if kind == "floor":
                return max(work(node[2], inputs) - Decimal(node[1]), Decimal(0))
            a, b = work(node[1], inputs), work(node[2], inputs)
            return {"sum": a + b, "difference": a - b, "min": min(a, b), "max": max(a, b)}[kind]

        def work_out(inputs):
            with localcontext() as c:
                c.prec = 60
                return work(tree, inputs)
        return work_out


def decimal_text(f):
    """A fraction written as a decimal string to six places, rounded down."""
    whole = Decimal(f.numerator) / Decimal(f.denominator)
    with localcontext() as c:
        c.prec = 60
        whole = Decimal(f.numerator) / Decimal(f.denominator)
    return format(whole.quantize(Decimal("0.000001"), rounding="ROUND_FLOOR"), "f")


class WorkedOutAmounts(unittest.TestCase):

    def test_the_cases_put_the_amount_on_the_stated_side(self):
        seen = {"worked-out amounts": 0, "thresholds": 0, "under": 0, "at": 0, "over": 0, "not reached": 0,
                "reached on one side only": 0}
        for i in range(AMOUNTS_WORKED_OUT):
            g = WorkedOut(36000 + i)
            step, low_k, n = g.grid[g.along]
            r = cases.derived_cases(g.function(), g.inputs, g.thresholds, g.along, g.held, g.at(g.along, 0),
                                    g.at(g.along, n), format(step, "f"))
            seen["worked-out amounts"] += 1
            self.assertEqual(len(g.thresholds), len(r["thresholds"]), g.seed)
            self.assertEqual(len(r["tried"]), r["calls"], g.seed)
            for t, got in zip(g.thresholds, r["thresholds"]):
                where = (g.seed, t, g.tree)
                seen["thresholds"] += 1
                T = Fraction(Decimal(t["amount"]))
                self.assertEqual(t["comparison"], got["comparison"], where)
                self.assertEqual(t["amount"], got["amount"], where)
                lo, hi = min(g.values), max(g.values)
                self.assertEqual(lo, Fraction(Decimal(got["least"])), where)
                self.assertEqual(hi, Fraction(Decimal(got["greatest"])), where)
                if T < lo or T > hi:
                    self.assertFalse(got["reached"], where)
                    self.assertEqual([], got["cases"], where)
                    self.assertIn("not reached", got["said"], where)
                    seen["not reached"] += 1
                    continue
                self.assertTrue(got["reached"], where)
                sides = {c["side"]: c for c in got["cases"]}
                self.assertEqual(lo < T, "under" in sides, where)
                self.assertEqual(hi > T, "over" in sides, where)
                self.assertEqual(T in g.values, "at" in sides, where)
                if not (lo < T and hi > T):
                    seen["reached on one side only"] += 1
                for side, c in sides.items():
                    seen[side] += 1
                    self.assertEqual(set(g.inputs), set(c["inputs"]), where)
                    for x in g.held:
                        self.assertEqual(g.held[x], c["inputs"][x], where)
                    q = g.exact(c["inputs"])
                    self.assertEqual(q, Fraction(Decimal(c["worked out"])), where)
                    self.assertEqual(cases.side(Decimal(c["worked out"]), t["comparison"], Decimal(t["amount"])),
                                     c["holds"], where)
                    k = g.position(c["inputs"][g.along])
                    if side == "at":
                        self.assertEqual(T, q, where)
                        continue
                    self.assertTrue(q < T if side == "under" else q > T, where)
                    # One step of the input's effect: a neighbouring amount puts the worked-out amount at or past T.
                    near = [g.values[j] for j in (k - 1, k + 1) if 0 <= j <= n]
                    if side == "under":
                        self.assertTrue(any(v >= T for v in near), where)
                    else:
                        self.assertTrue(any(v <= T for v in near), where)
        print("\nworked-out amounts:", seen)
        for key in ("under", "at", "over", "not reached"):
            self.assertGreater(seen[key], 20, seen)

    def test_a_float_is_refused(self):
        with self.assertRaises(cases.CasesError):
            cases.derived_cases(lambda m: float(m["a"]), ["a"], [{"comparison": "at least", "amount": "5"}], "a", {},
                                "0", "10", "1")

    def test_the_inputs_are_checked(self):
        q = WorkedOut(36000).function()
        with self.assertRaises(cases.CasesError):
            cases.derived_cases(q, ["a", "b"], [{"comparison": "at least", "amount": "5"}], "c", {"b": "1"},
                                "0", "10", "1")
        with self.assertRaises(cases.CasesError):
            cases.derived_cases(q, ["a", "b"], [{"comparison": "at least", "amount": "5"}], "a", {},
                                "0", "10", "1")
        with self.assertRaises(cases.CasesError):
            cases.derived_cases(q, ["a"], [{"comparison": "roughly", "amount": "5"}], "a", {}, "0", "10", "1")


if __name__ == "__main__":
    unittest.main()
