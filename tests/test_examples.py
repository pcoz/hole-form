"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Examples and documents. Each program in examples/ runs and prints what docs/guide.md shows for it, and so does every
example of the guide and the example of README.md. README.md states that a hole found by calling a function is as
reliable as that function. CHANGELOG.md has a heading for the release of the package, and pyproject.toml gives the
same version.

The test reads each document and finds three kinds of pasted output: a Python block followed by its output, a block
of command lines followed by their output, and the line "`examples/NAME.py` prints:" followed by that program's
output. It runs each in its own process from the root of the repository and compares what is printed, character for
character. It also checks that examples/delivery-holes.json holds the hole set that the guide's first find.facts
example builds, and that no document names a folder on a particular machine.
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

import support
from holeform import RELEASE, form

README = support.ROOT / "README.md"
GUIDE = support.ROOT / "docs" / "guide.md"
QUICKSTART = support.ROOT / "docs" / "quickstart.md"
CHANGELOG = support.ROOT / "CHANGELOG.md"
PYPROJECT = support.ROOT / "pyproject.toml"
FENCE = re.compile(r"^```(\w*)\n(.*?)^```\n", re.S | re.M)


def blocks(text):
    """(language, body, the text between this block and the next, the next block's body) for each fenced block."""
    found = list(FENCE.finditer(text))
    out = []
    for i, m in enumerate(found):
        gap = text[m.end():found[i + 1].start()] if i + 1 < len(found) else ""
        out.append((m.group(1), m.group(2), gap, found[i + 1].group(2) if i + 1 < len(found) else None))
    return out


def run(args, **kw):
    r = subprocess.run(args, capture_output=True, cwd=str(support.ROOT), env=support.python_env(**kw), timeout=300)
    return r.returncode, r.stdout.decode("utf-8").replace("\r\n", "\n"), r.stderr.decode("utf-8", "replace")


class Examples(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.readme = README.read_text(encoding="utf-8")
        cls.guide = GUIDE.read_text(encoding="utf-8")

    def run_python_blocks(self, text):
        """Run each Python block followed by its output, and compare. Returns the number run."""
        ran = 0
        for lang, body, gap, following in blocks(text):
            if lang != "python" or following is None or gap.strip() not in ("", "It prints:"):
                continue
            with tempfile.TemporaryDirectory(prefix="hole-form-examples-") as tmp:
                script = pathlib.Path(tmp) / "document_example.py"
                script.write_text(body, encoding="utf-8")
                code, out, err = run([sys.executable, "-B", str(script)], PYTHONPATH=str(support.ROOT))
            with self.subTest(example=body.splitlines()[0]):
                self.assertEqual(0, code, err)
                self.assertEqual(following, out)
            ran += 1
        return ran

    def test_every_python_example_prints_what_the_guide_shows(self):
        self.assertGreaterEqual(self.run_python_blocks(self.guide), 5)

    def test_the_readme_example_prints_what_the_readme_shows(self):
        self.assertEqual(1, self.run_python_blocks(self.readme))

    def test_the_quickstart_prints_what_it_shows(self):
        self.assertEqual(1, self.run_python_blocks(QUICKSTART.read_text(encoding="utf-8")))

    def test_each_example_program_prints_its_page(self):
        names = re.findall(r"^`examples/(\w+)\.py` prints:$", self.guide, re.M)
        self.assertEqual(["intake", "proposed_function", "rule_conflicts", "boundaries", "order_in_time",
                          "deposit_meanwhile"], names)
        on_disk = sorted(p.stem for p in (support.ROOT / "examples").glob("*.py"))
        self.assertEqual(sorted(names), on_disk)
        for name in names:
            marker = "`examples/%s.py` prints:\n\n" % name
            start = self.guide.index(marker) + len(marker)
            m = FENCE.match(self.guide, start)
            self.assertIsNotNone(m, name)
            code, out, err = run([sys.executable, "-B", str(support.ROOT / "examples" / ("%s.py" % name))])
            with self.subTest(program=name):
                self.assertEqual(0, code, err)
                self.assertEqual(m.group(2), out)

    def test_the_command_lines_print_what_the_guide_shows(self):
        ran = 0
        for lang, body, gap, following in blocks(self.guide):
            lines = body.strip().splitlines()
            if lang or not lines or not all(x.startswith("python -m holeform ") for x in lines):
                continue
            self.assertEqual("They print:", gap.strip())
            out = ""
            for line in lines:
                code, got, err = run([sys.executable, "-B", "-m", "holeform"] + line.split()[3:])
                self.assertEqual(0, code, err)
                out += got
            self.assertEqual(following, out)
            ran += 1
        self.assertEqual(1, ran)

    def test_the_example_data_file_is_the_finder_example_s_hole_set(self):
        body = next(b for lang, b, _, _ in blocks(self.guide) if lang == "python" and "find.facts(charge" in b)
        # The block is run from a file, as the guide says, because the piece's fingerprint reads the source of the
        # decision function where it can be read. One line is added that prints the hole set's canonical bytes.
        with tempfile.TemporaryDirectory(prefix="hole-form-examples-") as tmp:
            script = pathlib.Path(tmp) / "document_example.py"
            script.write_text(body + "\nprint(form_.canonical(holes).decode('utf-8'))\n"
                              .replace("form_", "__import__('holeform.form').form"), encoding="utf-8")
            code, out, err = run([sys.executable, "-B", str(script)], PYTHONPATH=str(support.ROOT))
        self.assertEqual(0, code, err)
        built = form.parse(out.rstrip("\n").splitlines()[-1])
        saved = form.parse((support.ROOT / "examples" / "delivery-holes.json").read_bytes())
        self.assertEqual(built, saved)
        self.assertEqual([], form.validate(saved))

    def test_the_readme_says_what_a_found_hole_rests_on(self):
        flat = " ".join(self.readme.split())
        self.assertIn("A hole found by calling a function is as reliable as that function.", flat)
        self.assertIn("The library does not apply rules or answer questions itself.", flat)
        self.assertIn("investigates which missing inputs can affect its answers and identifies the cases in which the "
                      "function cannot reach a decision", flat)

    def test_the_guide_has_its_sections(self):
        for section in ("## Threshold cases\n", "## Wrapper\n", "## Command line\n", "## Example programs\n"):
            self.assertIn(section, self.guide)

    def test_the_changelog_and_the_package_definition_name_the_release(self):
        version = RELEASE[len("hole-form-"):]
        self.assertEqual("hole-form-" + version, RELEASE)
        self.assertRegex(CHANGELOG.read_text(encoding="utf-8"), r"(?m)^## %s$" % re.escape(version))
        said = re.search(r'(?m)^version = "([^"]+)"$', PYPROJECT.read_text(encoding="utf-8"))
        self.assertIsNotNone(said)
        self.assertEqual(version, said.group(1))

    def test_no_document_names_a_machine_s_folder(self):
        for p in [README, CHANGELOG] + sorted((support.ROOT / "docs").glob("*.md")) \
                + sorted((support.ROOT / "ebook").rglob("*.md")) \
                + sorted(q for q in (support.ROOT / "examples").rglob("*")
                         if q.is_file() and "__pycache__" not in q.parts):
            text = p.read_text(encoding="utf-8")
            with self.subTest(file=p.name):
                self.assertIsNone(re.search(r"[A-Za-z]:\\|/c/|\\temp|Users[\\/]", text))
        self.assertTrue(os.path.isdir(support.ROOT / "examples"))


if __name__ == "__main__":
    unittest.main()
