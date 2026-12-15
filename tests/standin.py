"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A counting stand-in engine for the tests: it answers every decision the package asks for with a fixed verdict and
counts each call by name. It reasons about nothing.
"""
import time

import support


class CountingEngine:
    def __init__(self, closes=True, clash=None, clash_on=None, sets=None):
        self.calls = {}
        self.closes = closes
        self.clash = clash              # a clash hole returned by check_value and check_statement, or None
        self.clash_on = clash_on        # a value for which clashes() returns a clash hole
        self.sets = sets or {}

    def _count(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1

    def holes_of(self, answer):
        self._count("holes_of")
        return self.sets[answer]

    def holes_over(self, piece, questions, case=None):
        self._count("holes_over")
        return self.sets[(piece, tuple(questions), case)]

    def check_value(self, hole, value):
        self._count("check_value")
        return {"closes": self.closes, "clash": self.clash}

    def clashes(self, hole, inputs, value):
        self._count("clashes")
        if self.clash_on is not None and value == self.clash_on:
            return self.clash
        return None

    def check_statement(self, hole, statement):
        self._count("check_statement")
        return {"closes": self.closes, "clashes": [self.clash] if self.clash else [], "why": "stand-in"}

    def check_repair(self, hole, repair):
        self._count("check_repair")
        return {"resolved": self.closes, "clashes": [self.clash] if self.clash else [], "changes": []}

    def describe(self):
        self._count("describe")
        return {"name": "stand-in", "version": "1", "internal_patterns": list(support.INTERNAL),
                "statement_form": "a sentence"}


# Proposers, at module level so that a worker process can be sent them.

def proposer_raises(offered):
    raise RuntimeError("the proposer broke")


def proposer_sleeps(offered):
    time.sleep(30)
    return None


def proposer_returns_nothing(offered):
    return None


def proposer_of(proposal):
    def proposer(offered):
        return proposal
    return proposer
