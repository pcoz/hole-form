"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The interface: its table, schema and tools hold the same facts in the same order; the schema validates as Draft
2020-12 by a check written in the tests; property names are unique.
"""
import copy
import unittest

import builder
import jsonschema_check as jc
import support
from holeform import LIMITS, form, views

ENGINE = {"name": "stand-in", "version": "1"}


def _sets():
    out = [support.build_set("set-over-questions.json", form)]
    for seed in range(8):
        qs = builder.QUESTIONS[:5]
        holes = [form.finish(h) for h in builder.Builder(1000 + seed).holes(25, qs, case=None)]
        out.append(form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                                 not_mapped=[], complete=True, engine=ENGINE))
    return out


def _expected_facts(s):
    """The facts worked out apart: each missing fact's thing, and each input of a grade 1 or 2 computation, in the
    order of the holes, once each."""
    out = []
    for h in s["holes"]:
        if h["kind"] == "missing fact":
            things = [h["thing"]]
        elif h["kind"] == "missing computation" and h["grade"] in (1, 2) and isinstance(h["inputs"], list):
            things = [x["thing"] for x in h["inputs"]]
        else:
            things = []
        for t in things:
            if t not in out:
                out.append(t)
    return out


class Interface(unittest.TestCase):

    def test_table_schema_and_tools_hold_the_same_facts_in_the_same_order(self):
        facts_seen = 0
        for s in _sets():
            v = views.interface(s)
            table = [r["fact"] for r in v["table"]]
            order = v["schema"]["x-order"]
            schema = [v["schema"]["properties"][n]["title"] for n in order]
            tools = [t["inputSchema"]["properties"][t["name"]]["title"] for t in v["tools"]]
            self.assertEqual(_expected_facts(s), table)
            self.assertEqual(table, schema)
            self.assertEqual(table, tools)
            self.assertEqual(order, [t["name"] for t in v["tools"]])
            self.assertEqual(sorted(order), sorted(v["schema"]["properties"]))
            self.assertEqual(list(order), list(v["schema"]["x-needed-for"]))
            for row, name, tool in zip(v["table"], order, v["tools"]):
                prop = v["schema"]["properties"][name]
                self.assertEqual(prop, tool["inputSchema"]["properties"][name])
                self.assertEqual(row["for the questions"], v["schema"]["x-needed-for"][name])
            self.assertNotIn("required", v["schema"])
            facts_seen += len(table)
        self.assertGreater(facts_seen, 50)

    def test_the_schema_and_each_tool_validate_as_draft_2020_12(self):
        for s in _sets():
            v = views.interface(s)
            self.assertEqual([], jc.meta_faults(v["schema"]))
            for t in v["tools"]:
                sub = dict(t["inputSchema"], **{"$schema": jc.DIALECT})
                self.assertEqual([], jc.meta_faults(sub))
            # An instance giving one admissible value for each fact validates; a stray property does not.
            inst = {}
            for name in v["schema"]["x-order"]:
                p = v["schema"]["properties"][name]
                inst[name] = p["enum"][0] if "enum" in p else "1,250"
            self.assertEqual([], jc.instance_faults(inst, v["schema"]))
            self.assertEqual([], jc.instance_faults({}, v["schema"]))
            self.assertTrue(jc.instance_faults(dict(inst, stray="x"), v["schema"]))
            enums = [n for n in v["schema"]["x-order"] if "enum" in v["schema"]["properties"][n]]
            if enums:
                self.assertTrue(jc.instance_faults({enums[0]: "not a listed value"}, v["schema"]))

    def test_the_checker_refuses_a_schema_that_is_not_draft_2020_12(self):
        v = views.interface(_sets()[0])
        for bad in ({"type": "objekt"}, {"required": "all"}, {"properties": {"a": 3}}, {"$ref": "#/$defs/no where"},
                    {"enum": []}, {"requird": ["a"]}, {"minLength": -1}):
            s = copy.deepcopy(v["schema"])
            s.update(bad)
            self.assertTrue(jc.meta_faults(s), bad)

    def test_property_names_are_unique_with_a_numeral_on_collision(self):
        raw = support.raw_hole("fact-unpaid-rent.json")
        holes = []
        for i, thing in enumerate(["the rent's due", "the rent s due", "The Rent: Due!", "the rent s due 2"]):
            h = copy.deepcopy(raw)
            h["thing"] = thing
            h["about"] = [thing]
            h["position"] = [i]
            holes.append(form.finish(h))
        q = raw["blocks"][0]["question"]
        s = form.make_set(of={"questions": [q]}, holes=holes, ways=[{"question": q, "ways": [[h["key"]] for h in holes],
                                                                      "complete": True}],
                          limits=[], not_mapped=[], complete=True, engine=ENGINE)
        v = views.interface(s)
        self.assertEqual(["the_rent_s_due", "the_rent_s_due_2", "the_rent_due", "the_rent_s_due_2_2"],
                         v["schema"]["x-order"])
        self.assertEqual(4, len(set(v["schema"]["x-order"])))

    def test_the_interface_is_made_only_from_a_set_with_no_case(self):
        with self.assertRaises(views.ViewError):
            views.interface(support.build_set("set-flat-four.json", form))

    def test_the_interface_carries_the_two_limits(self):
        v = views.interface(_sets()[0])
        for limit in LIMITS:
            self.assertIn(limit, v["limits"])
            self.assertIn(limit, v["schema"]["description"])
            self.assertIn(limit, views.interface_text(_sets()[0]))


if __name__ == "__main__":
    unittest.main()
