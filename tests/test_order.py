"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Order: the order of a shuffled hole set is the order of 1.8, on 1,000 shuffles. The order is held against the
builder's own order, worked out apart from the package.
"""
import random
import unittest

import builder
from holeform import form

SHUFFLES = 1000


class Order(unittest.TestCase):

    def test_a_thousand_shuffles_sort_to_the_order_of_1_8(self):
        b = builder.Builder(404)
        qs = builder.QUESTIONS[:4]
        holes = [form.finish(h) for h in b.holes(40, qs)]
        # Ties on kind and position, so that the key decides some places.
        for h in holes[:10]:
            h["position"] = [1]
        want = sorted(holes, key=builder.order_key)
        want_keys = [h["key"] for h in want]
        ways = builder.ways_for(holes, qs)
        first_bytes = None
        rnd = random.Random(4040)
        for i in range(SHUFFLES):
            shuffled = list(holes)
            rnd.shuffle(shuffled)
            got = [h["key"] for h in form.sort_holes(shuffled)]
            self.assertEqual(want_keys, got, "shuffle %d" % i)
            if i % 50 == 0:
                s = form.make_set(of={"questions": qs}, holes=shuffled, ways=ways, limits=[], not_mapped=[],
                                  complete=True, engine={"name": "stand-in", "version": "1"})
                self.assertEqual(want_keys, [h["key"] for h in s["holes"]])
                bs = form.canonical(s)
                first_bytes = first_bytes or bs
                self.assertEqual(first_bytes, bs)

    def test_kinds_come_clash_rule_computation_fact(self):
        holes = [form.finish(h) for h in builder.Builder(405).holes(60, builder.QUESTIONS)]
        kinds = [h["kind"] for h in form.sort_holes(holes)]
        ranks = [builder.KIND_ORDER.index(k) for k in kinds]
        self.assertEqual(sorted(ranks), ranks)

    def test_a_set_given_out_of_order_is_refused(self):
        qs = builder.QUESTIONS[:4]
        holes = form.sort_holes([form.finish(h) for h in builder.Builder(406).holes(10, qs)])
        s = form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                          not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
        bad = dict(s, holes=list(reversed(s["holes"])))
        self.assertTrue(any("order" in f for f in form.validate(bad)))


if __name__ == "__main__":
    unittest.main()
