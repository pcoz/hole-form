"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The example of checking a program written by somebody else, in examples/qa/. Its program runs and prints what its
guide shows, character for character. Its three files import the package by name and do not change the import path,
so that they run against the published package as they stand. Every case that the write-up form quotes gives the
status and reason quoted for it.
"""
import json
import re
import subprocess
import sys
import unittest

import support

QA = support.ROOT / "examples" / "qa"
GUIDE = QA / "README.md"
FORM = QA / "findings-template.md"
FENCE = re.compile(r"^```(\w*)\n(.*?)^```\n", re.S | re.M)


class QaExample(unittest.TestCase):

    def test_the_program_prints_what_its_guide_shows(self):
        text = GUIDE.read_text(encoding="utf-8")
        marker = "`qa_checks.py` prints:\n\n"
        m = FENCE.match(text, text.index(marker) + len(marker))
        self.assertIsNotNone(m)
        r = subprocess.run([sys.executable, "-B", "qa_checks.py"], capture_output=True, cwd=str(QA), timeout=300,
                           env=support.python_env(PYTHONPATH=str(support.ROOT)))
        self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))
        self.assertEqual(m.group(2), r.stdout.decode("utf-8").replace("\r\n", "\n"))

    def test_the_files_import_the_package_by_name(self):
        for name in ("screener.py", "adapter.py", "qa_checks.py"):
            source = (QA / name).read_text(encoding="utf-8")
            with self.subTest(file=name):
                self.assertNotIn("sys.path", source)
                self.assertNotIn("pathlib", source)
        self.assertIn("from holeform import", (QA / "qa_checks.py").read_text(encoding="utf-8"))
        self.assertNotIn("holeform", (QA / "screener.py").read_text(encoding="utf-8").split('"""')[2])

    def test_the_guide_names_every_file_of_the_folder(self):
        text = GUIDE.read_text(encoding="utf-8")
        for p in sorted(QA.iterdir()):
            if p.is_file():
                with self.subTest(file=p.name):
                    self.assertIn("`%s`" % p.name, text)

    def test_each_case_quoted_in_the_form_gives_the_reply_quoted(self):
        text = FORM.read_text(encoding="utf-8")
        quoted = re.findall(r"^\[? ?((?:\w+=[^,\n]+, )*\w+=[^,\n]+)\n\s+-> (\w+): (.+?)\]?$", text, re.M)
        self.assertGreaterEqual(len(quoted), 4)
        # The adapter is run in a process of its own, from its folder, as a reader of the guide would run it.
        script = ("import json, sys, adapter\n"
                  "by_field = {field: name for name, (field, _) in adapter.FIELDS.items()}\n"
                  "for case in json.load(sys.stdin):\n"
                  "    known = {by_field[k]: v for k, v in (item.split('=') for item in case.split(', '))}\n"
                  "    print(json.dumps(adapter.call(known)))\n")
        r = subprocess.run([sys.executable, "-B", "-c", script], input=json.dumps([q[0] for q in quoted]).encode(),
                           capture_output=True, cwd=str(QA), timeout=120,
                           env=support.python_env(PYTHONPATH=str(support.ROOT)))
        self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))
        replies = [json.loads(line) for line in r.stdout.decode("utf-8").splitlines()]
        self.assertEqual(len(quoted), len(replies))
        for (case, status, reason), reply in zip(quoted, replies):
            with self.subTest(case=case):
                self.assertEqual([status, reason], reply)

if __name__ == "__main__":
    unittest.main()
