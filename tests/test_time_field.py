"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The field time is checked. Each malformed time is refused in a sentence that names the fault. A well-formed example of
each member, alone and together, on each kind that may carry it, validates, agrees with the schema file, and is
unchanged by a second finish().
"""
import json
import unittest

import jsonschema_check as jc
import support
import timeholes as T
from holeform import form

SCHEMA = json.loads((support.ROOT / "holeform" / "schema" / "hole-1.schema.json").read_text(encoding="utf-8"))
D1, D2 = "2027-01-04", "2027-01-08"
T1, T2 = "2027-01-04T09:00:00+02:00", "2027-01-08T17:00:00Z"

OTHER_KINDS = {
    "missing computation": "computation-two-years.json",
    "missing rule": "rule-early-departure.json",
    "clash": "clash-within-piece.json",
}


def _other(kind, t):
    """The fixture of the kind with the time t, whose rows of if_unfilled are put on the hole's first question."""
    raw = T.with_time(support.raw_hole(OTHER_KINDS[kind]), t)
    w = (t or {}).get("wanted")
    if w and isinstance(w["if_unfilled"], list):
        for r in raw["time"]["wanted"]["if_unfilled"]:
            r["question"] = raw["blocks"][0]["question"]
    return raw


def _refused(raw):
    try:
        form.finish(raw)
    except form.FormError as e:
        return e.faults
    return []


class Refused(unittest.TestCase):

    def assertRefused(self, raw, *words):
        faults = _refused(raw)
        self.assertTrue(faults, "not refused")
        text = " ".join(faults)
        for w in words:
            self.assertIn(w, text)
        for f in faults:
            self.assertTrue(f[0].isupper() and f.endswith("."), f)

    def test_no_member_given(self):
        self.assertRefused(T.fact(T.time()), "none of wanted, true_of and good_for")

    def test_an_unknown_member(self):
        t = T.time(T.wanted(until=D2))
        t["deadline"] = D2
        self.assertRefused(T.fact(t), "field deadline")
        t = T.time(T.wanted(until=D2))
        t["wanted"]["by"] = D2
        self.assertRefused(T.fact(t), "field by")

    def test_an_instant_that_is_no_real_date_or_time(self):
        self.assertRefused(T.fact(T.time(T.wanted(until="2027-02-30"))), "2027-02-30", "not a real date")
        self.assertRefused(T.fact(T.time(T.wanted(until="2027-01-04T24:00:00Z"))), "not a real time")
        self.assertRefused(T.fact(T.time(T.wanted(until="2027-01-04T10:00:00"))), "2027-01-04T10:00:00",
                           "with its offset")
        self.assertRefused(T.fact(T.time(T.wanted(until="2027-01-04T10:00:00+25:00"))), "not a real offset")
        self.assertRefused(T.fact(T.time(true_of={"at": "4 January 2027"})), "neither a date")

    def test_two_notations_in_one_hole(self):
        self.assertRefused(T.fact(T.time(T.wanted(D1, T2))), "two notations")
        self.assertRefused(T.fact(T.time(T.wanted(until=D2), {"at": T1})), "two notations")

    def test_from_after_until(self):
        self.assertRefused(T.fact(T.time(T.wanted(D2, D1))), "after its until")
        self.assertRefused(T.fact(T.time(true_of={"within": {"from": T2, "until": T1}})), "after its until")

    def test_at_close_missing_or_of_another_value(self):
        t = T.time(T.wanted(until=D2))
        del t["wanted"]["at_close"]
        self.assertRefused(T.fact(t), "at_close is missing")
        self.assertRefused(T.fact(T.time(T.wanted(until=D2, at_close="passes on"))), "at_close", "passes on")
        self.assertRefused(T.fact(T.time(T.wanted(until=D2, at_close=None))), "at_close")

    def test_lapses_with_no_until(self):
        self.assertRefused(T.fact(T.time(T.wanted(D1, None, "lapses", [T.lapse_row()]))), "lapses with no until")

    def test_if_unfilled_without_lapses_or_naming_a_question_not_blocked(self):
        self.assertRefused(T.fact(T.time(T.wanted(until=D2, if_unfilled=[T.lapse_row()]))), 'without "lapses"')
        self.assertRefused(T.fact(T.time(T.wanted(until=D2, at_close="lapses", if_unfilled=[T.lapse_row(T.Q2)]))),
                           "not among the questions the hole blocks")
        self.assertRefused(T.fact(T.time(T.wanted(until=D2, at_close="lapses"))), "does not give if_unfilled")

    def test_true_of_of_two_forms_at_once(self):
        self.assertRefused(T.fact(T.time(true_of={"at": D1, "within": {"from": D1, "until": D2}})), "at once")
        self.assertRefused(T.fact(T.time(true_of={"on": D1})), "true_of")

    def test_a_span_with_an_end_missing(self):
        for form_ in ("within", "throughout"):
            self.assertRefused(T.fact(T.time(true_of={form_: {"from": D1, "until": None}})), "until", "missing")
            self.assertRefused(T.fact(T.time(true_of={form_: {"from": None, "until": D2}})), "from", "missing")
        self.assertRefused(T.fact(T.time(T.wanted(None, None))), "neither from nor until")

    def test_true_of_or_good_for_on_another_kind(self):
        for kind in OTHER_KINDS:
            with self.subTest(kind=kind):
                self.assertRefused(_other(kind, T.time(true_of={"at": D1})), "true_of on a %s" % kind)
                self.assertRefused(_other(kind, T.time(good_for={"amount": "30", "unit": "day"})),
                                   "good_for on a %s" % kind)
        self.assertRefused(T.choice(t=T.time(true_of={"at": D1})), "true_of on a choice")

    def test_an_amount_that_is_not_a_whole_number_above_nought_as_a_string(self):
        for a in ("0", "1.5", 3, "-2", "", "03", " 3", None):
            with self.subTest(amount=a):
                self.assertRefused(T.fact(T.time(good_for={"amount": a, "unit": "day"})),
                                   "not a whole number above zero written as a string")

    def test_a_unit_of_hours_on_a_hole_in_dates(self):
        for unit in ("hour", "minute", "second"):
            self.assertRefused(T.fact(T.time(T.wanted(until=D2), good_for={"amount": "3", "unit": unit})),
                               "is in dates")
        self.assertRefused(T.fact(T.time(good_for={"amount": "3", "unit": "fortnight"})), "fortnight")


def _well_formed():
    """(label, raw) for each member alone and together, on each kind that may carry it."""
    wanted = [
        ("both ends, stays wanted", T.wanted(D1, D2)),
        ("until only", T.wanted(until=D2)),
        ("from only", T.wanted(D1)),
        ("lapses with rows", T.wanted(D1, D2, "lapses", [T.lapse_row()])),
        ("lapses, no rows", T.wanted(until=D2, at_close="lapses", if_unfilled=[])),
        ("lapses, not worked out", T.wanted(until=D2, at_close="lapses",
                                            if_unfilled={"not worked out": "the piece does not say"})),
        ("in dates and times", T.wanted(T1, T2, "lapses", [T.lapse_row()])),
    ]
    true_of = [("at", {"at": D1}), ("within", {"within": {"from": D1, "until": D2}}),
               ("throughout", {"throughout": {"from": D1, "until": D2}}), ("at a moment", {"at": T1})]
    good_for = [("days", {"amount": "30", "unit": "day"}), ("months", {"amount": "1", "unit": "month"}),
                ("hours", {"amount": "12", "unit": "hour"})]
    out = []
    for label, w in wanted:
        out.append(("missing fact, wanted " + label, T.fact(T.time(w))))
        out.append(("choice, wanted " + label, T.choice(t=T.time(w))))
        for kind in OTHER_KINDS:
            out.append(("%s, wanted %s" % (kind, label), _other(kind, T.time(w))))
    for label, tof in true_of:
        out.append(("missing fact, true_of " + label, T.fact(T.time(true_of=tof))))
    for label, g in good_for:
        out.append(("missing fact, good_for " + label, T.fact(T.time(good_for=g))))
    out.append(("missing fact, all three in dates", T.fact(T.time(T.wanted(D1, D2, "lapses", [T.lapse_row()]),
                                                                  {"at": D1}, {"amount": "30", "unit": "day"}))))
    out.append(("missing fact, all three in dates and times",
                T.fact(T.time(T.wanted(T1, T2), {"throughout": {"from": T1, "until": T2}},
                              {"amount": "90", "unit": "minute"}))))
    out.append(("missing fact, wanted and good_for", T.fact(T.time(T.wanted(until=D2), None,
                                                                   {"amount": "2", "unit": "week"}))))
    return out


class WellFormed(unittest.TestCase):

    def test_each_member_alone_and_together_validates_and_is_unchanged_by_a_second_finish(self):
        cases = _well_formed()
        self.assertEqual(7 * 5 + 4 + 3 + 3, len(cases))
        for label, raw in cases:
            with self.subTest(example=label):
                h = form.finish(raw)
                self.assertEqual([], form.validate(h))
                self.assertEqual(form.canonical(h), form.canonical(form.finish(h)))
                self.assertEqual(raw["time"], h["time"])
                self.assertEqual([], jc.instance_faults(h, SCHEMA))

    def test_the_schema_file_refuses_a_time_of_the_wrong_shape(self):
        h = form.finish(T.fact(T.time(T.wanted(until=D2))))
        bad = json.loads(json.dumps(h))
        bad["time"]["wanted"]["until"] = "next Friday"
        self.assertTrue(jc.instance_faults(bad, SCHEMA))
        bad = json.loads(json.dumps(h))
        bad["time"]["soon"] = True
        self.assertTrue(jc.instance_faults(bad, SCHEMA))


if __name__ == "__main__":
    unittest.main()
