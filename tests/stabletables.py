"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Generated decision functions for the tests of stability, interviews and shown cases, and the oracle those tests
compare with.

Half of the functions answer early. Each of them names up to two required facts and a value it assumes for every other
fact. As soon as the required facts are known, it fills every unstated fact with its assumed value and answers by the
rule table of ruletables.py. A fact supplied later can therefore change an answer already given. The other half are the
functions of ruletables.py, read in its three manners.

The oracle works out every result by trying every state of knowledge: each unstated fact absent or given one of its
values. It imports nothing of the package.

- An answer is stable when every state reached by supplying further facts gives the same outcome.
- The smallest changing groups are the assignments of further facts, of the least size, whose outcome differs.
- A fact can change the answer in a state when some state reached from it without that fact, with the fact then
  supplied, gives a different outcome from the same state without it.
"""
import itertools
import random

import ruletables

FUNCTIONS = 300


class Early(ruletables.Table):
    """A rule table of ruletables.py, read early for half of the seeds. known holds the required facts where it can."""

    def __init__(self, seed, questions=1):
        super().__init__(seed, questions=questions)
        rnd = random.Random(seed * 7 + 3)
        self.early = seed % 2 == 0
        self.required = {}
        self.assumed = {}
        if self.early:
            for q in self.questions:
                self.manner[q] = "early"
                self.required[q] = rnd.sample(self.order, rnd.randint(0, min(2, len(self.order) - 1)))
                self.assumed[q] = {x: rnd.choice(self.domains[x]) for x in self.order}
            need = sorted({x for q in self.questions for x in self.required[q]}, key=self.order.index)
            self.known = {x: rnd.choice(self.domains[x]) for x in need}
            for x in rnd.sample(self.order, rnd.randint(0, 1)):
                if len(self.known) < len(self.order) - 1:
                    self.known.setdefault(x, rnd.choice(self.domains[x]))
            self.unknown = [x for x in self.order if x not in self.known]

    def outcome(self, q, mapping):
        if self.manner[q] != "early":
            return super().outcome(q, mapping)
        if any(x not in mapping for x in self.required[q]):
            return ruletables.NOT_SETTLED
        full = dict(self.assumed[q])
        full.update(mapping)
        return self._complete_outcome(q, full)

    # -- the oracle ----------------------------------------------------------------------------------------------
    def extensions(self, state, without=()):
        """Every assignment of further facts to the state: each fact not in it absent or given a value."""
        free = [x for x in self.order if x not in state and x not in without]
        for vals in itertools.product(*[[None] + list(self.domains[x]) for x in free]):
            yield {x: v for x, v in zip(free, vals) if v is not None}

    def stability(self, q, state):
        """(the outcome, whether it is stable, the smallest changing groups as [(assignment, outcome)])."""
        here = self.outcome(q, state)
        changes = []
        for e in self.extensions(state):
            if e:
                full = dict(state)
                full.update(e)
                o = self.outcome(q, full)
                if o != here:
                    changes.append((e, o))
        if not changes:
            return here, True, []
        least = min(len(e) for e, _ in changes)
        return here, False, [(e, o) for e, o in changes if len(e) == least]

    def can_change(self, q, state, fact):
        """Whether supplying the fact can change the outcome in some state reached from this one."""
        for e in self.extensions(state, without=(fact,)):
            s = dict(state)
            s.update(e)
            here = self.outcome(q, s)
            for v in self.domains[fact]:
                if self.outcome(q, dict(s, **{fact: v})) != here:
                    return True
        return False

    def stable_outcome(self, q, state):
        """The outcome counted as settled only when it is stable."""
        here, stable, _ = self.stability(q, state)
        return here if here[0] and stable else ruletables.NOT_SETTLED

    def applicants(self, n, seed):
        rnd = random.Random(seed)
        return [{x: rnd.choice(self.domains[x]) for x in self.order} for _ in range(n)]


def outcome_words(o):
    """An outcome triple in the words of a row: the answer and how firmly, or not settled and still open."""
    return (o[1], o[2]) if o[0] else ("not settled", "still open")
