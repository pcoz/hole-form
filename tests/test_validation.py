"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Validation: every hole of each kind built from the hand fixtures validates; each planted malformed hole (a missing
field; a float; an empty reason; a hole that cites a limit; an unknown kind) is refused with a sentence naming the
fault.
"""
import copy
import unittest

import support
from holeform import form

KINDS = ("missing fact", "missing computation", "missing rule", "clash")


class FixturesValidate(unittest.TestCase):

    def test_at_least_two_fixtures_of_each_kind(self):
        kinds = [support.raw_hole(n)["kind"] for n in support.HOLE_FILES]
        for k in KINDS:
            self.assertGreaterEqual(kinds.count(k), 2, k)

    def test_every_fixture_hole_validates(self):
        for name in support.HOLE_FILES:
            with self.subTest(fixture=name):
                hole = form.finish(support.raw_hole(name))
                self.assertEqual([], form.validate(hole))
                self.assertTrue(hole["key"].startswith("sha256:"))
                self.assertEqual({"owner", "holder of the case", "developer"}, set(hole["said"]))

    def test_every_limit_notice_validates(self):
        for name in support.LIMIT_FILES:
            with self.subTest(fixture=name):
                self.assertEqual([], form.validate(support.raw_limit(name)))

    def test_every_hole_set_validates(self):
        for name in support.SET_FILES:
            with self.subTest(fixture=name):
                s = support.build_set(name, form)
                self.assertEqual([], form.validate(s))
                self.assertEqual("hole-set/1", s["form"])

    def test_planted_malformed_holes_are_refused_with_a_sentence_naming_the_fault(self):
        seen = set()
        for name in support.MALFORMED_FILES:
            plant = support.malformed(name)
            with self.subTest(fixture=name):
                with self.assertRaises(form.FormError) as cm:
                    form.finish(plant["hole"])
                said = str(cm.exception)
                self.assertIn(plant["fault"], said)
                self.assertTrue(said.endswith("."), said)
                seen.add(plant["fault"])
                # The same hole carrying a forged key and sentences is refused by validation as well.
                forged = copy.deepcopy(plant["hole"])
                forged["key"] = "sha256:" + "0" * 64
                forged["said"] = {"owner": "x.", "holder of the case": "x.", "developer": "x."}
                faults = form.validate(forged)
                self.assertTrue(faults)
                self.assertTrue(any(plant["fault"] in f for f in faults), faults)
        self.assertTrue({"takes", "float", "reason", "limit", "kind"} <= seen)

    def test_a_forged_key_or_sentence_is_refused(self):
        hole = form.finish(support.raw_hole("fact-written-notice.json"))
        bad = dict(hole, key="sha256:" + "1" * 64)
        self.assertTrue(any("key" in f for f in form.validate(bad)))
        bad = dict(hole, said=dict(hole["said"], owner="Something else."))
        self.assertTrue(any("said" in f for f in form.validate(bad)))

    def test_a_set_with_an_unfinished_search_and_no_limit_notice_is_refused(self):
        s = support.build_set("set-flat-four.json", form)
        mixed = dict(s, limits=[])
        faults = form.validate(mixed)
        self.assertTrue(any("limit" in f for f in faults), faults)
        claims = dict(s, complete=True)
        self.assertTrue(form.validate(claims))

    def test_a_phrase_matching_an_internal_pattern_is_refused(self):
        raw = support.raw_hole("fact-written-notice.json")
        raw["thing"] = raw["about"][0] = "h1a2b3c4d"
        with self.assertRaises(form.FormError) as cm:
            form.finish(raw, internal=support.INTERNAL)
        self.assertIn("internal", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
