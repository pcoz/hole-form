"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Cost of the searches. On generated functions with 15 and 40 facts, among them a region of 50 values and an income with
50 thresholds, which answer early and change their answers as facts are added (large_tables.py), every search either
finishes with the oracle's result or returns a limit notice and holds nothing the oracle denies. The stability check
from a state in which the function has answered finishes within the default limit.

The calls and the times of the searches on all twelve functions of large_tables.py are measured by running that file
as a program.
"""
import unittest

import large_tables
import support  # noqa: F401
from holeform import find


class Cost(unittest.TestCase):

    def test_every_search_finishes_with_the_oracle_s_result_or_says_it_stopped(self):
        rows = []

        def row(n, seed, label, name, r, secs, g, known, calls):
            where = (n, seed, label, name)
            self.assertLessEqual(calls, find.DEFAULT_LIMIT, where)
            self.assertTrue(large_tables.agrees(g, known, name, r), where)
            if name == "facts":
                self.assertEqual(not r["complete"], bool(r["limits"]), where)
                self.assertEqual(calls, r["search"]["calls"], where)
            elif name == "stable":
                self.assertTrue(r["complete"], where)
                self.assertFalse(r["stable"], where)
                self.assertEqual(calls, r["calls"], where)
            else:
                self.assertEqual(calls, r["calls"], where)
            rows.append((where, r["complete"], calls, secs))
        large_tables.measure(find, row, cases=[(15, 1), (40, 1)])
        self.assertEqual(10, len(rows))
        stable_calls = [c for w, _, c, _ in rows if w[3] == "stable"]
        self.assertTrue(all(c < 2000 for c in stable_calls), stable_calls)


if __name__ == "__main__":
    unittest.main()
