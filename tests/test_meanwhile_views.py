"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Views with what stands meanwhile. The readiness report of a set with one hole of each shape, one whose case shows
otherwise and one without the field counts them, and lists them with those that the case shows otherwise first, then
nothing held, bare fact, general rule, stated rule and not worked out. The next filling is the one of the same set
without the field, and the host interface is unchanged. A set with no field gives the report it gave. find.facts() with
meanwhile given puts it on that fact's hole and on no other, and no key moves.
"""
import copy
import unittest

import meanwhileholes as M
import support
import test_time_views as V
import timeholes as T
from holeform import find, form, views

THINGS = [
    ("the keys were handed back", M.field()),
    ("the meter was read", M.NOT_WORKED_OUT),
    ("the garden was tidied", M.field(ground="general rule", stated_in=[M.S5], in_fact="not known")),
    ("the flat was left clean", M.bare()),
    ("the lock was changed", None),
    ("the bins were emptied", M.nothing()),
    ("the rent was paid", M.field(in_fact="not so", instead=M.INSTEAD)),
    ("the lamp was mended", M.bare(kept_by=None)),
]


def the_set(with_field=True, case=True):
    holes = []
    for i, (thing, f) in enumerate(THINGS):
        r = M.raw(meanwhile=f if with_field else None)
        r["thing"], r["about"], r["position"] = thing, [thing], [i]
        if not case:
            r["case"] = None
        holes.append(form.finish(r))
    return V.make(holes)


class Readiness(unittest.TestCase):

    def test_the_counts_and_the_order(self):
        r = views.readiness(the_set())
        self.assertEqual({"stated rule": 2, "general rule": 1, "bare fact": 2, "nothing held": 1, "not worked out": 1,
                          "not so in fact": 1}, r["counts"]["meanwhile"])
        self.assertEqual(["the rent was paid", "the bins were emptied", "the flat was left clean",
                          "the lamp was mended", "the garden was tidied", "the keys were handed back",
                          "the meter was read"], [x["hole"].split('"')[1] for x in r["meanwhile"]])
        self.assertEqual({"hole": 'the seventh of eight, missing fact: "the rent was paid"',
                          "to": "holder of the case", "what_stands": M.STANDS, "kept_by": "the agent",
                          "ground": "stated rule", "in_fact": "not so"}, r["meanwhile"][0])
        self.assertEqual([None, None, None, "not known"],
                         [r["meanwhile"][1][k] for k in ("what_stands", "kept_by", "ground", "in_fact")])
        self.assertEqual([None] * 4,
                         [r["meanwhile"][-1][k] for k in ("what_stands", "kept_by", "ground", "in_fact")])

    def test_the_order_does_not_come_from_the_order_of_the_set(self):
        global THINGS
        kept, want = THINGS, None
        try:
            for turn in range(len(kept)):
                THINGS = kept[turn:] + kept[:turn]
                got = [(x["ground"], x["in_fact"]) for x in views.readiness(the_set())["meanwhile"]]
                want = want or got
                self.assertEqual(want, got)
        finally:
            THINGS = kept

    def test_the_text(self):
        text = views.readiness_text(the_set())
        self.assertIn("What stands meanwhile: stated rule 2; general rule 1; bare fact 2; nothing held 1; not worked "
                      "out 1; not so in fact 1.\n", text)
        self.assertIn(
            "\nWhat stands while each is open:\n"
            '- the seventh of eight, missing fact: "the rent was paid", from the holder of the case: the agent holds '
            "the deposit; to be kept so by the agent; stated rule; not so in fact.\n"
            '- the sixth of eight, missing fact: "the bins were emptied", from the holder of the case: nothing held '
            "says what stands.\n"
            '- the fourth of eight, missing fact: "the flat was left clean", from the holder of the case: the agent '
            "holds the deposit; kept so by the agent; bare fact.\n"
            '- the eighth of eight, missing fact: "the lamp was mended", from the holder of the case: the agent holds '
            "the deposit; bare fact.\n"
            '- the third of eight, missing fact: "the garden was tidied", from the holder of the case: the agent '
            "holds the deposit; to be kept so by the agent; general rule; the case does not say whether it does.\n"
            '- the first of eight, missing fact: "the keys were handed back", from the holder of the case: the agent '
            "holds the deposit; kept so by the agent; stated rule; so in fact.\n"
            '- the second of eight, missing fact: "the meter was read", from the holder of the case: not worked '
            "out.\n", text)

    def test_the_rest_of_the_report_is_that_of_the_set_without_the_field(self):
        with_, without = the_set(), the_set(False)
        self.assertEqual([h["key"] for h in without["holes"]], [h["key"] for h in with_["holes"]])
        a, b = views.readiness(with_), views.readiness(without)
        self.assertEqual(b["next"], a["next"])
        self.assertIsNotNone(a["next"])
        del a["meanwhile"], a["counts"]["meanwhile"]
        self.assertEqual(form.canonical(b), form.canonical(a))
        self.assertEqual(list(b), list(a))
        self.assertNotIn("stands meanwhile", views.readiness_text(without))

    def test_beside_the_present_moment(self):
        holes = [M.hole(meanwhile=M.bare(), t=T.time(T.wanted(until="2027-01-08"))),
                 M.hole("choice", M.field())]
        s = V.make(holes, [b["question"] for h in holes for b in h["blocks"]][:1])
        r = views.readiness(s, on="2027-01-10")
        self.assertEqual(1, len(r["due"]))
        self.assertEqual(["bare fact", "stated rule"], [x["ground"] for x in r["meanwhile"]])
        self.assertEqual(["holder of the case", "decider"], [x["to"] for x in r["meanwhile"]])

    def test_no_view_holds_a_key(self):
        s = the_set()
        text = views.readiness_text(s) + form.canonical(views.readiness(s)).decode("utf-8")
        for h in s["holes"]:
            self.assertNotIn(h["key"][7:19], text)
        for p in support.INTERNAL:
            self.assertNotRegex(text, p)


class Interface(unittest.TestCase):

    def test_the_host_interface_is_unchanged(self):
        with_, without = the_set(case=False), the_set(False, case=False)
        self.assertEqual(form.canonical(views.interface(without)), form.canonical(views.interface(with_)))
        self.assertEqual(views.interface_text(without), views.interface_text(with_))


class FactsWithMeanwhile(unittest.TestCase):

    def test_the_field_is_put_on_that_fact_s_hole_and_on_no_other(self):
        f = M.field(what_stands="the parcel stays on the shelf", kept_by="the warehouse",
                    stated_in=[dict(M.S3, piece="dispatch", text="A parcel not checked stays on the shelf.")])
        given = {"the address is checked": f}
        kept = copy.deepcopy(given)
        plain = find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch")
        got = find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch", meanwhile=given)
        self.assertEqual(kept, given)
        by, before = ({h["thing"]: h for h in s["holes"]} for s in (got, plain))
        self.assertEqual(f, by["the address is checked"]["meanwhile"])
        self.assertEqual(before["the parcel is paid for"], by["the parcel is paid for"])
        self.assertEqual({t: h["key"] for t, h in before.items()}, {t: h["key"] for t, h in by.items()})
        self.assertEqual(plain["ways"], got["ways"])
        self.assertEqual([], form.validate(got))
        # A declared fact that has no hole takes none; a name not declared, and no mapping, are refused.
        quiet = find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch", meanwhile={"the van is free": f})
        self.assertEqual(form.canonical(plain), form.canonical(quiet))
        for bad in ({"the weather": f}, [f]):
            with self.assertRaises(find.FindError) as cm:
                find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch", meanwhile=bad)
            self.assertIn("meanwhile", str(cm.exception))
        with self.assertRaises(form.FormError):
            find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch",
                       meanwhile={"the address is checked": M.bare(stated_in=[M.S3])})

    def test_beside_time(self):
        t = T.time(T.wanted(until="2027-01-08"))
        name = "the address is checked"
        timed = find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch", time={name: t})
        both = find.facts(V.send, V.FACTS, V.QUESTION, piece="dispatch", time={name: t}, meanwhile={name: M.bare()})
        self.assertEqual([h["key"] for h in timed["holes"]], [h["key"] for h in both["holes"]])


if __name__ == "__main__":
    unittest.main()
