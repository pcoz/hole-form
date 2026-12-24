"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The sentences of what stands meanwhile, word for word. The hole's own addressee and the owner are told what stands, who
keeps it so, the ground with each statement it rests on, whether the case shows it, what else is held about it and when
it ends. Any other addressee is told what stands and nothing else. The sentences are the same on every kind, and are
those words.meanwhile_said() gives for the field alone. They follow the sentences the hole has without the field.
"""
import copy
import re
import unittest

import meanwhileholes as M
import support
import timeholes as T
from holeform import form, words

UNTIL = "2027-01-08"
ENDINGS = [
    (None, "No date is set, so it stands for as long as this is open."),
    (T.time(T.wanted("2027-01-04")), "No date is set, so it stands for as long as this is open."),
    (T.time(None, None, None), "No date is set, so it stands for as long as this is open."),
    (T.time(T.wanted(until=UNTIL)), "It goes on standing while the hole is late."),
    (T.time(T.wanted(until=UNTIL, at_close="lapses", if_unfilled=[])), "What stands ends when the hole lapses."),
]
# Where the case does not show it standing, no sentence says that it stands.
ENDINGS_TO = ["No date is set, so this is to stand for as long as the matter is open"] * 3 + [
    "This is to stand while the hole is late as well", "This is to stand until the hole lapses"]
IS = "While this is open, the agent holds the deposit. The agent keeps it so."
IS_TO = "While this is open, this is to stand: the agent holds the deposit. The agent is to keep it so."
BY_3 = ('It is to stand by statement 3 of deposits: "While the check-out report is missing, the agent holds the '
        'deposit."')
BY_5 = ('No statement speaks of this by name. It is to stand by statement 5 of deposits, which covers it as one of a '
        'kind: "While any matter about a deposit is not settled, the agent holds the deposit."')
IN_FACT = [("so", None, "The case shows that it does stand so."),
           ("not known", None, "The case does not say whether it does stand so."),
           ("not so", None, "The case shows otherwise."),
           ("not so", M.INSTEAD, "The case shows otherwise: the landlord holds the deposit.")]


def said(f, own=True, t=None):
    return words.meanwhile_said(f, own, t, ["deposits"])


class Words(unittest.TestCase):

    def test_a_rule_with_each_state_in_fact_and_each_ending(self):
        for ground, rests, by in (("stated rule", M.S3, BY_3), ("general rule", M.S5, BY_5)):
            for in_fact, instead, shown in IN_FACT:
                f = M.field(ground=ground, stated_in=[rests], in_fact=in_fact, instead=instead)
                stands = IS if in_fact == "so" else IS_TO
                for (t, ending), to in zip(ENDINGS, ENDINGS_TO):
                    if in_fact != "so":
                        ending = to + (", and the case shows that it does not." if in_fact == "not so" else ".")
                    with self.subTest(ground=ground, in_fact=in_fact, ending=ending):
                        self.assertEqual(" ".join([stands, by, shown, ending]), said(f, t=t))
                        self.assertEqual(stands.split(". ")[0] + ".", said(f, own=False, t=t))

    def test_no_sentence_says_that_a_thing_stands_which_the_case_does_not_show(self):
        for name, f in M.well_formed():
            if f.get("in_fact") not in ("not so", "not known") or f["what_stands"] is None:
                continue
            for t, _ in ENDINGS:
                text = said(f, t=t)
                with self.subTest(example=name, text=text):
                    self.assertNotRegex(text, r"\b[Ii]t stands|goes on standing|What stands ends|keeps it so")
                    self.assertEqual(f["in_fact"] == "not so", text.endswith("and the case shows that it does not."))

    def test_bare_fact(self):
        for t, ending in ENDINGS:
            self.assertEqual(IS + " No statement of deposits says that it is to stand. It stands on bare fact. "
                             + ending, said(M.bare(), t=t))
            self.assertEqual("While this is open, the agent holds the deposit.", said(M.bare(), own=False, t=t))
        self.assertIn("No statement of deposits, leases or guide says that it is to stand.",
                      words.meanwhile_said(M.bare(), True, None, ["deposits", "leases", "guide"]))
        self.assertIn("No statement held says that it is to stand.", words.meanwhile_said(M.bare(), True))

    def test_nothing_held(self):
        for t, _ in ENDINGS:
            self.assertEqual("Nothing held says what stands while this is open: no statement of deposits speaks of it, "
                             "and the case does not say.", said(M.nothing(), t=t))
            self.assertEqual("Nothing held says what stands while this is open.", said(M.nothing(), own=False, t=t))

    def test_not_worked_out(self):
        for t, _ in ENDINGS:
            self.assertEqual("What stands while this is open is not worked out: the engine does not look for what "
                             "stands.", said(M.NOT_WORKED_OUT, t=t))
            self.assertEqual("What stands while this is open is not worked out.",
                             said(M.NOT_WORKED_OUT, own=False, t=t))

    def test_an_order_given_in_the_case_and_more_than_one_reference(self):
        self.assertIn('It is to stand by the particular "Hold the deposit until the report comes."',
                      said(M.field(stated_in=[M.ORDER])))
        self.assertIn('It is to stand by statement 3 of deposits: "While the check-out report is missing, the agent '
                      'holds the deposit." and the particular "Hold the deposit until the report comes."',
                      said(M.field(stated_in=[M.S3, M.ORDER])))
        self.assertIn("It is to stand by statement 5 of deposits and statement 3 of deposits, which cover it as one of "
                      'a kind: "While any matter about a deposit is not settled, the agent holds the deposit." and '
                      '"While the check-out report is missing, the agent holds the deposit."',
                      said(M.field(ground="general rule", stated_in=[M.S5, M.S3])))

    def test_what_else_is_held_and_no_keeper(self):
        self.assertEqual("While this is open, the agent holds the deposit. No statement of deposits says that it is to "
                         "stand. It stands on bare fact. Held about it: the sum: 1,200 pounds; interest: none is "
                         "earned. No date is set, so it stands for as long as this is open.",
                         said(M.bare(kept_by=None, bears_on=M.BEARS)))
        self.assertNotIn("keep", said(M.field(kept_by=None, in_fact="not known")))


class OnAHole(unittest.TestCase):

    def test_the_paragraphs_on_every_kind(self):
        """The paragraph of the hole without the field, then the field's sentences, the same on every kind."""
        for t in (None, T.time(T.wanted(until=UNTIL)), T.time(T.wanted(until=UNTIL, at_close="lapses",
                                                                       if_unfilled=[]))):
            for name, f in M.well_formed():
                full, other = said(f, True, t), said(f, False, t)
                for kind in form.KINDS:
                    with self.subTest(kind=kind, example=name):
                        before, now = M.hole(kind, t=t), M.hole(kind, f, t)
                        self.assertEqual(set(before["said"]), set(now["said"]))
                        for who in now["said"]:
                            tail = full if who in ("owner", now["for_whom"]) else other
                            self.assertEqual("%s %s" % (before["said"][who], tail), now["said"][who])

    def test_no_sentence_holds_a_key_a_position_or_an_internal_string_or_stops_twice(self):
        for kind in form.KINDS:
            for name, f in M.well_formed():
                r = M.raw(kind, f)
                r["position"] = ["h0badc0de", 77, "mem#77"]
                h = form.finish(r, support.INTERNAL)
                for text in h["said"].values():
                    self.assertNotIn(h["key"], text)
                    self.assertNotIn(h["key"][7:19], text)
                    for p in support.INTERNAL:
                        self.assertIsNone(re.search(p, text))
                    self.assertIsNone(re.search(r'[.?!]"?\.(?!\d)', text), text)
                moved = copy.deepcopy(r)
                moved["position"] = [1]
                self.assertEqual(h["said"], form.finish(moved)["said"])


if __name__ == "__main__":
    unittest.main()
