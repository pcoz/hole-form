"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Clashes. On 300 generated sets of statements with a consistency function, the smallest conflicting sets equal
the oracle's. Each clash lists one repair per member (withdraw that member), and the changes of each repair equal the
oracle's account of what then stands.

Each generated set mixes statements of a piece, particulars and reports. Its consistency function holds a hidden list
of conflicts, each a few statements that cannot stand together, and says that a subset stands when it contains none of
them. The oracle tries every subset of the statements.
"""
import itertools
import random
import unittest

import support  # noqa: F401
from holeform import find, form

SETS = 300
TEXTS = ["Leave is granted for school holidays.", "No leave is granted in December.", "The application was made in May.",
         "The application was made in December.", "The employee has ten days left.", "The employee has no days left.",
         "Leave over five days needs a manager.", "The manager approved the application.",
         "The manager was away all week.", "The application covers six days.", "The application covers two days.",
         "Leave is paid at the full rate."]
WHAT = ["statement", "statement", "particular", "report"]


class Generated:
    def __init__(self, seed):
        rnd = random.Random(seed)
        n = rnd.randint(1, 8)
        self.statements = []
        for i, text in enumerate(rnd.sample(TEXTS, n)):
            what = rnd.choice(WHAT)
            s = {"what": what, "text": text}
            if what == "statement":
                s.update({"piece": "leave-rules", "number": i + 1, "owner": "Dana Levi"})
            elif what == "report":
                s["source"] = "the team calendar"
            self.statements.append(s)
        texts = [s["text"] for s in self.statements]
        self.conflicts = [frozenset(rnd.sample(texts, rnd.randint(1, min(3, n)))) for _ in range(rnd.randint(0, 4))]

    def consistent(self, subset):
        have = {s["text"] for s in subset}
        return not any(c <= have for c in self.conflicts)

    def oracle(self):
        texts = [s["text"] for s in self.statements]
        bad = [frozenset(c) for k in range(len(texts) + 1) for c in itertools.combinations(texts, k)
               if any(x <= frozenset(c) for x in self.conflicts)]
        return [b for b in bad if not any(o < b for o in bad)]

    def stands_without(self, text):
        return self.consistent([s for s in self.statements if s["text"] != text])


class Clashes(unittest.TestCase):

    def test_the_clashes_are_the_oracle_s_with_their_repairs(self):
        seen = {"none": 0, "one": 0, "several": 0, "changes": 0, "no change": 0, "mixed": 0}
        for i in range(SETS):
            g = Generated(1900 + i)
            s = find.clashes(g.consistent, g.statements, piece="leave-rules")
            self.assertEqual([], form.validate(s), i)
            self.assertTrue(s["complete"])
            got = [frozenset(m["text"] for m in h["members"]) for h in s["holes"]]
            want = g.oracle()
            self.assertEqual(sorted(want, key=sorted), sorted(got, key=sorted), i)
            seen["none" if not want else "one" if len(want) == 1 else "several"] += 1
            for h in s["holes"]:
                self.assertEqual("clash", h["kind"])
                members = [form.reduce_member(m) for m in h["members"]]
                self.assertEqual(sorted(members, key=form.canonical),
                                 sorted([r["member"] for r in h["repairs"]], key=form.canonical), i)
                for r in h["repairs"]:
                    self.assertEqual("withdraw", r["repair"])
                    self.assertIsNone(r["other"])
                    if g.stands_without(r["member"]["text"]):
                        want_changes = [{"question": find.CLASH_QUESTION, "from": "no", "to": "yes"}]
                        seen["changes"] += 1
                    else:
                        want_changes = []
                        seen["no change"] += 1
                    self.assertEqual(want_changes, r["changes"], i)
                whats = {m["what"] for m in h["members"]}
                if "statement" in whats and whats - {"statement"}:
                    seen["mixed"] += 1
                    self.assertEqual("owner", h["for_whom"])
                    self.assertEqual(["holder of the case"], h["also"])
            if s["holes"]:
                self.assertEqual([{"question": find.CLASH_QUESTION, "ways": [[h["key"] for h in s["holes"]]],
                                   "complete": True}], s["ways"])
        self.assertTrue(all(v > 5 for v in seen.values()), seen)

    def test_a_limit_keeps_only_smallest_sets_and_says_so(self):
        for i in range(60):
            g = Generated(1900 + i)
            want = g.oracle()
            for limit in (1, 2, 5, 10):
                s = find.clashes(g.consistent, g.statements, limit=limit, piece="leave-rules")
                self.assertEqual([], form.validate(s))
                for h in s["holes"]:
                    self.assertIn(frozenset(m["text"] for m in h["members"]), want)
                if not s["complete"]:
                    self.assertEqual(1, len(s["limits"]))

    def test_a_consistency_function_that_does_not_answer_true_or_false_is_refused(self):
        with self.assertRaises(find.FindError):
            find.clashes(lambda subset: "fine", [{"what": "statement", "text": "A.", "piece": "p", "number": 1}])


if __name__ == "__main__":
    unittest.main()
