"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The documents describe what stands meanwhile. The specification states each rule in the section it belongs to, and
every sentence and fault it quotes is one the package gives. The guide has a worked example, with its question and its
answer, for each new call. The README, the book, the use cases, the quickstart and the changelog describe the addition.
The example program deposit_meanwhile.py shows each thing it is meant to show. The Python examples of the documents are
run by test_examples.py.
"""
import re
import subprocess
import sys
import unittest

import meanwhileholes as M
import support
import timeholes as T
from holeform import form, words
from test_time_documents import read, section

DOCS = support.ROOT / "docs"


class Specification(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = (DOCS / "specification.md").read_text(encoding="utf-8")

    def assertStates(self, heading, *phrases):
        body = section(self.text, heading)
        for p in phrases:
            with self.subTest(section=heading, phrase=p):
                self.assertIn(p, body)

    def test_the_field(self):
        self.assertStates("1.11 What stands meanwhile", *["| `%s` |" % f for f in form.MEANWHILE_FIELDS])
        self.assertStates("1.11 What stands meanwhile", *['`"%s"`' % x for x in form.GROUNDS + form.IN_FACT])
        self.assertStates(
            "1.11 What stands meanwhile", "A hole of any kind may carry it", "the same way for every kind",
            "Null exactly where `what_stands` is null", "A statement is of a piece of the hole's `in`",
            "Each is named once", "| Nothing held | null | null | empty |", "statements only",
            "the engine looked and found nothing", "never writes a meanwhile that the engine did not give",
            "does not interpret them", "may report that to the owner as a missing rule", "outside the hole's identity",
            "never a filling", "Does anything held say that this is to stand?", "`not_mapped`",
            "What stands ends when the hole is settled", "`form.meanwhile_faults(meanwhile, pieces)`",
            "`words.meanwhile_said(meanwhile, own, time=None, pieces=())`")

    def test_the_sections_it_touches(self):
        self.assertStates("1.1 Common fields", "optional field `meanwhile` (1.11)",
                          "| any kind carrying `meanwhile` | the whole field |")
        self.assertStates("1.7 Identity", "`meanwhile` is outside identity too")
        self.assertStates("1.8 Ordering", "the `stated_in` and `bears_on` of `meanwhile`")
        self.assertStates("4.1 Entries", "a copy of the hole's field as it stood", "No other entry carries it")
        self.assertStates("5.2 Readiness report", '`"not so in fact"`', "`next` is worked out as before",
                          "then nothing held, bare fact, general rule, stated rule and not worked out")
        self.assertStates("5.3 Sentences", "the owner on every kind", "What stands, and nothing else")
        self.assertStates("7.4 Scope", "`meanwhile`, `shown_by` and `time` on a hole")
        self.assertStates("9.2 Missing facts and missing rules", "meanwhile=None)`")

    def test_each_sentence_quoted_is_one_the_package_gives(self):
        body = section(self.text, "5.3 Sentences")
        body = body[body.index("| Where | The sentence |"):body.index("On bare fact, and where nothing is held")]
        quoted = re.findall(r"`([A-Z][^`]*\.)`", body)
        self.assertEqual(16, len(quoted))
        given = []
        for t in (None, T.time(T.wanted(until="2027-01-08")),
                  T.time(T.wanted(until="2027-01-08", at_close="lapses", if_unfilled=[]))):
            for _, f in M.well_formed() + [("", {"not worked out": "reason"})]:
                given.append(words.meanwhile_said(f, True, t, ["deposits"]))
        text = re.sub(r'"[^"]*"', '"…"', "\n".join(given))
        for s in quoted:
            with self.subTest(sentence=s):
                self.assertIn(s[:-1] if s.endswith('".') else s, text)


class OtherDocuments(unittest.TestCase):

    def test_the_guide_has_an_example_with_its_question_and_answer_for_each_call(self):
        guide = (DOCS / "guide.md").read_text(encoding="utf-8")
        body = guide[guide.index("\n## What stands meanwhile\n"):guide.index("\n## Hole sets and limit notices\n")]
        parts = body.split("\n### ")[1:]
        calls = ['"meanwhile": {', "words.meanwhile_said(", "form.meanwhile_faults(", "words.meanwhile_said(", "meanwhile={",
                 "views.readiness(", 'entry["meanwhile"]']
        self.assertEqual(len(calls), len(parts))
        for call, part in zip(calls, parts):
            with self.subTest(call=call):
                q, code, out, a = (part.index(x) for x in ("\n**Question:** ", "\n```python\n", "\nIt prints:\n",
                                                           "\n**Answer:** "))
                self.assertTrue(q < code < out < a)
                self.assertIn(call, part[code:out])
                self.assertIn("*Limitation:*", part + body.split("\n### ")[0])

    def test_the_other_documents(self):
        self.assertIn("**what stands while it is open**", read(support.ROOT / "README.md"))
        self.assertIn("**What stands meanwhile is what the engine reports.**", read(support.ROOT / "README.md"))
        book = support.ROOT / "ebook" / "chapters"
        self.assertIn("**what stands while it is open**", read(book / "02_holes.md"))
        self.assertIn("**bare fact**", read(book / "05_hard_coded_decisioning_and_workflow.md"))
        self.assertIn("What stands meanwhile", read(book / "07_the_library.md"))
        self.assertIn("### What holds while a matter is open", read(DOCS / "use-cases.md"))
        self.assertIn("`meanwhile`", read(DOCS / "quickstart.md"))
        log = (support.ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        entry = log.split("## 1.8\n", 1)[1].split("\n## ", 1)[0]
        for p in ("*Limitation:*", "`form.meanwhile_faults`", "`words.meanwhile_said`", "`views.readiness`",
                  "`find.facts`", "`examples/deposit_meanwhile.py`", "outside a hole's identity"):
            self.assertIn(p, entry)


class Example(unittest.TestCase):

    def test_the_example_shows_what_it_is_for(self):
        r = subprocess.run([sys.executable, "-B", str(support.ROOT / "examples" / "deposit_meanwhile.py")],
                           capture_output=True, cwd=str(support.ROOT), env=support.python_env(), timeout=120)
        self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))
        out = r.stdout.decode("utf-8").replace("\r\n", "\n")
        flats = re.split(r"(?m)^In flat \d+$", out)
        self.assertEqual(5, len(flats))
        for part, p in zip(flats[1:], ("Nothing held says what stands", "It stands on bare fact.",
                                       "It is to stand by statement 3 of deposits",
                                       "The case shows otherwise: the landlord holds the deposit.")):
            self.assertIn(p, part)
            self.assertIn("the developer is told: ", part)
        self.assertIn("nothing said of what stands: True.", out)
        self.assertIn("What stands ends when the hole lapses.", out)
        self.assertIn("What stood until then: the pump is running, on bare fact.", out)


if __name__ == "__main__":
    unittest.main()
