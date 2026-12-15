"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The schema file (specification 7.2): schema/hole-1.schema.json is the schema form.py makes from its field tables, byte
for byte; it is a Draft 2020-12 schema; its fields per kind are form.py's; every hand fixture validates against it, and
the planted malformed holes it can see (a missing field, a float, an unknown kind, an empty reason) fail against it.
The rule that a hole may not cite a limit is form.validate()'s alone.
"""
import json
import unittest

import jsonschema_check as jc
import support
from holeform import form

SCHEMA_FILE = support.ROOT / "holeform" / "schema" / "hole-1.schema.json"


class SchemaFile(unittest.TestCase):

    def setUp(self):
        self.schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))

    def test_the_schema_file_is_what_form_py_makes(self):
        self.assertEqual(form.schema_bytes(), SCHEMA_FILE.read_bytes())

    def test_the_schema_file_is_a_draft_2020_12_schema(self):
        self.assertEqual([], jc.meta_faults(self.schema))

    def test_the_fields_of_each_kind_are_form_py_s(self):
        for kind in form.KINDS:
            d = self.schema["$defs"]["hole-" + kind.replace(" ", "-")]
            want = list(form.COMMON + form.KIND_FIELDS[kind] + form.COMPUTED)
            self.assertEqual(sorted(want + list(form.OPTIONAL_FIELDS.get(kind, ()))), sorted(d["properties"]))
            self.assertEqual(want, d["required"])
            self.assertFalse(d["additionalProperties"])
        self.assertEqual(list(form.LIMIT_FIELDS), self.schema["$defs"]["limit"]["required"])
        self.assertEqual(list(form.SET_FIELDS), self.schema["$defs"]["hole-set"]["required"])

    def test_every_fixture_validates_against_the_schema_file(self):
        for name in support.HOLE_FILES:
            with self.subTest(fixture=name):
                self.assertEqual([], jc.instance_faults(form.finish(support.raw_hole(name)), self.schema))
        for name in support.LIMIT_FILES:
            self.assertEqual([], jc.instance_faults(support.raw_limit(name), self.schema))
        for name in support.SET_FILES:
            self.assertEqual([], jc.instance_faults(support.build_set(name, form), self.schema))

    def test_the_malformed_holes_the_schema_can_see_fail_against_it(self):
        good = form.finish(support.raw_hole("fact-written-notice.json"))
        for name in support.MALFORMED_FILES:
            plant = support.malformed(name)
            hole = dict(plant["hole"], key=good["key"], said=good["said"])
            faults = jc.instance_faults(hole, self.schema)
            with self.subTest(fixture=name):
                if plant["fault"] in ("takes", "float", "kind", "reason"):
                    self.assertTrue(faults, name)


if __name__ == "__main__":
    unittest.main()
