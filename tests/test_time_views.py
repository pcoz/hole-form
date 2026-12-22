"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Views with time and a choice. The readiness report of a set with a choice, a late fact, a lapsed fact and a fact not
yet wanted, with the present moment given, counts by kind, by party and by standing in time, names each blocking hole
with where it stands, and lists what is due soonest first. Without the moment, the report of a set of the earlier
kinds is as release 1.6.1 made it. The host interface of a set with a choice has no row for the choice and the rows it
had. find.facts() with time given puts it on that fact's hole and on no other.
"""
import unittest

import builder
import emit_earlier
import support
import timeholes as T
from holeform import find, form, views

ENGINE = {"name": "stand-in", "version": "1"}
ON = "2027-01-10"


def fact(thing, place, t=None, case=True):
    raw = T.fact(t)
    raw["thing"], raw["about"], raw["position"] = thing, [thing], [place]
    if not case:
        raw["case"] = None
    return form.finish(raw)


def make(holes, qs=(T.Q1,)):
    qs = list(qs)
    return form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                         not_mapped=[], complete=True, engine=ENGINE)


def the_set():
    late = fact("the tenant gave written notice", 1, T.time(T.wanted("2027-01-01", "2027-01-08")))
    lapsed = fact("the flat was left clean", 2, T.time(T.wanted(until="2027-01-05", at_close="lapses",
                                                                if_unfilled=[T.lapse_row()])))
    early = fact("the keys were handed back", 3, T.time(T.wanted("2027-01-12", "2027-01-20")))
    plain = fact("the meter was read", 4)
    soon = fact("the garden was tidied", 5, T.time(T.wanted(until="2027-01-11")))
    choice = form.finish(T.choice(t=T.time(T.wanted(until="2027-01-09", at_close="lapses",
                                                    if_unfilled=[T.lapse_row(outcome="yes, by cheque")]))))
    return make([late, lapsed, early, plain, soon, choice])


class Readiness(unittest.TestCase):

    def test_counts_standings_and_what_is_due(self):
        s = the_set()
        r = views.readiness(s, on=ON)
        self.assertEqual({"clash": 0, "missing rule": 0, "choice": 1, "missing computation": 0, "missing fact": 5},
                         r["counts"]["by kind"])
        self.assertEqual(["clash", "missing rule", "choice", "missing computation", "missing fact"],
                         list(r["counts"]["by kind"]))
        self.assertEqual({"owner": 0, "holder of the case": 5, "developer": 0, "decider": 1}, r["counts"]["by party"])
        self.assertEqual({"not yet wanted": 1, "late": 1, "lapsed": 2}, r["counts"]["in time"])
        row = r["questions"][0]
        self.assertEqual(["lapsed", "late", "lapsed", "not yet wanted", "wanted", "wanted"], row["in time"])
        self.assertTrue(row["holes"][0].startswith("the first of six, choice:"))
        self.assertEqual(["2027-01-05", "2027-01-08", "2027-01-09", "2027-01-11", "2027-01-20"],
                         [d["until"] for d in r["due"]])
        self.assertEqual(["holder of the case", "holder of the case", "decider", "holder of the case",
                          "holder of the case"], [d["to"] for d in r["due"]])
        self.assertEqual(["lapsed", "late", "lapsed", "wanted", "not yet wanted"], [d["stands"] for d in r["due"]])
        self.assertIn("missing fact", r["next"]["hole"])
        text = views.readiness_text(s, on=ON)
        self.assertIn("Holes in time: not yet wanted 1; late 1; lapsed 2.", text)
        self.assertIn("Holes by party: the owner 0; the holder of the case 5; the developer 0; the decider 1.", text)
        self.assertIn("(late).", text)
        self.assertIn("Due, soonest first:\n- the third of six, missing fact: \"the flat was left clean\"", text)

    def test_due_puts_dates_before_dates_and_times_and_ties_in_the_set_s_order(self):
        a = fact("a", 1, T.time(T.wanted(until="2027-01-08T10:00:00Z")))
        b = fact("b", 2, T.time(T.wanted(until="2027-01-08T11:00:00+02:00")))
        c = fact("c", 3, T.time(T.wanted(until="2027-01-09")))
        d = fact("d", 4, T.time(T.wanted(until="2027-01-09")))
        r = views.readiness(make([a, b, c, d]), at="2027-01-08T09:30:00Z", on="2027-01-08")
        self.assertEqual(["2027-01-09", "2027-01-09", "2027-01-08T11:00:00+02:00", "2027-01-08T10:00:00Z"],
                         [x["until"] for x in r["due"]])
        with self.assertRaises(views.ViewError):
            views.readiness(make([a, c]), on="2027-01-08")
        with self.assertRaises(views.ViewError):
            views.readiness(make([a]), at="2027-01-08")

    def test_without_the_moment_the_report_is_as_before(self):
        kept = form.parse(emit_earlier.BYTES.read_bytes())
        for name in support.SET_FILES:
            s = support.build_set(name, form)
            r = views.readiness(s)
            self.assertNotIn("due", r)
            self.assertNotIn("in time", r["counts"])
            self.assertEqual(kept["readiness " + name], emit_earlier._sha(form.canonical(r)))
            self.assertEqual(kept["readiness text " + name],
                             emit_earlier._sha(views.readiness_text(s).encode("utf-8")))
        for seed in range(1, 21):
            qs = builder.QUESTIONS[:5]
            holes = [form.finish(h) for h in builder.Builder(seed).holes(30, qs)]
            s = form.make_set(of={"questions": qs}, holes=holes, ways=builder.ways_for(holes, qs), limits=[],
                              not_mapped=[], complete=True, engine=ENGINE)
            self.assertEqual(kept["generated readiness %d" % seed],
                             emit_earlier._sha(form.canonical(views.readiness(s))))
        r = views.readiness(the_set())
        self.assertNotIn("due", r)
        self.assertEqual(1, r["counts"]["by kind"]["choice"])


class Interface(unittest.TestCase):

    def test_a_set_with_a_choice_has_no_row_for_it_and_the_rows_it_had(self):
        facts = [fact("the tenant gave written notice", 1, case=False), fact("the meter was read", 2, case=False)]
        choice = T.choice()
        choice["case"] = None
        with_choice = make(facts + [form.finish(choice)])
        without = make(facts)
        self.assertEqual(form.canonical(views.interface(without)), form.canonical(views.interface(with_choice)))
        self.assertEqual(views.interface_text(without), views.interface_text(with_choice))
        self.assertEqual(["the tenant gave written notice", "the meter was read"],
                         [r["fact"] for r in views.interface(with_choice)["table"]])


QUESTION = "Is the parcel sent today?"
FACTS = [{"name": "the parcel is paid for", "takes": "so or not so", "values": ["so", "not so"]},
         {"name": "the address is checked", "takes": "so or not so", "values": ["so", "not so"]},
         {"name": "the van is free", "takes": "so or not so", "values": ["so", "not so"]}]


def send(facts):
    if facts.get("the parcel is paid for") == "not so" or facts.get("the address is checked") == "not so":
        return "no"
    if facts.get("the parcel is paid for") == "so" and facts.get("the address is checked") == "so":
        return "yes"
    return None


class FactsWithTime(unittest.TestCase):

    def test_time_is_put_on_that_fact_s_hole_and_on_no_other(self):
        t = T.time(T.wanted(until="2027-01-08", at_close="lapses", if_unfilled=[
            {"question": QUESTION, "outcome": "no", "holds": "firmly"}]), {"at": "2027-01-07"},
            {"amount": "2", "unit": "day"})
        plain = find.facts(send, FACTS, QUESTION, piece="dispatch")
        timed = find.facts(send, FACTS, QUESTION, piece="dispatch", time={"the address is checked": t})
        self.assertEqual(2, len(timed["holes"]))
        by = {h["thing"]: h for h in timed["holes"]}
        self.assertEqual(t, by["the address is checked"]["time"])
        self.assertNotIn("time", by["the parcel is paid for"])
        before = {h["thing"]: h for h in plain["holes"]}
        self.assertEqual(before["the parcel is paid for"], by["the parcel is paid for"])
        self.assertNotEqual(before["the address is checked"]["key"], by["the address is checked"]["key"])
        self.assertEqual([], form.validate(timed))
        # Time for a declared fact that has no hole is put on nothing; a name not declared is refused.
        quiet = find.facts(send, FACTS, QUESTION, piece="dispatch", time={"the van is free": t})
        self.assertEqual(form.canonical(plain), form.canonical(quiet))
        with self.assertRaises(find.FindError):
            find.facts(send, FACTS, QUESTION, piece="dispatch", time={"the weather": t})


if __name__ == "__main__":
    unittest.main()
