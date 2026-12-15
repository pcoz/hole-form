"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The command line. Each command exits 0 on good input and non-zero on bad input with a sentence naming the
fault. Its output equals the library's own for the same input.

The commands are run as python -m holeform in a separate process, from the root of the repository, on files written
to a temporary folder.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import support
from holeform import fill, form, record, views


def _ledger_with_one_filling(path, hole, before, after):
    class Engine:
        def describe(self):
            return {"name": "stand-in", "version": "1", "internal_patterns": [], "statement_form": "a sentence"}

        def check_value(self, hole, value):
            return {"closes": True, "clash": None}
    ledger = record.Ledger(str(path))
    fill.Desk(Engine(), ledger).offer(
        {"form": "proposal/1", "for": hole["key"], "returns": "value",
         "content": {"value": "damaged", "source": "the check-out sheet"},
         "by": {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None}, "cost": None},
        hole, {hole["key"]}, "2026-12-14T10:00:00Z", before=before, after=after)
    return ledger


class CommandLine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="hole-form-command-line-"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def write(self, name, obj):
        p = self.tmp / name
        p.write_text(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        return str(p)

    def run_cli(self, *args):
        r = subprocess.run([sys.executable, "-B", "-m", "holeform"] + list(args), capture_output=True,
                           cwd=str(support.ROOT), env=support.python_env(), timeout=60)
        return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")

    def assertRefused(self, code, err, *words):
        self.assertNotEqual(0, code)
        self.assertTrue(err.strip(), "no sentence was printed")
        for line in err.strip().splitlines():
            self.assertTrue(line.strip().endswith((".", ":")), line)
        for w in words:
            self.assertIn(w, err)

    def test_validate_accepts_each_good_object(self):
        hole = form.finish(support.raw_hole("fact-kitchen-condition.json"))
        hole_set = support.build_set("set-flat-four.json", form)
        notice = support.raw_limit("limit-steps.json")
        for name, obj, said in (("hole.json", hole, "The file holds a valid hole."),
                                ("set.json", hole_set, "The file holds a valid hole set."),
                                ("limit.json", notice, "The file holds a valid limit notice."),
                                ("raw.json", support.raw_hole("fact-kitchen-condition.json"),
                                 "The file holds a hole as an engine gives it, before its key and sentences are "
                                 "added. It is well formed.")):
            with self.subTest(file=name):
                code, out, err = self.run_cli("validate", self.write(name, obj))
                self.assertEqual(0, code, err)
                self.assertEqual(said + "\n", out)

    def test_validate_names_each_fault_as_the_library_does(self):
        hole = form.finish(support.raw_hole("fact-kitchen-condition.json"))
        bad = dict(hole, for_whom="owner")
        code, out, err = self.run_cli("validate", self.write("bad.json", bad))
        self.assertRefused(code, err)
        self.assertEqual(form.validate(bad), err.strip().splitlines()[1:])
        for name in support.MALFORMED_FILES:
            raw = support.malformed(name)["hole"]
            with self.subTest(file=name):
                code, out, err = self.run_cli("validate", self.write(name, form.canonical(raw).decode("utf-8")
                                                                      if "float" not in name else
                                                                      json.dumps(raw)))
                self.assertRefused(code, err)

    def test_validate_refuses_a_file_that_is_absent_or_not_json(self):
        code, out, err = self.run_cli("validate", str(self.tmp / "absent.json"))
        self.assertRefused(code, err, "absent.json", "cannot be read")
        code, out, err = self.run_cli("validate", self.write("text.json", "this is not JSON"))
        self.assertRefused(code, err, "does not hold JSON")
        code, out, err = self.run_cli("validate", self.write("float.json", '{"form": "limit/1", "x": 1.5}'))
        self.assertRefused(code, err, "float")

    def test_interface_prints_the_library_s_interface(self):
        s = support.build_set("set-over-questions.json", form)
        code, out, err = self.run_cli("interface", self.write("over.json", s))
        self.assertEqual(0, code, err)
        self.assertEqual(views.interface_text(s), out)
        code, out, err = self.run_cli("interface", self.write("flat.json", support.build_set("set-flat-four.json",
                                                                                           form)))
        self.assertRefused(code, err, "no case")
        code, out, err = self.run_cli("interface", self.write("hole-only.json",
                                                              form.finish(support.raw_hole("fact-unpaid-rent.json"))))
        self.assertRefused(code, err, "hole set")

    def test_readiness_prints_the_library_s_report_with_and_without_a_ledger(self):
        s = support.build_set("set-flat-four.json", form)
        code, out, err = self.run_cli("readiness", self.write("flat.json", s))
        self.assertEqual(0, code, err)
        self.assertEqual(views.readiness_text(s), out)
        hole = form.finish(support.raw_hole("fact-kitchen-condition.json"))
        after = form.make_set(of={"questions": [b["question"] for b in hole["blocks"]]}, holes=[], ways=[],
                              limits=[], not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
        before = form.make_set(of=after["of"], holes=[hole],
                               ways=[{"question": b["question"], "ways": [[hole["key"]]], "complete": True}
                                     for b in hole["blocks"]],
                               limits=[], not_mapped=[], complete=True, engine={"name": "stand-in", "version": "1"})
        path = self.tmp / "ledger.jsonl"
        ledger = _ledger_with_one_filling(path, hole, before, after)
        code, out, err = self.run_cli("readiness", self.write("after.json", after), str(path))
        self.assertEqual(0, code, err)
        self.assertEqual(views.readiness_text(after, ledger), out)
        self.assertIn("closed 1 hole", out)
        code, out, err = self.run_cli("readiness", self.write("after2.json", after), str(self.tmp / "none.jsonl"))
        self.assertRefused(code, err, "none.jsonl", "ledger")

    def test_a_command_used_wrongly_is_refused_with_its_usage(self):
        for args in ((), ("check",), ("validate",), ("validate", "a", "b"), ("readiness",),
                     ("readiness", "a", "b", "c")):
            with self.subTest(args=args):
                code, out, err = self.run_cli(*args)
                self.assertRefused(code, err, "Usage")


if __name__ == "__main__":
    unittest.main()
