"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Identity: the key changes when any identity field changes and does not change when blocks, said or position changes,
over generated holes. The package's key is also held against the builder's own key, worked out apart.
"""
import copy
import unittest

import builder
import support
from holeform import form


def _mutations(h, rnd):
    """For each identity field of the hole's kind, one or more changes that alter it (specification 1.7)."""
    out = []

    def m(label, fn):
        g = copy.deepcopy(h)
        fn(g)
        out.append((label, g))

    m("form", lambda g: g.__setitem__("form", "hole/2"))
    m("kind", lambda g: g.__setitem__("kind", "missing fact" if g["kind"] != "missing fact" else "missing rule"))
    m("in fingerprint", lambda g: g["in"][0].__setitem__("fingerprint", "sha256:" + "e" * 64))
    m("in version", lambda g: g["in"][0].__setitem__("version", "changed"))
    m("in piece added", lambda g: g["in"].append({"piece": "extra", "version": None, "fingerprint": "sha256:" + "d" * 64}))
    m("case", lambda g: g.__setitem__("case", None if g["case"] else {"name": "x", "fingerprint": "sha256:" + "c" * 64}))
    k = h["kind"]
    if k == "missing fact":
        m("thing", lambda g: g.__setitem__("thing", g["thing"] + " again"))
    elif k == "missing computation":
        m("thing", lambda g: g.__setitem__("thing", g["thing"] + " again"))
        m("grade", lambda g: g.__setitem__("grade", 3 if g["grade"] != 3 else 2))
        m("definition", lambda g: g.__setitem__("definition", {"words": "other words", "source": None}))
    elif k == "missing rule":
        m("target", lambda g: g.__setitem__("target", g["target"] + " again"))
        m("unsettled", lambda g: g.__setitem__("unsettled", [{"thing": "the other thing", "value": "so"}]))
        m("choice", lambda g: g.__setitem__("choice", {"readings": [{"value": "v", "text": "t.", "cites": []}]}
                                                      if g["choice"] is None else None))
    else:
        m("member text", lambda g: g["members"][0].__setitem__("text", g["members"][0]["text"] + " Again."))
        m("member what", lambda g: g["members"][0].__setitem__("what", "supposition"
                                                                if g["members"][0]["what"] != "supposition" else "report"))
        m("member number", lambda g: g["members"][-1].__setitem__("number", 999))
        m("member removed", lambda g: g["members"].pop())
    return out


def _non_identity(h):
    out = []
    for label, fn in (
            ("blocks", lambda g: g["blocks"].append({"question": "Another question?", "stands": "open"})),
            ("blocks emptied", lambda g: g.__setitem__("blocks", [])),
            ("said", lambda g: g.__setitem__("said", {"owner": "Other words.", "holder of the case": "x.",
                                                      "developer": "y."})),
            ("position", lambda g: g.__setitem__("position", [99, "zz"])),
            ("position emptied", lambda g: g.__setitem__("position", []))):
        g = copy.deepcopy(h)
        fn(g)
        out.append((label, g))
    if h["kind"] == "clash":
        g = copy.deepcopy(h)
        g["members"].reverse()
        out.append(("members reordered", g))
        g = copy.deepcopy(h)
        g["members"][0]["owner"] = "Someone Else"
        out.append(("member owner", g))
    return out


class Identity(unittest.TestCase):

    def test_key_moves_with_identity_fields_only(self):
        b = builder.Builder(303)
        holes = [form.finish(h) for h in b.holes(400, builder.QUESTIONS)]
        holes += [form.finish(support.raw_hole(n)) for n in support.HOLE_FILES]
        changed = unchanged = 0
        for h in holes:
            k = form.key_of(h)
            self.assertEqual(h["key"], k)
            self.assertEqual(builder.key(h), k)
            for label, g in _mutations(h, b.rnd):
                with self.subTest(kind=h["kind"], change=label):
                    self.assertNotEqual(k, form.key_of(g))
                    changed += 1
            for label, g in _non_identity(h):
                with self.subTest(kind=h["kind"], change=label):
                    self.assertEqual(k, form.key_of(g))
                    unchanged += 1
        self.assertGreater(changed, 2000)
        self.assertGreater(unchanged, 2000)

    def test_every_kind_was_generated(self):
        kinds = {h["kind"] for h in builder.Builder(303).holes(400, builder.QUESTIONS)}
        self.assertEqual(set(builder.KIND_ORDER), kinds)


if __name__ == "__main__":
    unittest.main()
