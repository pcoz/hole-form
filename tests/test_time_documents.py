"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The documents describe time in a hole and the choice. The specification states each rule in the section it belongs
to; the guide, the README, the use cases and the changelog describe the additions; the choice shown in the guide is a
hole the library finishes; the example program order_in_time.py prints what the guide shows for it and states each
thing it is meant to show. The Python examples of the documents are run by test_examples.py.
"""
import json
import re
import subprocess
import sys
import unittest

import support
from holeform import form

DOCS = support.ROOT / "docs"


def read(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def section(text, heading):
    """The text of a section of the specification, from its heading to the next heading of its level or above."""
    m = re.search(r"(?m)^(#+) %s\n" % re.escape(heading), text)
    assert m, heading
    level = len(m.group(1))
    rest = text[m.end():]
    n = re.search(r"(?m)^#{1,%d} " % level, rest)
    return " ".join((rest[:n.start()] if n else rest).split())


class Specification(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = (DOCS / "specification.md").read_text(encoding="utf-8")

    def assertStates(self, heading, *phrases):
        body = section(self.text, heading)
        for p in phrases:
            with self.subTest(section=heading, phrase=p):
                self.assertIn(p, body)

    def test_the_field_time(self):
        self.assertStates("1.10 Time in a hole", "`wanted`", "`true_of`", "`good_for`", '`"stays wanted"`',
                          '`"lapses"`', "`if_unfilled` is given only with `\"lapses\"`", "Both ends of a span belong",
                          "`from` is not after `until`", "30 February", "Every instant of one hole is in one notation",
                          "29 February going to 28 February", "may be carried by a missing fact only",
                          "The package does not read it", "`standing(hole, at)`", "`good_until(hole, true_of)`",
                          "`later(instant, amount, unit)`", '`"not yet wanted"`', '`"late"`', '`"lapsed"`',
                          "from the end of the span")
        self.assertStates("1.1 Common fields", "optional field `time`", "`if_unfilled` of `time.wanted`",
                          '`"decider": string`')
        self.assertStates("1.7 Identity", "`time`, reduced to `wanted` without its `if_unfilled`, and `true_of`",
                          "`good_for` and `if_unfilled` are outside identity", "two holes with two keys")

    def test_the_choice(self):
        self.assertStates("1.9 Choice", "`matter`", "`between`", "`option`", "`leads_to`", "`bears_on`",
                          "`allowed_by`", "`decider`", '`for_whom` is always `"decider"`', "four paragraphs",
                          "A rule that always makes the choice belongs in the piece")
        self.assertStates("1.8 Ordering", "clash, missing rule, choice, missing computation, missing fact")
        self.assertStates("1.0 Terms", "**decider**", "four parties")
        self.assertStates("1.7 Identity", "the `option` names of `between`, sorted")

    def test_proposals(self):
        self.assertStates("2.2 Proposers", "| choice | Anyone | The decider |")
        self.assertStates("2.3 Returns", '`{"option": the name of one of the listed courses, "why": words or null}`',
                          '`"at": instant`', "must cover the hole's span", "a course that is not among the listed courses")
        self.assertStates("2.4 Acceptance and confirmation", '`{"choice": option}`',
                          "unless the decider proposed it as a named person", "`on`, a calendar date",
                          "not yet wanted, or that has lapsed, is refused", "came late", "`good_until` has already "
                          "passed", "raises `times.TimeError`")

    def test_the_ledger(self):
        self.assertStates("4.1 Entries", '`"expired"`', '`"lapsed"`', '"good_until": instant or null}`',
                          "a ledger written before the field existed reads and can be added to",
                          "| `in use` | `withdrawn`, `expired` |")
        self.assertStates("4.4 Time in the ledger", "`Ledger.expire(at, when=None)`", "by the rule of a withdrawal",
                          "`Ledger.lapse(hole, at, when=None)`", "once only", "is not in force")

    def test_views_and_the_finder(self):
        self.assertStates("5.2 Readiness report", "`views.readiness(hole_set, ledger=None, since=0, at=None, on=None)`",
                          "`due`", "soonest first", '`"in time"`', "Without the moment")
        self.assertStates("5.1 Host interface", "A choice has no row")
        self.assertStates("5.3 Sentences", "| choice | decider |", "A paragraph to another addressee gains the span "
                                                                     "only")
        self.assertStates("9.2 Missing facts and missing rules", 'settle="answered", time=None)`', "on no other hole")
        self.assertStates("7.2 Layout", "times.py")
        self.assertStates("7.4 Scope", "`shown_by` and `time` on a hole", "a kind of hole for an act")


class OtherDocuments(unittest.TestCase):

    def test_the_guide(self):
        guide = (DOCS / "guide.md").read_text(encoding="utf-8")
        self.assertIn("\n## Time in a hole\n", guide)
        self.assertIn("\n### Choice\n", guide)
        flat = " ".join(guide.split())
        for p in ("`times.standing(hole, at)`", "`Ledger.expire(at)`", "`Ledger.lapse(hole, at)`",
                  "every choice between courses, unless the decider proposed it as a named person",
                  "clashes first, then missing rules, then each choice, then missing computations and missing facts"):
            self.assertIn(p, flat)

    def test_the_choice_shown_in_the_guide_is_a_hole_the_library_finishes(self):
        guide = (DOCS / "guide.md").read_text(encoding="utf-8")
        body = re.search(r'```json\n(\{\n "form": "hole/1", "kind": "choice".*?)```\n', guide, re.S).group(1)
        h = form.finish(json.loads(body))
        self.assertEqual([], form.validate(h))
        self.assertEqual(4, len(h["said"]))

    def test_the_readme_the_use_cases_and_the_changelog(self):
        readme = read(support.ROOT / "README.md")
        self.assertIn("**A choice is open.**", readme)
        self.assertIn("**by when it is wanted**", readme)
        self.assertIn("**Time is as of the moment the caller gives.**", readme)
        uses = read(DOCS / "use-cases.md")
        for h in ("A choice left to the person who has the say", "A deadline, and what follows if nobody answers",
                  "An answer that goes stale"):
            self.assertIn("### " + h, uses)
        log = (support.ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        unreleased = log.split("## Unreleased", 1)[1].split("\n## ", 1)[0]
        for p in ("Time in a hole", "`holeform/times.py`", "`Ledger.expire`", "`Ledger.lapse`", '`"choice"`',
                  '`"decider"`', "`examples/order_in_time.py`"):
            self.assertIn(p, unreleased)


class Example(unittest.TestCase):

    def test_the_example_shows_what_it_is_for(self):
        r = subprocess.run([sys.executable, "-B", str(support.ROOT / "examples" / "order_in_time.py")],
                           capture_output=True, cwd=str(support.ROOT), env=support.python_env(), timeout=120)
        self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))
        out = r.stdout.decode("utf-8").replace("\r\n", "\n")
        for p in ('choice: "the carrier", from the decider, by 2027-03-07 (wanted).',
                  'missing fact: "an export licence is held", from the holder of the case, by 2027-03-06',
                  "the carrier: in use.", "On 2027-03-04, the order may be invoiced.",
                  "The licence is good until 2027-04-02.", "Holes to reopen: 1.",
                  'missing fact: "an export licence is held", from the holder of the case, by 2027-03-06 (late).',
                  "the carrier: refused, the hole lapsed", "The lapse is recorded on line",
                  'Then the answer to "May the order be invoiced?" is "yes, by road'):
            self.assertIn(p, out)
        self.assertEqual(3, len(re.findall(r"(?m)^  \S.*: in use\.$", out.split("Second run")[0])))


if __name__ == "__main__":
    unittest.main()
