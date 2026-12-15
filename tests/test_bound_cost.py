"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Cost of the method "bound" beside the method "size" (bound_timing.py). Wherever the method "size" finishes, the method
"bound" finishes and returns the same ways; wherever the method "bound" finishes, its ways are the oracle's. The table
of times and calls is printed by running bound_timing.py as a program.
"""
import unittest

import bound_timing
import support  # noqa: F401


class Cost(unittest.TestCase):

    def test_where_each_method_finishes(self):
        finished = {"size": 0, "bound": 0}
        for n in bound_timing.SIZES:
            for seed in bound_timing.SEEDS:
                a = bound_timing.time_one(n, "size", seed)
                b = bound_timing.time_one(n, "bound", seed)
                self.assertTrue(a["right"], (n, seed))
                self.assertTrue(b["right"], (n, seed))
                if a["finished"]:
                    self.assertTrue(b["finished"], (n, seed))
                    self.assertEqual(a["list"], b["list"], (n, seed))
                finished["size"] += a["finished"]
                finished["bound"] += b["finished"]
        self.assertGreaterEqual(finished["bound"], finished["size"])
        self.assertGreater(finished["bound"], 0)


if __name__ == "__main__":
    unittest.main()
