"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The documents show how the additions of releases 1.7 and 1.8 are used: time in a hole, a choice between courses, and
what stands meanwhile. Every program shown in the specification, the use cases, the book and the changelog runs and
prints what is shown, character for character (test_examples.py does the same for the guide, the README and the
quickstart). Each program in a folder of its own under
examples/ prints what its page shows, and the index names every example. The examples in the docstrings hold. Each
addition is shown in a program of every document but the changelog, which points to the guide, and in the docstrings.
Every example in a document has its question before it and its answer after it.
"""
import doctest
import importlib
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

import support
from test_examples import blocks, run

ROOT = support.ROOT
EXAMPLES = ROOT / "examples"
PAGES = ("time_in_a_hole", "choice_between_courses", "what_stands_meanwhile", "one_deposit")
MODULES = ("times", "form", "words", "find", "record", "views", "fill")
# Each document that test_examples.py does not run, with the number of programs in it.
DOCUMENTS = {"docs/specification.md": 9, "docs/use-cases.md": 6, "CHANGELOG.md": 3,
             "ebook/chapters/04_passing_a_hole.md": 2,
             "ebook/chapters/05_hard_coded_decisioning_and_workflow.md": 1, "ebook/chapters/07_the_library.md": 2}
# Each addition, and what a program that shows it holds.
ADDITIONS = {
    "a span": r'"until": "2027|span\("2027|wanted\("2027', "stays wanted": r'"stays wanted"', "lapses": r'"lapses"',
    "true at": r'\{"at": "2027', "true within": r'"within": ', "true throughout": r'"throughout": ',
    "good for": r'"good_for": \{', "times.standing": r"times\.standing\(", "times.good_until": r"\.good_until\(",
    "times.later": r"times\.later\(", "times.compare": r"times\.compare\(", "times.parse": r"times\.parse\(",
    "a proposal on a date": r"on=", "find.facts with time": r"time=(\{|TIME|time)", "Ledger.expire": r"\.expire\(",
    "Ledger.lapse": r"\.lapse\(", "readiness on a date": r"readiness\([^)]*on=", "a choice": r'"choice"',
    "an unlisted course": r'"sell the flat"|"split the cost"', "the decider": r'"role": "decider"',
    "a stated rule": r'"stated rule"', "a general rule": r'"general rule"', "bare fact": r'"bare fact"',
    "nothing held": r"field\(\)", "not worked out": r'"not worked out"', "not so in fact": r'instead="',
    "bears on": r'bears_on=\[\{', "meanwhile_faults": r"meanwhile_faults\(", "meanwhile_said": r"meanwhile_said\(",
    "find.facts with meanwhile": r"meanwhile=(\{|MEANWHILE)", "what stands in the readiness report": r'\["meanwhile"\]',
    "what stood in the ledger": r'(entry|entries\[[^]]*\])\["meanwhile"\]'}


def text_of(name):
    return (ROOT / name).read_text(encoding="utf-8")


class Programs(unittest.TestCase):

    def test_every_program_of_the_other_documents_prints_what_is_shown(self):
        done = {}
        for name, count in DOCUMENTS.items():
            ran = 0
            for lang, body, gap, following in blocks(text_of(name)):
                if lang != "python":
                    continue
                self.assertEqual("It prints:", gap.strip(), name)
                if body not in done:
                    with tempfile.TemporaryDirectory(prefix="hole-form-documents-") as tmp:
                        script = pathlib.Path(tmp) / "document_example.py"
                        script.write_text(body, encoding="utf-8")
                        done[body] = run([sys.executable, "-B", str(script)], PYTHONPATH=str(ROOT))
                code, out, err = done[body]
                with self.subTest(document=name, example=ran + 1):
                    self.assertEqual(0, code, err)
                    self.assertEqual(following, out)
                ran += 1
            self.assertEqual(count, ran, name)

    def test_each_program_with_a_page_prints_what_its_page_shows(self):
        for name in PAGES:
            page = text_of("examples/%s/README.md" % name)
            with self.subTest(example=name):
                at = [page.index("\n## %s\n" % h) for h in ("Problem", "Run", "Steps", "Limits")]
                self.assertEqual(sorted(at), at)
                self.assertIn("**Question:**", page[at[0]:at[1]])
                self.assertIn("**Answer:**", page[at[1]:at[2]])
                self.assertIn("python examples/%s/example.py\n" % name, page)
                shown = page.split("`example.py` prints:\n\n```\n", 1)[1].split("```\n", 1)[0]
                code, out, err = run([sys.executable, "-B", str(EXAMPLES / name / "example.py")])
                self.assertEqual(0, code, err)
                self.assertEqual(shown, out)

    def test_the_index_names_every_example(self):
        index = text_of("examples/README.md")
        folders = sorted(p.name for p in EXAMPLES.iterdir() if p.is_dir() and p.name != "__pycache__")
        self.assertEqual(sorted(PAGES + ("qa",)), folders)
        for name in folders:
            self.assertIn("](%s/README.md)" % name, index)
        for p in EXAMPLES.glob("*.py"):
            self.assertIn("](%s)" % p.name, index)
        for target in re.findall(r"\]\(([^)#]+)", index):
            self.assertTrue((EXAMPLES / target).exists(), target)

    def test_the_examples_of_the_docstrings_hold(self):
        for name in MODULES:
            with self.subTest(module=name):
                result = doctest.testmod(importlib.import_module("holeform." + name))
                self.assertEqual(0, result.failed)
                self.assertGreater(result.attempted, 2)


class Shown(unittest.TestCase):

    def test_each_addition_is_shown_in_every_document_and_in_an_example(self):
        def programs(*names):
            return "\n".join(b for n in names for lang, b, _, _ in blocks(text_of(n)) if lang in ("python", "json"))
        book = sorted("ebook/chapters/" + p.name for p in (ROOT / "ebook" / "chapters").glob("*.md"))
        shown = {"examples": "\n".join(p.read_text(encoding="utf-8") for p in EXAMPLES.rglob("*.py")),
                 "the book": programs(*book)}
        for n in ("README.md", "docs/quickstart.md", "docs/guide.md", "docs/use-cases.md", "docs/specification.md"):
            shown[n] = programs(n)
        for name, pattern in ADDITIONS.items():
            for where, code in shown.items():
                with self.subTest(addition=name, where=where):
                    self.assertRegex(code, pattern)

    def test_the_changelog_points_to_the_guide(self):
        log = text_of("CHANGELOG.md")
        for release, anchors in (("1.8", ("what-stands-meanwhile",)), ("1.7", ("time-in-a-hole", "making-a-choice"))):
            entry = log.split("## %s\n" % release, 1)[1].split("\n## ", 1)[0]
            for a in anchors:
                self.assertIn("](docs/guide.md#%s)" % a, entry)

    def test_help_shows_each_addition(self):
        code = []
        for name in MODULES:
            for t in doctest.DocTestFinder().find(importlib.import_module("holeform." + name)):
                code += [e.source for e in t.examples]
        code = "".join(code)
        # In a docstring of times the functions are called without the module's name.
        own = {"times." + f: r"\b%s\(" % f for f in ("standing", "good_until", "later", "compare", "parse")}
        own["nothing held"] = "ground=None"
        for name, pattern in ADDITIONS.items():
            with self.subTest(addition=name):
                self.assertRegex(code, own.get(name, pattern))

    def test_the_readme_opens_with_a_program_for_each_addition(self):
        readme = text_of("README.md")
        part = readme[readme.index("\n## New in 1.7 and 1.8\n"):readme.index("\n## Installation\n")]
        self.assertLess(readme.index("\n## New in 1.7 and 1.8\n"), readme.index("\n## Example\n"))
        self.assertEqual(3, len([1 for lang, _, _, _ in blocks(part) if lang == "python"]))
        self.assertEqual(3, part.count("*Limitation:*"))

    def test_each_example_has_its_question_and_its_answer(self):
        for name in list(DOCUMENTS) + ["README.md", "docs/quickstart.md"]:
            text = text_of(name)
            shown = re.findall(r"\*\*Question:\*\* [^\n]+\n\n```python\n.*?^```\n\nIt prints:\n\n```\n.*?^```\n\n"
                               r"\*\*Answer:\*\* ", text, re.S | re.M)
            other = 1 if name in ("README.md", "docs/quickstart.md") else 0      # the first example of each
            with self.subTest(document=name):
                self.assertEqual(len(re.findall(r"(?m)^```python$", text)) - other, len(shown))


class Installed(unittest.TestCase):

    def test_an_example_runs_from_another_folder(self):
        with tempfile.TemporaryDirectory(prefix="hole-form-documents-") as tmp:
            r = subprocess.run([sys.executable, "-B", str(EXAMPLES / "one_deposit" / "example.py")],
                               capture_output=True, cwd=tmp, env=support.python_env(), timeout=120)
        self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
