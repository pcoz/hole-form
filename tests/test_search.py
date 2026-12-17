"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The searches of search.py against an independent reference implementation. On 2,000 generated properties, half kept
under adding items and half not, each of minimal_hitting_sets, paired_minimal_sets, minimal_sets_by_search and
minimal_connected_sets returns the same sets in the same order as the reference implementation in
reference/reference_search.py, evaluates the same sets in the same order, and gives the same complete flag when a
budget runs out.
"""
import importlib.util
import itertools
import random
import unittest

import support
from holeform import search

REFERENCE = support.HERE / "reference" / "reference_search.py"
PROPERTIES = 2000


def _load_reference():
    spec = importlib.util.spec_from_file_location("reference_search", str(REFERENCE))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Property:
    """A generated property over the items 0..n-1. A kept property holds of a set when the set contains one of its
    seed sets. A property that is not kept holds of a set when the set's members fall in a chosen pattern."""

    def __init__(self, rnd, n, kept):
        self.kept = kept
        if kept:
            self.seeds = [frozenset(rnd.sample(range(n), rnd.randint(1, min(3, n)))) if n else frozenset()
                          for _ in range(rnd.randint(0, 4))]
        else:
            self.table = {}
            self.rnd = random.Random(rnd.random())
            self.rate = rnd.choice([0.1, 0.3, 0.5])

    def __call__(self, s):
        s = frozenset(s)
        if self.kept:
            return any(seed <= s for seed in self.seeds)
        if s not in self.table:
            self.table[s] = self.rnd.random() < self.rate
        return self.table[s]


class Search(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.reference = _load_reference()

    def _pairs(self, kind):
        rnd = random.Random({"kept": 1414, "not kept": 4141}[kind])
        for i in range(PROPERTIES // 2):
            n = rnd.randint(0, 8)
            yield i, n, _Property(rnd, n, kind == "kept"), rnd

    def test_paired_minimal_sets_agree(self):
        count = 0
        for kind in ("kept", "not kept"):
            for i, n, prop, rnd in self._pairs(kind):
                items = list(range(n))
                rnd.shuffle(items)
                ta, tb = [], []
                a = search.paired_minimal_sets(items, lambda s: ta.append(s) or prop(s))
                b = self.reference.paired_minimal_sets(items, lambda s: tb.append(s) or prop(s))
                self.assertEqual(b, a, (kind, i))
                self.assertEqual(tb, ta, (kind, i))
                count += 1
        self.assertEqual(PROPERTIES, count)

    def test_minimal_sets_by_search_agree_with_and_without_budget(self):
        count, cut = 0, 0
        for kind in ("kept", "not kept"):
            for i, n, prop, rnd in self._pairs(kind):
                items = list(range(n))
                rnd.shuffle(items)
                budget = rnd.choice([1, 2, 5, 20, 1 << 14])
                must = None if rnd.random() < 0.5 else (lambda s: len(s) != 2)
                conn = None if rnd.random() < 0.5 else (lambda s: not s or min(s) < 4)
                ta, tb = [], []
                a = search.minimal_sets_by_search(items, lambda s: ta.append(s) or prop(s), connected=conn,
                                                  must=must, budget=budget)
                b = self.reference.minimal_sets_by_search(items, lambda s: tb.append(s) or prop(s), connected=conn,
                                                        must=must, budget=budget)
                self.assertEqual(b, a, (kind, i))
                self.assertEqual(tb, ta, (kind, i))
                cut += not b[1]
                count += 1
        self.assertEqual(PROPERTIES, count)
        self.assertGreater(cut, 100)

    def test_minimal_connected_sets_agree_with_and_without_budget(self):
        count, cut = 0, 0
        for kind in ("kept", "not kept"):
            for i, n, prop, rnd in self._pairs(kind):
                things = {x: frozenset(rnd.sample(range(5), rnd.randint(1, 2))) for x in range(n)}
                start = frozenset(rnd.sample(range(5), rnd.randint(1, 2)))
                marked = frozenset(x for x in range(n) if rnd.random() < 0.6)
                budget = rnd.choice([1, 3, 10, 1 << 14])
                limit = rnd.choice([None, 2, 50])
                ta, tb = [], []
                a = search.minimal_connected_sets(list(range(n)), lambda s: ta.append(s) or prop(s),
                                                  things.__getitem__, start, marked.__contains__, budget=budget,
                                                  limit=limit)
                b = self.reference.minimal_connected_sets(list(range(n)), lambda s: tb.append(s) or prop(s),
                                                        things.__getitem__, start, marked.__contains__,
                                                        budget=budget, limit=limit)
                self.assertEqual(b, a, (kind, i))
                self.assertEqual(tb, ta, (kind, i))
                cut += not b[1]
                count += 1
        self.assertEqual(PROPERTIES, count)
        self.assertGreater(cut, 100)

    def test_minimal_hitting_sets_agree(self):
        rnd = random.Random(1441)
        for i in range(PROPERTIES):
            family = [frozenset(rnd.sample(range(7), rnd.randint(0 if i % 50 == 0 else 1, 4)))
                      for _ in range(rnd.randint(0, 6))]
            want = sorted(self.reference.minimal_hitting_sets(family), key=lambda h: (len(h), sorted(h)))
            self.assertEqual(want, search.minimal_hitting_sets(family), i)

    def test_minimal_hitting_sets_of_a_large_family(self):
        """A family with thousands of smallest hitting sets. The time is not judged; comparing the sets two at a time
        took about eighty times as long."""
        rnd = random.Random(1)
        family = [frozenset(rnd.sample(range(60), 12)) for _ in range(5)]
        got = search.minimal_hitting_sets(family)
        self.assertGreater(len(got), 1000)
        self.assertEqual(len(got), len(set(got)))
        for h in got:
            self.assertTrue(all(h & t for t in family))
            self.assertFalse(any(all((h - {x}) & t for t in family) for x in h))

    def test_the_connected_search_tries_what_the_plain_search_tries(self):
        """The connected search evaluates the same sets, in the same order, as the plain search given the same
        connection and the same mark, on generated properties."""
        rnd = random.Random(1444)
        for i in range(300):
            n = rnd.randint(0, 7)
            things = {x: frozenset(rnd.sample(range(4), rnd.randint(1, 2))) for x in range(n)}
            start = frozenset(rnd.sample(range(4), 1))
            marked = frozenset(x for x in range(n) if rnd.random() < 0.6)
            prop = _Property(rnd, n, True)

            def connected(s):
                reached, members, grew = set(start), set(), True
                while grew:
                    grew = False
                    for x in s:
                        if x not in members and things[x] & reached:
                            members.add(x)
                            reached |= things[x]
                            grew = True
                return members == set(s)
            tried_a, tried_b = [], []
            search.minimal_sets_by_search(range(n), lambda s: tried_a.append(s) or prop(s), connected=connected,
                                          must=lambda s: any(x in marked for x in s))
            search.minimal_connected_sets(range(n), lambda s: tried_b.append(s) or prop(s), things.__getitem__,
                                          start, marked.__contains__)
            self.assertEqual(tried_a, tried_b, i)


if __name__ == "__main__":
    unittest.main()
