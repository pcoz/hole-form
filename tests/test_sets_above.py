"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The search above given sets. For a property that is not kept under adding, and seeds such that every set with the
property contains a seed, search.minimal_sets_above returns the sets that the two searches by size return, in the
same order, and evaluates no set that contains no seed. Further tests cover the seeds that are left out, the case of
no seeds, the empty set as a seed, and the budget and the limit.
"""
import random
import unittest

import support  # noqa: F401
from holeform import search

PLAIN = 2000
CONNECTED = 1000


class _Seeded:
    """A generated property over the items 0..n-1 that is not kept under adding. It holds of a set only when the
    set contains one of the seeds, and then for a share of such sets chosen at random and fixed."""

    def __init__(self, rnd, n):
        self.n = n
        self.seeds = [frozenset(rnd.sample(range(n), rnd.randint(1, min(3, n)))) for _ in range(rnd.randint(0, 4))]
        self.table = {}
        self.rnd = random.Random(rnd.random())
        self.rate = rnd.choice([0.2, 0.5, 0.8])
        self.evaluated = []

    def __call__(self, s):
        s = frozenset(s)
        self.evaluated.append(s)
        if not any(seed <= s for seed in self.seeds):
            return False
        if s not in self.table:
            self.table[s] = self.rnd.random() < self.rate
        return self.table[s]

    def fresh(self):
        self.evaluated = []
        return self


class SetsAbove(unittest.TestCase):

    def test_the_same_sets_as_the_search_by_size(self):
        rnd = random.Random(4401)
        with_sets = fewer = 0
        for i in range(PLAIN):
            n = rnd.randint(1, 9)
            p = _Seeded(rnd, n)
            want = search.minimal_sets_by_search(range(n), p.fresh(), budget=10 ** 9)
            by_size = len(p.evaluated)
            got = search.minimal_sets_above(range(n), p.fresh(), p.seeds, budget=10 ** 9)
            self.assertEqual(want, got, i)
            self.assertTrue(got[1], i)
            self.assertTrue(all(any(seed <= s for seed in p.seeds) for s in p.evaluated), i)
            self.assertEqual(len(p.evaluated), len(set(p.evaluated)), i)
            self.assertLessEqual(len(p.evaluated), by_size, i)
            with_sets += bool(got[0])
            fewer += len(p.evaluated) < by_size
        self.assertGreater(with_sets, PLAIN // 3)
        self.assertGreater(fewer, PLAIN // 2)

    def test_the_same_sets_as_the_search_over_connected_sets(self):
        rnd = random.Random(4402)
        with_sets = 0
        for i in range(CONNECTED):
            n = rnd.randint(1, 8)
            p = _Seeded(rnd, n)
            pool = ["thing %d" % k for k in range(rnd.randint(2, 6))]
            things = {x: frozenset(rnd.sample(pool, rnd.randint(1, 2))) for x in range(n)}
            start = rnd.sample(pool, rnd.randint(1, 2))
            marked = {x for x in range(n) if rnd.random() < 0.6}
            args = (things.__getitem__, start, marked.__contains__)
            want = search.minimal_connected_sets(range(n), p.fresh(), *args, budget=10 ** 9)
            by_size = len(p.evaluated)
            got = search.minimal_sets_above(range(n), p.fresh(), p.seeds, *args, budget=10 ** 9)
            self.assertEqual(want, got, i)
            self.assertTrue(all(any(seed <= s for seed in p.seeds) for s in p.evaluated), i)
            self.assertLessEqual(len(p.evaluated), by_size, i)
            with_sets += bool(got[0])
        self.assertGreater(with_sets, CONNECTED // 10)

    def test_a_marked_item_without_things(self):
        rnd = random.Random(4403)
        for i in range(300):
            n = rnd.randint(1, 8)
            p = _Seeded(rnd, n)
            marked = {x for x in range(n) if rnd.random() < 0.5}
            want = search.minimal_sets_by_search(range(n), p.fresh(), must=lambda s: bool(marked & s),
                                                 budget=10 ** 9)
            got = search.minimal_sets_above(range(n), p.fresh(), p.seeds, must_item=marked.__contains__,
                                            budget=10 ** 9)
            self.assertEqual(want, got, i)


class SeedsBudgetLimit(unittest.TestCase):

    def test_seeds_left_out(self):
        seen = []

        def prop(s):
            seen.append(frozenset(s))
            return len(s) == 3
        got = search.minimal_sets_above(range(5), prop, [{0, 1}, {0, 1, 2}, {7}, {3, 9}])
        self.assertEqual(([frozenset({0, 1, 2}), frozenset({0, 1, 3}), frozenset({0, 1, 4})], True), got)
        self.assertTrue(all({0, 1} <= s for s in seen))

    def test_no_seeds(self):
        calls = []
        got = search.minimal_sets_above(range(6), lambda s: calls.append(s) or True, [])
        self.assertEqual(([], True), got)
        self.assertEqual([], calls)

    def test_the_empty_set_as_a_seed(self):
        rnd = random.Random(4501)
        for i in range(300):
            n = rnd.randint(0, 8)
            table, draw, rate = {}, random.Random(rnd.random()), rnd.choice([0.05, 0.2, 0.5])

            def prop(s):
                s = frozenset(s)
                if s not in table:
                    table[s] = draw.random() < rate
                return table[s]
            want = search.minimal_sets_by_search(range(n), prop, budget=10 ** 9)
            got = search.minimal_sets_above(range(n), prop, [frozenset()], budget=10 ** 9)
            self.assertEqual(want, got, i)

    def test_the_budget(self):
        rnd = random.Random(4502)
        stopped = 0
        for i in range(300):
            n = rnd.randint(3, 9)
            p = _Seeded(rnd, n)
            full, _ = search.minimal_sets_above(range(n), p.fresh(), p.seeds, budget=10 ** 9)
            evaluated = len(p.evaluated)
            budget = rnd.randint(0, max(0, evaluated))
            got, complete = search.minimal_sets_above(range(n), p.fresh(), p.seeds, budget=budget)
            self.assertEqual(complete, budget >= evaluated, i)
            self.assertEqual(full[:len(got)], got, i)
            self.assertLessEqual(len(p.evaluated), budget, i)
            if complete:
                self.assertEqual(full, got, i)
            stopped += not complete
        self.assertGreater(stopped, 100)

    def test_the_limit_on_candidates(self):
        # every set above the seed fails, so every set above it is made: 2 ** 9 - 1 candidates beyond the seed
        got, complete = search.minimal_sets_above(range(10), lambda s: False, [{0}], limit=100)
        self.assertEqual(([], False), (got, complete))
        got, complete = search.minimal_sets_above(range(10), lambda s: False, [{0}], limit=2 ** 9)
        self.assertEqual(([], True), (got, complete))
        full, _ = search.minimal_sets_above(range(10), lambda s: len(s) == 4 and 9 not in s, [{0}])
        part, complete = search.minimal_sets_above(range(10), lambda s: len(s) == 4 and 9 not in s, [{0}], limit=60)
        self.assertFalse(complete)
        self.assertEqual(full[:len(part)], part)


if __name__ == "__main__":
    unittest.main()
