"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Stops: no printed view and no sentence of a hole ends a sentence twice. A statement's text or a question
already ends with its own stop (".", "?" or "!"), inside or outside closing quotation marks; the package adds no
second one after it.
"""
import re
import unittest

import builder
import support
from holeform import form, views

DOUBLE = re.compile(r'[.?!]"?\.(?!\d)')
ENGINE = {"name": "stand-in", "version": "1"}


class Stops(unittest.TestCase):

    def assertSingle(self, text, where):
        m = DOUBLE.search(text)
        self.assertIsNone(m, "%s: %r" % (where, text[max(0, m.start() - 60):m.end() + 5] if m else ""))

    def test_no_view_prints_a_double_stop(self):
        sets = [support.build_set("set-over-questions.json", form)]
        qs = builder.QUESTIONS[:5]
        holes = [form.finish(h) for h in builder.Builder(77).holes(30, qs, case=None)]
        sets.append(form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                                  not_mapped=[], complete=True, engine=ENGINE))
        for s in sets:
            self.assertSingle(views.interface_text(s), "the interface")
            for row in views.interface(s)["tools"]:
                self.assertSingle(row["description"], "a tool's description")
            self.assertSingle(views.readiness_text(s), "the readiness report")
        self.assertSingle(views.readiness_text(support.build_set("set-flat-four.json", form)), "readiness")

    def test_no_sentence_of_a_hole_has_a_double_stop(self):
        holes = [form.finish(support.raw_hole(n)) for n in support.HOLE_FILES]
        holes += [form.finish(h) for h in builder.Builder(78).holes(200, builder.QUESTIONS)]
        for h in holes:
            for who, text in h["said"].items():
                self.assertSingle(text, "said to the %s" % who)


class PrintedSentences(unittest.TestCase):
    """The two limitations the package prints, word for word, and where every view prints them."""

    WANT = (
        "Holes depend on what was written and what was asked. An engine can report a hole only for something its "
        "rules mention or a question touches. If a rule was never written about a subject that nobody raised, there "
        "is no hole for it.",
        "A filling can pass every test and still be the wrong rule. The tests detect a conflict and a gap that has "
        "not been closed. A named person has to confirm that a rule says what its owner meant.",
    )

    def test_the_limitations_word_for_word(self):
        import holeform
        self.assertEqual(self.WANT, holeform.LIMITS)
        self.assertEqual("hole-form-1.6.1", holeform.RELEASE)

    def test_every_printed_view_lists_the_limitations_under_one_heading(self):
        s = support.build_set("set-over-questions.json", form)
        tail = "\n".join(["", "Limitations"] + ["- %s" % x for x in self.WANT]) + "\n"
        for text in (views.interface_text(s), views.readiness_text(s)):
            self.assertTrue(text.endswith(tail), text[-400:])


if __name__ == "__main__":
    unittest.main()
