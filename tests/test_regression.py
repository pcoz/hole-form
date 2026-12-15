"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Regression: the results match the stored results. On the 300 generated functions of ruletables.py with one question,
by both methods, and on 60 functions with two questions, the missing facts with their each_value rows, the missing
rules and the ways equal those stored in fixtures/regression/results.json. The comparison leaves out what
regression_results.py leaves out: the sentences, the cases that show each hole, the record of the search and the
version of the engine.
"""
import json
import unittest

import regression_results
import support

STORED = support.FIXTURES / "regression" / "results.json"


class Regression(unittest.TestCase):

    def test_the_results_match_the_stored_results(self):
        before = json.loads(STORED.read_text(encoding="utf-8"))
        self.assertEqual(660, len(before["sets"]))
        now = regression_results.emit()
        self.assertEqual(sorted(before["sets"]), sorted(now["sets"]))
        differ = [k for k in sorted(now["sets"]) if now["sets"][k] != before["sets"][k]]
        self.assertEqual([], differ)
        self.assertEqual(before["ways"], now["ways"])
        self.assertEqual(660, len(now["sets"]))


if __name__ == "__main__":
    unittest.main()
