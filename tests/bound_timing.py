"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The cost of the methods "size" and "bound" for the ways, on functions of changetables.py with 10, 20 and 40 facts of
which five decide, whose settled answers change back. Run as a program, it prints one row for each size, seed and
method: the time, the calls of the decision function, the calls of `unsettled` in the first stage of the method
"bound", whether the search finished, the number of ways, and whether the ways are the oracle's (where the search did
not finish: whether each way reported is one of the oracle's). The method "size" is given the decision function
alone, and the method "bound" the decision function and `unsettled`.
"""
import sys
import time

import changetables
import support  # noqa: F401

SIZES = (10, 20, 40)
SEEDS = (1, 2, 3)
LIMIT = 200000


def time_one(n, method, seed, limit=LIMIT):
    from holeform import find
    t = changetables.Changing(50000 + seed, n=n, deciding=5)
    calls = [0]

    def counted(mapping):
        calls[0] += 1
        return t.decide(mapping)
    t0 = time.perf_counter()
    # The method "size" is run without the function unsettled. With it, a set that the function shows open costs no
    # call of the decision function, so the limit on calls would never stop a search over every set of 40 facts.
    extra = {"unsettled": t.unsettled} if method == "bound" else {}
    r = find.ways(counted, t.facts, t.question, method=method, limit=limit, **extra)
    t1 = time.perf_counter()
    want = t.ways()
    right = r["ways"] == want if r["complete"] else all(w in want for w in r["ways"])
    return {"seconds": t1 - t0, "calls": calls[0], "bound calls": r.get("bound", {}).get("calls"),
            "finished": r["complete"], "ways": len(r["ways"]), "of": len(want), "right": right,
            "method": r["method"], "list": r["ways"]}


def main():
    print("facts | method | seed | seconds | calls | calls of unsettled, first stage | finished | ways (oracle's) "
          "| right | method used")
    for n in SIZES:
        for seed in SEEDS:
            for method in ("size", "bound"):
                r = time_one(n, method, seed)
                print("%d | %s | %d | %.3f | %d | %s | %s | %d (%d) | %s | %s" % (
                    n, method, seed, r["seconds"], r["calls"], "" if r["bound calls"] is None else r["bound calls"],
                    "yes" if r["finished"] else "no", r["ways"], r["of"], "yes" if r["right"] else "no",
                    r["method"]))
                sys.stdout.flush()


if __name__ == "__main__":
    main()
