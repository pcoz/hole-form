"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The readiness report: its counts equal a count made apart; "ready" is false whenever a limit notice, an incomplete
set or a not_mapped entry is present; both limits are in every view's output.
"""
import random
import unittest

import builder
import standin
import support
from holeform import LIMITS, fill, form, record, views

ENGINE = {"name": "stand-in", "version": "1"}
KINDS = ["clash", "missing rule", "missing computation", "missing fact"]
PARTIES = ["owner", "holder of the case", "developer"]


def _limit(rnd, qs):
    return {"form": "limit/1", "limit": "The search stopped at its limit of %d steps." % rnd.randint(10, 999),
            "how_far": {"steps": rnd.randint(0, 999)}, "remains": "The rest of the search.",
            "next_steps": [{"step": "Search further.", "cost": None}], "threshold": None, "ends": None,
            "width": None, "blocks": [{"question": rnd.choice(qs), "stands": "open"}]}


def _variants(seed):
    """Generated sets: some complete and clean, some with limit notices, entries not mapped, or unfinished ways."""
    rnd = random.Random(seed)
    qs = builder.QUESTIONS[:5]
    out = []
    for i in range(60):
        b = builder.Builder(seed * 1000 + i)
        holes = [form.finish(h) for h in b.holes(rnd.randint(0, 12), qs)]
        ways = builder.ways_for(holes, qs)
        limits, not_mapped, complete = [], [], True
        flavour = i % 5
        if flavour == 1:
            limits = [_limit(rnd, qs) for _ in range(rnd.randint(1, 3))]
            complete = False
        elif flavour == 2:
            not_mapped = [{"from": "a field of another engine", "said": "It has no place in the form."}]
            complete = False
        elif flavour == 3 and ways:
            ways[0]["complete"] = False
            limits = [_limit(rnd, qs)]
            complete = False
        elif flavour == 4:
            holes, ways = [], []
        out.append(form.make_set(of={"questions": qs}, holes=holes, ways=ways, limits=limits,
                                 not_mapped=not_mapped, complete=complete, engine=ENGINE))
    return out


class Readiness(unittest.TestCase):

    def test_counts_equal_a_count_made_apart(self):
        n = 0
        for s in _variants(11):
            r = views.readiness(s)
            by_kind = {k: 0 for k in KINDS}
            by_party = {p: 0 for p in PARTIES}
            for h in s["holes"]:
                by_kind[h["kind"]] += 1
                by_party[h["for_whom"]] += 1
            self.assertEqual(by_kind, r["counts"]["by kind"])
            self.assertEqual(by_party, r["counts"]["by party"])
            self.assertEqual(len(s["limits"]), r["counts"]["limit notices"])
            self.assertEqual(len(s["not_mapped"]), r["counts"]["not mapped"])
            for row in r["questions"]:
                blockers = [h for h in s["holes"] if row["question"] in [b["question"] for b in h["blocks"]]]
                limited = [x for x in s["limits"] if row["question"] in [b["question"] for b in x["blocks"]]]
                self.assertEqual(len(blockers), len(row["holes"]))
                want = "not reached" if limited else "blocked" if blockers else "ready"
                self.assertEqual(want, row["stands"])
            n += 1
        self.assertEqual(60, n)

    def test_ready_is_false_whenever_a_limit_an_incomplete_set_or_an_entry_not_mapped_is_present(self):
        seen = {"limit": 0, "incomplete": 0, "not mapped": 0, "ready": 0}
        for s in _variants(12):
            r = views.readiness(s)
            if s["limits"]:
                self.assertFalse(r["ready"])
                seen["limit"] += 1
            if not s["complete"]:
                self.assertFalse(r["ready"])
                seen["incomplete"] += 1
            if s["not_mapped"]:
                self.assertFalse(r["ready"])
                seen["not mapped"] += 1
            if s["holes"]:
                self.assertFalse(r["ready"])
            if not s["holes"] and not s["limits"] and not s["not_mapped"] and s["complete"]:
                self.assertTrue(r["ready"])
                seen["ready"] += 1
        self.assertTrue(all(v > 0 for v in seen.values()), seen)
        # Each condition alone, on an otherwise empty set.
        q = builder.QUESTIONS[0]
        empty = dict(of={"questions": [q]}, holes=[], ways=[], engine=ENGINE)
        self.assertTrue(views.readiness(form.make_set(limits=[], not_mapped=[], complete=True, **empty))["ready"])
        lim = _limit(random.Random(1), [q])
        self.assertFalse(views.readiness(form.make_set(limits=[lim], not_mapped=[], complete=False, **empty))["ready"])
        nm = [{"from": "x", "said": "Not mapped."}]
        self.assertFalse(views.readiness(form.make_set(limits=[], not_mapped=nm, complete=False, **empty))["ready"])

    def test_what_to_add_next_is_the_hole_ranked_first(self):
        for s in _variants(13):
            r = views.readiness(s)
            if not s["holes"]:
                self.assertIsNone(r["next"])
                continue
            alone = {h["key"]: 0 for h in s["holes"]}
            on = {h["key"]: 0 for h in s["holes"]}
            for w in s["ways"]:
                keys = []
                for way in w["ways"]:
                    if len(way) == 1:
                        alone[way[0]] += 1
                    for k in way:
                        if k not in keys:
                            keys.append(k)
                for k in keys:
                    on[k] += 1
            best = min(range(len(s["holes"])), key=lambda i: (-alone[s["holes"][i]["key"]],
                                                               -on[s["holes"][i]["key"]], i))
            self.assertEqual(alone[s["holes"][best]["key"]], r["next"]["settles alone"])
            self.assertIn("the %s of" % views.words.ordinal(best + 1), r["next"]["hole"])
            self.assertEqual(all(w["complete"] for w in s["ways"]), r["next"]["exact"])

    def test_both_limits_are_in_every_view_s_output(self):
        outputs = []
        for s in _variants(14)[:10] + [support.build_set("set-flat-four.json", form)]:
            outputs.append(views.readiness(s)["limits"])
            outputs.append(views.readiness_text(s))
        nocase = support.build_set("set-over-questions.json", form)
        v = views.interface(nocase)
        outputs += [v["limits"], v["schema"]["description"], views.interface_text(nocase)]
        hole = form.finish(support.raw_hole("fact-kitchen-condition.json"))
        life = fill.Desk(standin.CountingEngine(), record.Ledger()).offer(
            {"form": "proposal/1", "for": hole["key"], "returns": "value",
             "content": {"value": "damaged", "source": "the check-out sheet"},
             "by": {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None},
             "cost": None}, hole, [hole["key"]], "2026-12-14T10:00:00Z")
        outputs.append(life.notice)
        for out in outputs:
            for limit in LIMITS:
                self.assertIn(limit, out if isinstance(out, str) else list(out))

    def test_the_trail_shows_what_was_closed_and_by_whom(self):
        hole = form.finish(support.raw_hole("fact-kitchen-condition.json"))
        ledger = record.Ledger()
        fill.Desk(standin.CountingEngine(), ledger).offer(
            {"form": "proposal/1", "for": hole["key"], "returns": "value",
             "content": {"value": "damaged", "source": "the check-out sheet"},
             "by": {"role": "holder of the case", "what": "person", "name": "Noa Levi", "version": None},
             "cost": None}, hole, [hole["key"]], "2026-12-14T10:00:00Z")
        r = views.readiness(support.build_set("set-over-questions.json", form), ledger)
        self.assertEqual(1, len(r["trail"]))
        self.assertEqual("Noa Levi", r["trail"][0]["by"])
        self.assertEqual(1, r["trail"][0]["closed"])


if __name__ == "__main__":
    unittest.main()
