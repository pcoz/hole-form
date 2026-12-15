"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Stability. On 300 generated decision functions, half of which answer early by assuming a value for each unstated
fact (stabletables.py), find.stable reports "stable" exactly where an oracle that tries every state reached by supplying
further facts finds one outcome, and otherwise returns the oracle's smallest changing groups with the oracle's new
outcomes. The check is run from the facts each function's table knows and from those facts with one more supplied.

Under a limit, a result that is not complete never says "stable", and every group it lists is one of the oracle's.
"""
import random
import unittest

import stabletables
import support  # noqa: F401
from holeform import find

LIMITS = (1, 2, 5, 20)


def triple(o):
    return (o.settled, o.answer, o.holds)


def states(t):
    """The table's known facts, and the same with one further fact supplied."""
    out = [dict(t.known)]
    rnd = random.Random(t.seed)
    if t.unknown:
        x = rnd.choice(t.unknown)
        out.append(dict(t.known, **{x: rnd.choice(t.domains[x])}))
    return out


class Stable(unittest.TestCase):

    def test_stable_exactly_where_the_oracle_finds_one_outcome(self):
        seen = {"stable": 0, "changes": 0, "answered and changed": 0, "early": 0, "size two or more": 0,
                "to not settled": 0}
        for i in range(stabletables.FUNCTIONS):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            seen["early"] += t.early
            for state in states(t):
                where = (t.seed, state)
                here, stable, smallest = t.stability(q, state)
                r = find.stable(t.decide(), t.facts, q, state)
                self.assertTrue(r["complete"], where)
                self.assertIsNone(r["limit"], where)
                self.assertEqual(here, triple(r["outcome"]), where)
                self.assertEqual(stable, r["stable"], where)
                got = sorted((sorted(c["facts"].items()), triple(c["outcome"])) for c in r["changes"])
                want = sorted((sorted(e.items()), o) for e, o in smallest)
                self.assertEqual(want, got, where)
                for c in r["changes"]:
                    self.assertEqual(dict(state, **c["facts"]), c["case"]["facts"], where)
                seen["stable" if stable else "changes"] += 1
                if not stable:
                    seen["answered and changed"] += here[0]
                    seen["size two or more"] += len(smallest[0][0]) > 1
                    seen["to not settled"] += any(not o[0] for _, o in smallest)
        self.assertTrue(all(v > 5 for v in seen.values()), seen)
        self.assertTrue(seen["stable"] > 100 and seen["changes"] > 100 and seen["answered and changed"] > 100, seen)

    def test_a_result_under_a_limit_claims_nothing_the_oracle_denies(self):
        partial = 0
        for i in range(0, stabletables.FUNCTIONS, 3):
            t = stabletables.Early(26000 + i)
            q = t.questions[0]
            here, stable, smallest = t.stability(q, t.known)
            want = [(sorted(e.items()), o) for e, o in smallest]
            for limit in LIMITS:
                r = find.stable(t.decide(), t.facts, q, t.known, limit=limit)
                where = (t.seed, limit)
                self.assertLessEqual(r["calls"], limit, where)
                if r["complete"]:
                    self.assertEqual(stable, r["stable"], where)
                    continue
                partial += 1
                self.assertIsNotNone(r["limit"], where)
                self.assertEqual("limit/1", r["limit"]["form"], where)
                self.assertIsNot(True, r["stable"], where)
                if r["stable"] is False:
                    self.assertFalse(stable, where)
                for c in r["changes"]:
                    self.assertIn((sorted(c["facts"].items()), triple(c["outcome"])), want, where)
        self.assertGreater(partial, 20)

    def test_an_answer_that_assumes_an_unstated_flag(self):
        """A function that answers once two facts are known and takes an unstated flag as "not so". Supplying the
        flag as "so" changes the answer, and that is the one smallest group."""
        decl = [{"name": "the income", "takes": "an amount", "thresholds": [{"comparison": "at most",
                                                                             "amount": "2000"}]},
                {"name": "the household size", "takes": "one of", "values": ["1", "2"]},
                {"name": "an elderly member", "takes": "so or not so"}]

        def screen(m):
            if "the income" not in m or "the household size" not in m:
                return None
            if m.get("an elderly member") == "so":
                return "eligible"
            return "eligible" if int(m["the income"]) <= 2000 else "ineligible"
        known = {"the income": "2001", "the household size": "2"}
        r = find.stable(screen, decl, "Is the household eligible?", known)
        self.assertFalse(r["stable"])
        self.assertEqual([{"an elderly member": "so"}], [c["facts"] for c in r["changes"]])
        self.assertEqual("eligible", r["changes"][0]["outcome"].answer)
        self.assertEqual(dict(known, **{"an elderly member": "so"}), r["changes"][0]["case"]["facts"])
        r = find.stable(screen, decl, "Is the household eligible?", dict(known, **{"an elderly member": "so"}))
        self.assertTrue(r["stable"])
        self.assertTrue(r["complete"])


if __name__ == "__main__":
    unittest.main()
