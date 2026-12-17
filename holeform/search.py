"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Five general searches over sets (specification 8). Each finds the smallest sets of items that have a property. The
property is a function the caller supplies, and the searches know nothing of what it means.

A property is **kept under adding** when every set that contains a set with the property also has it. Two of the
searches require this of the property, and two do not.

- minimal_hitting_sets(family): the smallest sets that meet every set of a family.
- paired_minimal_sets(items, prop): for a property kept under adding, the smallest sets with the property, and the
  smallest sets whose removal from the items leaves a set without it.
- minimal_sets_by_search(items, prop, ...): the smallest sets with a property that need not be kept under adding,
  tried by size under a budget.
- minimal_connected_sets(items, prop, ...): the same search over sets that are connected through the things their
  members share.
- minimal_sets_above(items, prop, seeds, ...): the same two searches, kept to the sets that contain one of the sets
  the caller supplies.

Items are compared and sorted, so they must be of one sortable type. minimal_hitting_sets returns its sets smallest
first, and those of one size in the order of their sorted items, so that the result is the same on every run.
"""
import itertools

SEARCH_BUDGET = 1 << 14      # the sets one search may evaluate
CANDIDATE_LIMIT = 2000000    # the sets one search for connected sets may make


def minimal_hitting_sets(family):
    """The smallest sets that share at least one item with every set of the family.

    The sets are built one member of the family at a time. A set that misses the new member takes each of its items in
    turn. The set so made is a smallest one when every item it already held is still needed, which means that some
    earlier member is met by that item and by nothing else in the set. A family that holds an empty set has no hitting
    set, and the result is then empty. An empty family has one hitting set, the empty set.
    """
    family = [frozenset(t) for t in family]
    items = sorted(frozenset().union(*family))
    bit = {x: 1 << k for k, x in enumerate(items)}          # a set of items is held as the bits of one number
    hs, before = [0], []
    for t in family:
        t = sum(bit[x] for x in t)
        new = [h for h in hs if h & t]
        for h in hs:
            if h & t:
                continue
            needed = {}                                     # for each item of h, the members that it alone meets
            for m in before:
                met = h & m
                if not met & (met - 1):
                    needed.setdefault(met, []).append(m)
            for x in items:
                x = bit[x]
                if x & t and all(any(not m & x for m in ms) for ms in needed.values()):
                    new.append(h | x)
        hs = new
        before.append(t)
    return sorted((frozenset(x for x in items if bit[x] & h) for h in hs), key=lambda h: (len(h), sorted(h)))


def paired_minimal_sets(items, prop):
    """(the smallest sets with prop, the smallest sets whose removal destroys prop), for prop kept under adding.

    The property is evaluated at most once for each set. When the whole set of items lacks the property, the result
    is no set with it, and the empty set as the one set whose removal destroys it. Otherwise each set found is shrunk
    by dropping items in sorted order while the property holds. The search then takes the smallest hitting sets of
    the sets found, in order of size and then of their sorted items. It removes the first such hitting set whose
    removal leaves the property standing and shrinks what remains to a new set. It ends when no hitting set leaves the
    property standing, and those hitting sets are the second result.
    """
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
    """Every smallest subset of the items that has prop, for a prop that need not be kept under adding.

    Subsets are tried by increasing size, and each size in the order of itertools.combinations over the sorted items.
    The empty set is tried first. A set that contains a set already found is passed over, because it cannot be
    smallest. must(s) and connected(s), where given, rule a set out without evaluating the property. Each evaluation
    of the property counts one against the budget. Returns (sets, complete). complete is False when the budget ran
    out before every set was tried, and the sets are then those found so far.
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
    """Every smallest connected set of items with prop and at least one item that passes must_item.

    A set is connected when each of its members is reached from the things in start through members of the set, two
    items being linked when things_of gives them a thing in common. The result equals that of minimal_sets_by_search
    with that connection and that mark. The same sets are evaluated in the same order, and the budget counts the same
    evaluations. Candidates are made size by size from the connected sets one size smaller, so that a set that cannot
    be connected is never made. Returns (sets, complete). complete is False when the budget ran out, or when more than
    limit candidates were made (CANDIDATE_LIMIT where limit is None).
    """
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


def minimal_sets_above(items, prop, seeds, things_of=None, start=None, must_item=None, budget=SEARCH_BUDGET,
                       limit=None):
    """Every smallest set with prop among the sets that contain one of the seeds, for a prop that need not be kept
    under adding.

    The seeds are sets of items that the caller supplies. Where every set with prop contains a seed, the result is
    that of minimal_sets_by_search(items, prop), with must asking for an item that passes must_item where must_item
    is given. Where things_of and start are given as well, it is that of minimal_connected_sets(items, prop,
    things_of, start, must_item). In both cases the sets come in the same order. A set that contains no seed is never
    made and never evaluated, so a set with prop that contains no seed is not found: the seeds are the caller's
    responsibility.

    A seed that holds an item not among the items, or that contains another seed, is left out. Sets are made size by
    size: the seeds of a size, and the sets one item larger than each set of the size before that was not found to
    have prop. Where things_of and start are given, the item added is one that shares a thing with a member of the
    set or with start, and a set is evaluated only when it is connected. A set that contains a set already found is
    passed over. Each evaluation of prop counts one against the budget. Returns (sets, complete). complete is False
    when the budget ran out, or when more than limit sets were made beyond the seeds (CANDIDATE_LIMIT where limit is
    None), and the sets are then those found so far.
    """
    limit = CANDIDATE_LIMIT if limit is None else limit
    items = sorted(items)
    pos = {x: i for i, x in enumerate(items)}
    kept = {frozenset(s) for s in seeds}
    kept = {s for s in kept if all(x in pos for x in s)}
    by_size = {}
    for s in kept:
        if not any(o < s for o in kept):
            by_size.setdefault(len(s), []).append(s)
    largest = max(by_size) if by_size else -1
    with_things = things_of is not None
    if with_things:
        start = frozenset(start)
        by_thing = {}
        for x in items:
            for t in things_of(x):
                by_thing.setdefault(t, []).append(x)
        near = {x: {y for t in things_of(x) for y in by_thing[t] if y != x} for x in items}
        first = {x for t in start for x in by_thing.get(t, ())}

        def connected(s):
            reach, left, grew = set(start), set(s), True
            while grew and left:
                grew = False
                for x in sorted(left, key=pos.get):
                    things = things_of(x)
                    if not reach.isdisjoint(things):
                        reach.update(things)
                        left.discard(x)
                        grew = True
            return not left
    found, used, made = [], 0, 0
    level = []
    for k in range(0, len(items) + 1):
        nxt = {s for s in by_size.get(k, ()) if not any(f <= s for f in found)}
        for s in level:
            if with_things:
                cand = set(first)
                for y in s:
                    cand.update(near[y])
                cand.difference_update(s)
            else:
                cand = [x for x in items if x not in s]
            for x in cand:
                t = s | {x}
                if t in nxt or any(f <= t for f in found):
                    continue
                nxt.add(t)
                made += 1
                if made > limit:
                    return found, False
        if not nxt and k >= largest:
            return found, True
        level = sorted(nxt, key=lambda s: sorted(pos[i] for i in s))
        has = set()
        for s in level:
            if must_item is not None and not any(must_item(i) for i in s):
                continue
            if with_things and not connected(s):
                continue
            used += 1
            if used > budget:
                return found, False
            if prop(s):
                found.append(s)
                has.add(s)
        level = [s for s in level if s not in has]
    return found, True
