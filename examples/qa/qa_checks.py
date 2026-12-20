"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Seven checks of a program that somebody else wrote, run here on the screen in screener.py. Each check asks hole-form
one question about the screen. It then calls the screen with every case that hole-form reported and prints the
screen's reply, so that each printed line shows something the screen did. README.md in this folder describes each
check and how to read its result.

The program needs only the published package:

    pip install hole-form
    python qa_checks.py
"""
import itertools

from holeform import cases, find

import adapter as a
import screener

NORTH_1 = {a.REGION: "north", a.SIZE: "1"}


def direct(known):
    """One case written with the screen's own field names, followed by the screen's status and reason for it."""
    result = a.call(known)
    shown = ", ".join("%s=%s" % (a.FIELDS[name][0], value) for name, value in known.items())
    if result is None:
        return "    %s\n      -> the screen refuses the profile" % shown
    return "    %s\n      -> %s: %s" % (shown, result[0], result[1])


def heading(number, title):
    print()
    print("Check %d. %s" % (number, title))


def finished(result):
    """Returns a search result that finished. Stops the program when the search reached its limit of calls, because
    an unfinished search does not show that nothing else would have been found."""
    if not result["complete"]:
        raise SystemExit("The search stopped at its limit, so this check makes no claim: %s"
                         % result["limits"][0]["limit"])
    return result


def check_facts_never_read():
    """Check 1: facts that the intake collects and the screen never uses."""
    heading(1, "Unused facts")
    starts = [{a.REGION: "north", a.SIZE: size, a.INCOME: income}
              for size in ("1", "2") for income in ("1500", "1750", "2000", "2350", "2500")]
    reported, calls = set(), 0
    for known in starts:
        found = finished(find.facts(a.decide, a.facts(), a.QUESTION, known, piece=a.PIECE, settle="stable"))
        reported |= {h["thing"] for h in found["holes"] if h["kind"] == "missing fact"}
        calls += found["search"]["calls"]
    asked_for = [name for name in a.DECLARED if name not in starts[0]]
    silent = [name for name in asked_for if name not in reported]
    print("  %d searches from households that already had an answer, %d calls, all complete." % (len(starts), calls))
    print("  Facts reported as able to change the answer: %d of %d." % (len(asked_for) - len(silent), len(asked_for)))
    for name in silent:
        others = [n for n in asked_for if n != name]
        grid = [dict(start, **dict(zip(others, values)))
                for start in starts
                for values in itertools.product(*[first_values(n) for n in others])]
        changed = sum(1 for case in grid
                      if len({a.decide({k: v for k, v in dict(case, **{name: value}).items() if v is not None})
                              for value in first_values(name)}) > 1)
        print("  Not reported: \"%s\" (%s)." % (name, a.FIELDS[name][0]))
        print("    The screen was called on %d cases with this fact left out and with each of its values."
              % len(grid))
        print("    Cases in which the status changed: %d." % changed)


def first_values(name):
    """Absent, and each value the declaration gives a fact."""
    d = a.DECLARED[name]
    if d["takes"] == "so or not so":
        return [None, "so", "not so"]
    if d["takes"] == "one of":
        return [None] + d["values"]
    return [None] + (d.get("samples") or [t["amount"] for t in d["thresholds"]])


def check_question_left_open():
    """Check 2: groups of cases for which the screen never gives an answer."""
    heading(2, "Cases with no answer")
    small = a.facts(a.REGION, a.SIZE, a.INCOME, a.ELDERLY)
    for region in a.DECLARED[a.REGION]["values"]:
        found = finished(find.facts(a.decide, small, a.QUESTION, {a.REGION: region}, piece=a.PIECE))
        if any(h["kind"] == "missing rule" for h in found["holes"]):
            print("  Region \"%s\": the question stays open for every combination of the other facts (%d calls)."
                  % (region, found["search"]["calls"]))
            print(direct({a.REGION: region, a.SIZE: "1", a.INCOME: "0"}))
            print(direct({a.REGION: region, a.SIZE: "2", a.INCOME: "2500", a.ELDERLY: "so"}))


def check_answers_given_early():
    """Check 3: answers that would change if a fact nobody asked for were supplied."""
    heading(3, "Early answers")
    known = dict(NORTH_1, **{a.INCOME: "1750"})
    r = find.stable(a.decide, a.facts(), a.QUESTION, known)
    print("  With the three required facts the screen answers \"%s\"." % r["outcome"].answer)
    print("  Can a further fact change this answer? %s (%d calls)." % ("no" if r["stable"] else "yes", r["calls"]))
    for change in r["changes"]:
        print("  Changed to \"%s\" by supplying: %s." % (change["outcome"].answer, supplied(change["facts"])))
    print(direct(known))
    for change in r["changes"]:
        print(direct(dict(known, **change["facts"])))


def supplied(facts):
    return "; ".join("%s: %s" % item for item in facts.items())


def check_facts_that_disagree():
    """Check 4: facts that change the answer in a case where another fact says they should be ignored."""
    heading(4, "Facts that disagree")
    known = dict(NORTH_1, **{a.INCOME: "2000", a.ELDERLY: "not so", a.SELF_EMPLOYED: "not so"})
    r = find.stable(a.decide, a.facts(), a.QUESTION, known)
    print("  The income is stated not to come from the person's own business. The screen answers \"%s\" (%d calls)."
          % (r["outcome"].answer, r["calls"]))
    for change in r["changes"]:
        print("  Changed to \"%s\" by supplying: %s." % (change["outcome"].answer, supplied(change["facts"])))
    print(direct(known))
    for change in r["changes"]:
        print(direct(dict(known, **change["facts"])))


def check_thresholds():
    """Check 5: the amounts just under, at and just over every limit in the screen's tables."""
    heading(5, "Limits")
    wrong = total = 0
    tables = [("gross limit", screener.GROSS_LIMIT, "not so", 0),
              ("net limit", screener.NET_LIMIT, "so", screener.STANDARD_DEDUCTION)]
    for label, table, elderly, added in tables:
        for size, limit in sorted(table.items()):
            rule = {"inputs": [{"thing": a.INCOME, "unit": "dollar"}],
                    "thresholds": [{"input": a.INCOME, "comparison": "at most", "amount": str(limit + added)}]}
            for case in cases.threshold_cases(rule):
                known = {a.REGION: "north", a.SIZE: str(size), a.ELDERLY: elderly, **case["inputs"]}
                expected = "likely_eligible" if case["expected"] == "so" else "likely_ineligible"
                total += 1
                if a.decide(known) != expected:
                    wrong += 1
                    print("  The %s for a household of %d: %s" % (label, size, case["name"]))
                    print(direct(known))
    print("  Limits in the screen's own tables: %d. Cases tried: %d. Cases with an incorrect status: %d."
          % (total // 3, total, wrong))
    print(direct({a.REGION: "north", a.SIZE: "1", a.ELDERLY: "not so", a.INCOME: "1700"}))
    print(direct({a.REGION: "north", a.SIZE: "1", a.ELDERLY: "not so", a.INCOME: "1701"}))


def check_worked_out_boundaries():
    """Check 6: amounts at which the answer changes and which appear in none of the screen's tables."""
    heading(6, "Limits on worked-out amounts")
    known = dict(NORTH_1, **{a.INCOME: "2000", a.ELDERLY: "so"})
    r = cases.boundaries(a.decide, a.facts(), a.QUESTION, known, a.MEDICAL, low="0", high="1000", step="1")
    for b in r["boundaries"]:
        print("  Along the medical costs: %s gives %s, %s gives %s."
              % (b["below"], b["cases"][0]["outcome"], b["above"], b["cases"][1]["outcome"]))
        print("  Found in %d calls. Ranges not examined because both ends gave the same answer: %d."
              % (r["calls"], len(r["unexamined"])))
        print(direct(dict(known, **{a.MEDICAL: b["below"]})))
        print(direct(dict(known, **{a.MEDICAL: b["above"]})))


def check_a_later_version():
    """Check 7: the cases on either side of each limit, stored and run again against a later version."""
    heading(7, "Stored cases")
    ranged = [dict(a.DECLARED[a.INCOME], range=["0", "4000"], step="1")]
    ranged[0].pop("thresholds")
    states = [dict(NORTH_1, **{a.ELDERLY: "not so"}), {a.REGION: "north", a.SIZE: "2", a.ELDERLY: "not so"},
              dict(NORTH_1, **{a.ELDERLY: "so"})]
    declared = a.facts(a.REGION, a.SIZE, a.ELDERLY) + ranged
    m = cases.boundary_map(a.decide, declared, a.QUESTION, states)
    stored = cases.regression_cases(m)
    print("  Changes of answer found: %d, in %d situations, with %d calls. The case on each side of each change:"
          % (len(stored["cases"]) // 2, len(states), m["calls"]))
    for case in stored["cases"]:
        print("    %s -> %s" % (", ".join("%s=%s" % (a.FIELDS[n][0], v) for n, v in case["facts"].items()),
                               case["outcome"]))
    print("  Stored: %d cases in %d bytes." % (len(stored["cases"]), len(cases.stored_bytes(stored))))
    print("  Run against the screen as it is: " + cases.rerun_cases(stored, a.decide)["said"])
    kept = dict(screener.GROSS_LIMIT)
    try:
        screener.GROSS_LIMIT.update({size: limit - 1 for size, limit in kept.items()})
        print("  Run against a later version in which each gross limit is one dollar lower: "
              + cases.rerun_cases(stored, a.decide)["said"])
    finally:
        screener.GROSS_LIMIT.update(kept)


if __name__ == "__main__":
    print("Checks of %s. Question: %s" % (a.PIECE, a.QUESTION))
    check_facts_never_read()
    check_question_left_open()
    check_answers_given_early()
    check_facts_that_disagree()
    check_thresholds()
    check_worked_out_boundaries()
    check_a_later_version()
