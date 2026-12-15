"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Ways. On the generated functions of ruletables.py, the ways reported equal the oracle's smallest settling sets, in
the library's fixed order. A set settles a question when the outcome is settled for every combination of values of
its facts.
"""
import unittest

import ruletables
import support  # noqa: F401
from holeform import find

FUNCTIONS = 300


def SEVERAL(m):
    """Settled ("yes") once c is known, or a with b, or a with d. It keeps its answer."""
    if "c" in m or ("a" in m and ("b" in m or "d" in m)):
        return "yes"
    return None


class Ways(unittest.TestCase):

    def test_the_ways_are_the_oracle_s_in_the_library_s_order(self):
        seen = {"none": 0, "one": 0, "several": 0, "two or more facts": 0}
        for i in range(FUNCTIONS):
            t = ruletables.Table(15000 + i)
            q = t.questions[0]
            s = find.facts(t.decide(), t.facts, q, t.known, piece="parcel-dispatch")
            _, ways = ruletables.read_set(s)
            if t.settled_now(q) or not s["holes"]:
                self.assertNotIn(q, ways, t.seed)
                continue
            want = t.ways(q)
            if not t.relevant(q):
                self.assertEqual(([[ruletables.RULE]], True), ways[q], t.seed)
                continue
            self.assertEqual((want, True), ways[q], t.seed)
            seen["none" if not want else "one" if len(want) == 1 else "several"] += 1
            seen["two or more facts"] += any(len(w) > 1 for w in want)
        self.assertTrue(all(v > 0 for v in seen.values()), seen)
        self.assertTrue(seen["one"] > 50 and seen["none"] > 20 and seen["two or more facts"] > 20, seen)

    def test_several_ways_come_in_the_library_s_order(self):
        """A hand-built function with three ways of two sizes. Its facts are declared in the order a, b, c, d. The
        ways are {c}, {a, b} and {a, d}, so the library's order is [c], [a, b], [a, d]."""
        decl = [{"name": x, "takes": "so or not so"} for x in "abcd"]
        for method in ("size", "proofs"):
            s = find.facts(SEVERAL, decl, "Is it so?", method=method, piece="several-ways")
            _, ways = ruletables.read_set(s)
            self.assertEqual(([["c"], ["a", "b"], ["a", "d"]], True), ways["Is it so?"], method)
            self.assertEqual(["a", "b", "c", "d"], [h["thing"] for h in s["holes"]])

    def test_the_ways_alone_agree_with_the_set(self):
        for i in range(100):
            t = ruletables.Table(15000 + i)
            q = t.questions[0]
            r = find.ways(t.decide(), t.facts, q, t.known)
            self.assertTrue(r["complete"])
            self.assertEqual(t.settled_now(q), r["outcome"].settled, t.seed)
            self.assertEqual([] if t.settled_now(q) else t.ways(q), r["ways"], t.seed)


if __name__ == "__main__":
    unittest.main()
