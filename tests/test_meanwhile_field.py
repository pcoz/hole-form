"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The field meanwhile is checked. Each malformed field is refused in its own sentence, the same on a hole of every kind
and from form.meanwhile_faults() alone. Each well-formed field validates on every kind, is unchanged by a second
finish(), and agrees with the schema file. The schema file refuses each malformed field that a schema can express.
"""
import json
import unittest

import jsonschema_check as jc
import meanwhileholes as M
import support
import timeholes as T
from holeform import form

SCHEMA = json.loads((support.ROOT / "holeform" / "schema" / "hole-1.schema.json").read_text(encoding="utf-8"))


class Refused(unittest.TestCase):

    def test_each_fault_has_its_sentence_the_same_on_every_kind_and_alone(self):
        names = [n for n, _, _, _ in M.malformed()]
        self.assertEqual(len(set(names)), len(names))
        for name, field, want, _ in M.malformed():
            with self.subTest(fault=name):
                self.assertEqual(want, form.meanwhile_faults(field, ["deposits"]))
                for kind in form.KINDS:
                    r = M.raw(kind)
                    r["meanwhile"] = field
                    self.assertEqual(want, M.refused(r), kind)

    def test_the_pieces_are_those_the_caller_names(self):
        f = M.field()
        self.assertEqual([], form.meanwhile_faults(f, ["deposits", "tenancies"]))
        self.assertEqual(1, len(form.meanwhile_faults(f, ["tenancies"])))
        self.assertEqual([], form.meanwhile_faults(M.bare(), []))

    def test_an_internal_string_is_refused(self):
        for f in (M.field(what_stands="mem#4 holds the deposit"), M.field(kept_by="slot:AB1C h0badc0de"),
                  M.field(bears_on=[{"what": "mem#7", "value": "2"}]), M.field(stated_in=[dict(M.S3, text="mem#9")]),
                  {"not worked out": "mem#4 gave nothing"}):
            for kind in form.KINDS:
                faults = M.refused(M.raw(kind, f), support.INTERNAL)
                self.assertEqual(1, len(faults), faults)
                self.assertIn("registered as internal", faults[0])
                self.assertIn("meanwhile", faults[0])


class WellFormed(unittest.TestCase):

    def test_each_example_validates_on_every_kind_and_is_unchanged_by_a_second_finish(self):
        examples = M.well_formed()
        self.assertEqual(5 * 4 * 2 * 2 + 4 + 2, len(examples))
        for kind in form.KINDS:
            for t in (None, T.time(T.wanted(until="2027-01-08"))):
                for name, f in examples:
                    with self.subTest(kind=kind, example=name):
                        h = M.hole(kind, f, t)
                        self.assertEqual(f, h["meanwhile"])
                        self.assertEqual([], form.validate(h, support.INTERNAL))
                        self.assertEqual(form.canonical(h), form.canonical(form.finish(h)))
                        self.assertEqual([], form.meanwhile_faults(f, ["deposits"]))

    def test_the_package_supplies_none(self):
        for kind in form.KINDS:
            self.assertNotIn("meanwhile", M.hole(kind))


class Schema(unittest.TestCase):

    def test_the_schema_accepts_each_well_formed_example(self):
        for kind in form.KINDS:
            for name, f in M.well_formed():
                with self.subTest(kind=kind, example=name):
                    self.assertEqual([], jc.instance_faults(M.hole(kind, f), SCHEMA))

    def test_the_schema_refuses_each_malformed_example_it_can_see(self):
        good = M.hole()
        n = 0
        for name, f, _, seen in M.malformed():
            with self.subTest(fault=name):
                faults = jc.instance_faults(dict(good, meanwhile=f), SCHEMA)
                if seen:
                    self.assertTrue(faults)
                    n += 1
                else:
                    self.assertEqual([], faults)
        self.assertGreater(n, 35)


if __name__ == "__main__":
    unittest.main()
