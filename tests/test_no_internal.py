"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

No internal identifiers: no sentence in said and no view's output contains a key, a position or a string matching a
registered internal pattern, over the fixtures and over generated holes with planted identifiers.

Planted identifiers are put where the form allows a program's identifier and no phrase: in position. Each planted
element matches one of the stand-in engine's registered internal patterns.
"""
import json
import re
import unittest

import builder
import support
from holeform import form, views

ENGINE = {"name": "stand-in", "version": "1"}


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


class NoInternal(unittest.TestCase):

    def assertClean(self, text, holes, where):
        for h in holes:
            hexpart = h["key"].split(":", 1)[1]
            self.assertNotIn(h["key"], text, where)
            self.assertNotIn(hexpart[:12], text, where)
            # A position element that is also part of the hole's own phrases cannot be told apart in the text
            # (a fixture's position "rent" and its phrase "the unpaid rent"); that the sentences never read the
            # position at all is shown by test_sentences_do_not_move_with_position.
            phrases = " | ".join(_strings({k: v for k, v in h.items() if k not in ("key", "said", "position")}))
            for e in h["position"]:
                if isinstance(e, str) and len(e) > 2 and e not in phrases:
                    self.assertNotIn(e, text, where)
            self.assertNotIn(json.dumps(h["position"]), text, where)
        for p in support.INTERNAL:
            self.assertIsNone(re.search(p, text), "%s matches %s" % (where, p))

    def _sets(self):
        out = []
        for seed in range(6):
            b = builder.Builder(500 + seed, internal_positions=True)
            qs = builder.QUESTIONS[:5]
            holes = [form.finish(h, internal=support.INTERNAL) for h in b.holes(30, qs, case=None)]
            out.append(form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs),
                                     limits=[], not_mapped=[], complete=True, engine=ENGINE,
                                     internal=support.INTERNAL))
        out.append(support.build_set("set-over-questions.json", form))
        return out

    def test_said_holds_no_key_position_or_internal_string(self):
        holes = [form.finish(support.raw_hole(n), internal=support.INTERNAL) for n in support.HOLE_FILES]
        b = builder.Builder(505, internal_positions=True)
        holes += [form.finish(h, internal=support.INTERNAL) for h in b.holes(500, builder.QUESTIONS)]
        planted = sum(1 for h in holes for e in h["position"] if isinstance(e, str))
        self.assertGreaterEqual(planted, 500)
        for h in holes:
            for who, sentence in h["said"].items():
                self.assertClean(sentence, [h], "said to %s" % who)
            for c in h.get("checks", []) if isinstance(h.get("checks"), list) else []:
                self.assertClean(c["said"], [h], "a check's sentence")

    def test_sentences_do_not_move_with_position(self):
        holes = [form.finish(support.raw_hole(n)) for n in support.HOLE_FILES]
        holes += [form.finish(h) for h in builder.Builder(506).holes(300, builder.QUESTIONS)]
        for h in holes:
            moved = dict(h, position=["h0badc0de", 7, "mem#77"])
            self.assertEqual(h["said"], form.finish(moved, internal=support.INTERNAL)["said"])

    def test_views_hold_no_key_position_or_internal_string(self):
        n = 0
        for s in self._sets():
            for out in (views.interface(s), views.readiness(s)):
                text = "\n".join(_strings(out))
                self.assertClean(text, s["holes"], "a view")
                n += 1
            for text in (views.interface_text(s), views.readiness_text(s)):
                self.assertClean(text, s["holes"], "a printed view")
                n += 1
        fs = support.build_set("set-flat-four.json", form)
        self.assertClean(views.readiness_text(fs), fs["holes"], "the readiness of a set with a case")
        self.assertGreaterEqual(n, 28)


if __name__ == "__main__":
    unittest.main()
