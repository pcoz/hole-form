"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

An independent reference implementation of four of the searches of search.py: minimal_hitting_sets,
paired_minimal_sets, minimal_sets_by_search and minimal_connected_sets. It is used only by test_search.py, which
compares the package's searches with it on generated properties: the same sets in the same order, the same sets
evaluated, and the same complete flag when a budget runs out. The two constants have the values search.py gives
them.
"""
import itertools

SEARCH_BUDGET = 1 << 14
CANDIDATE_LIMIT = 2000000


def minimal_hitting_sets(family):
    hs = [frozenset()]
    for t in family:
        new = set()
        for h in hs:
            if h & t:
                new.add(h)
            else:
                for x in t:
                    new.add(h | {x})
        hs = [h for h in new if not any(o < h for o in new)]
    return hs


def paired_minimal_sets(items, prop):
    """(minimal sets having prop, minimal sets whose removal destroys prop). prop must be kept when items are added."""
    items = frozenset(items)
    cache = {}

    def p(s):
        s = frozenset(s)
        if s not in cache:
            cache[s] = prop(s)
        return cache[s]

    def shrink(s):
        s = set(s)
        for x in sorted(s):
            if p(s - {x}):
                s.discard(x)
        return frozenset(s)

    if not p(items):
        return [], [frozenset()]
    found = [shrink(items)]
    while True:
        hs = sorted(minimal_hitting_sets(found), key=lambda h: (len(h), sorted(h)))
        grew = False
        for h in hs:
            rest = items - h
            if p(rest):
                found.append(shrink(rest))
                grew = True
                break
        if not grew:
            return found, hs


def minimal_sets_by_search(items, prop, connected=None, must=None, budget=SEARCH_BUDGET):
    """Every minimal subset of items having prop, for a prop that need not be kept under adding.

    Subsets are tried by increasing size; supersets of a set found are skipped (they are not minimal).
    `connected(s)` and `must(s)` may rule a subset out without evaluating it, when it cannot be minimal.
    Returns (sets, complete): complete is False if the budget ran out first.
    """
    items = sorted(items)
    found, used = [], 0
    for k in range(0, len(items) + 1):
        for combo in itertools.combinations(items, k):
            s = frozenset(combo)
            if any(f <= s for f in found):
                continue
            if must is not None and not must(s):
                continue
            if connected is not None and not connected(s):
                continue
            used += 1
            if used > budget:
                return found, False
            if prop(s):
                found.append(s)
    return found, True


def minimal_connected_sets(items, prop, things_of, start, must_item, budget=SEARCH_BUDGET, limit=None):
    """The same as `minimal_sets_by_search(items, prop, connected=..., must=...)` where a set is connected when each
    of its members is reached from the things `start` through members of the set, and `must` asks that some member
    pass `must_item`: the same sets are evaluated, in the same order, with the same budget. Candidates are produced
    size by size from the connected sets of one size less, so sets that cannot be connected are never produced.
    Returns (sets, complete); complete is False if the budget ran out, or more than `limit` candidates were produced."""
    limit = CANDIDATE_LIMIT if limit is None else limit
    items = sorted(items)
    pos = {x: i for i, x in enumerate(items)}
    start = frozenset(start)
    by_thing = {}
    for x in items:
        for t in things_of(x):
            by_thing.setdefault(t, []).append(x)
    near = {x: sorted({y for t in things_of(x) for y in by_thing[t] if y != x}, key=pos.get) for x in items}
    first = sorted({x for t in start for x in by_thing.get(t, ())}, key=pos.get)
    found, used, made = [], 0, 0
    level = [frozenset()]
    for k in range(1, len(items) + 1):
        nxt = set()
        for s in level:
            cand = set(first)
            for y in s:
                cand.update(near[y])
            for x in sorted(cand - s, key=pos.get):
                t = s | {x}
                if t in nxt or any(f <= t for f in found):
                    continue
                nxt.add(t)
                made += 1
                if made > limit:
                    return found, False
        if not nxt:
            return found, True
        level = sorted(nxt, key=lambda s: sorted(pos[i] for i in s))
        for s in level:
            if not any(must_item(i) for i in s):
                continue
            used += 1
            if used > budget:
                return found, False
            if prop(s):
                found.append(s)
        level = [s for s in level if s not in found]
    return found, True
