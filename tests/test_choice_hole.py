"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A choice is checked. A choice with fewer than two courses, a name given twice, a leads_to naming a question the hole
does not block, a matter not in about, a for_whom other than the decider, or a true_of, is refused in a sentence. A
well-formed choice validates and agrees with the schema file; it has four paragraphs in said, and none of them holds
its key, its position or anything the engine registered as internal. In a set a choice sorts after a missing rule and
before a missing computation, and a set of the four earlier kinds is in the order it had.
"""
import json
import random
import unittest

import builder
import jsonschema_check as jc
import support
import timeholes as T
from holeform import form

SCHEMA = json.loads((support.ROOT / "holeform" / "schema" / "hole-1.schema.json").read_text(encoding="utf-8"))
QS = ["Is the deposit to be returned in full?", "May the landlord keep part of the deposit?",
      "Is the landlord owed a late fee?"]


def faults(raw, internal=()):
    try:
        form.finish(raw, internal)
    except form.FormError as e:
        return e.faults
    return []


class Refused(unittest.TestCase):

    def assertRefused(self, raw, words, internal=()):
        f = faults(raw, internal)
        self.assertTrue(f, "not refused")
        self.assertIn(words, " ".join(f))

    def test_fewer_than_two_courses(self):
        self.assertRefused(T.choice(options=("bank transfer",)), "fewer than two courses")
        self.assertRefused(T.choice(options=()), "fewer than two courses")

    def test_a_name_given_twice(self):
        self.assertRefused(T.choice(options=("cheque", "cheque")), "names one option twice")

    def test_leads_to_naming_a_question_not_blocked(self):
        self.assertRefused(T.choice(leads_to=[{"question": T.Q2, "outcome": "no", "holds": "firmly"}]),
                           "not among the questions the hole blocks")

    def test_matter_not_in_about(self):
        self.assertRefused(T.choice(about=["the deposit"]), "does not name the matter")

    def test_for_whom_other_than_the_decider(self):
        for who in ("owner", "holder of the case", "developer", "the manager"):
            with self.subTest(for_whom=who):
                self.assertRefused(T.choice(for_whom=who), "for_whom")
        self.assertIn("must be the decider", " ".join(faults(T.choice(for_whom="owner"))))
        raw = support.raw_hole("rule-early-departure.json")
        raw["for_whom"] = "decider"
        self.assertRefused(raw, "must be the owner")

    def test_true_of_or_good_for_on_a_choice(self):
        self.assertRefused(T.choice(t=T.time(true_of={"at": "2027-01-04"})), "true_of on a choice")
        self.assertRefused(T.choice(t=T.time(good_for={"amount": "3", "unit": "day"})), "good_for on a choice")

    def test_other_faults_of_shape(self):
        raw = T.choice()
        raw["between"][0]["bears_on"] = [{"what": "cost"}]
        self.assertRefused(raw, "value is missing")
        raw = T.choice()
        raw["allowed_by"] = [{"piece": "another-piece", "number": 1, "text": "x"}]
        self.assertRefused(raw, "not in the hole's field in")
        raw = T.choice()
        del raw["decider"]
        self.assertRefused(raw, "decider is missing")
        raw = T.choice()
        raw["between"][1]["leads_to"] = {"not worked out": "the search stopped at its limit"}
        self.assertRefused(raw, "limit")
        raw = T.choice()
        raw["between"][0]["option"] = "slot:ABC12"
        self.assertRefused(raw, "internal", internal=support.INTERNAL)


class WellFormed(unittest.TestCase):

    def test_a_well_formed_choice_has_four_paragraphs_and_none_holds_anything_internal(self):
        raws = [T.choice(), T.choice(decider=None), T.choice(options=("road", "air", "sea"), matter="the carrier"),
                T.choice(leads_to={"not worked out": "the engine does not say"}),
                T.choice(t=T.time(T.wanted(until="2027-01-08", at_close="lapses", if_unfilled=[T.lapse_row()])))]
        raws[1]["allowed_by"] = {"not worked out": "the engine does not say"}
        for raw in raws:
            raw["position"] = ["slot:ABC123", "h0badf00d"]
            with self.subTest(matter=raw["matter"]):
                h = form.finish(raw, support.INTERNAL)
                self.assertEqual([], form.validate(h, support.INTERNAL))
                self.assertEqual([], jc.instance_faults(h, SCHEMA))
                self.assertEqual(["decider", "developer", "holder of the case", "owner"], sorted(h["said"]))
                for who, text in h["said"].items():
                    self.assertNotIn(h["key"], text)
                    self.assertNotIn(h["key"][len("sha256:"):][:12], text)
                    self.assertNotIn("slot:", text)
                    self.assertNotIn("h0badf00d", text)
                    self.assertNotIn("sha256", text)
                self.assertTrue(h["said"]["decider"].startswith("Which course is to be taken for"))
                for o in raw["between"]:
                    self.assertIn('"%s"' % o["option"], h["said"]["decider"])
                for who in ("owner", "holder of the case", "developer"):
                    self.assertTrue(h["said"][who].startswith("This asks nothing of you."))

    def test_the_earlier_kinds_keep_three_paragraphs(self):
        for name in support.HOLE_FILES:
            h = form.finish(support.raw_hole(name))
            self.assertEqual(["developer", "holder of the case", "owner"], sorted(h["said"]))

    def test_a_choice_with_a_paragraph_missing_or_altered_is_refused(self):
        h = form.finish(T.choice())
        bad = json.loads(json.dumps(h))
        del bad["said"]["decider"]
        self.assertTrue(form.validate(bad))
        bad = json.loads(json.dumps(h))
        bad["said"]["decider"] += " Choose quickly."
        self.assertTrue(any("said" in f for f in form.validate(bad)))


class Order(unittest.TestCase):

    def test_a_choice_sorts_after_a_missing_rule_and_before_a_missing_computation(self):
        names = ["clash-within-piece.json", "rule-early-departure.json", "computation-two-years.json",
                 "fact-written-notice.json", "rule-choice-fair-wear.json", "computation-arrears-exceed-rent.json"]
        holes = [form.finish(support.raw_hole(n)) for n in names] + [form.finish(T.choice()),
                                                                     form.finish(T.choice(matter="the carrier"))]
        rnd = random.Random(6060)
        for _ in range(50):
            rnd.shuffle(holes)
            s = form.make_set(of={"questions": QS}, holes=holes, ways=builder.ways_for(holes, QS), limits=[],
                              not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
            kinds = [h["kind"] for h in s["holes"]]
            self.assertEqual(["clash", "missing rule", "missing rule", "choice", "choice", "missing computation",
                              "missing computation", "missing fact"], kinds)
            self.assertEqual([], form.validate(s))

    def test_a_set_of_the_four_earlier_kinds_is_in_the_order_it_had(self):
        holes = [form.finish(h) for h in builder.Builder(6061).holes(80, builder.QUESTIONS)]
        self.assertEqual([h["key"] for h in sorted(holes, key=builder.order_key)],
                         [h["key"] for h in form.sort_holes(holes)])


if __name__ == "__main__":
    unittest.main()
