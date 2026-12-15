"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Functions planted for the tests of the harness, and one right function. Each is a class at module level so that a
worker process can be sent it. Each works from one amount input and one threshold "at least"; it is called with a
mapping from the input's thing to its value and returns {"value", "grounds"} or {"cannot tell": [what is missing]}.
"""
import time
from decimal import Decimal


def _amount(text):
    return Decimal(text.replace(",", ""))


class Right:
    def __init__(self, thing, amount):
        self.thing, self.amount = thing, _amount(amount)

    def value(self, n):
        return "so" if n >= self.amount else "not so"

    def __call__(self, inputs):
        if self.thing not in inputs:
            return {"cannot tell": [self.thing]}
        return {"value": self.value(_amount(inputs[self.thing])), "grounds": [self.thing]}


class WrongAtThreshold(Right):
    """Takes "more than" for "at least": wrong at the threshold itself."""

    def value(self, n):
        return "so" if n > self.amount else "not so"


class WrongOffThreshold(Right):
    """Wrong at one amount far from the threshold."""

    def __init__(self, thing, amount, wrong_at):
        super().__init__(thing, amount)
        self.wrong_at = _amount(wrong_at)

    def value(self, n):
        v = super().value(n)
        return ("not so" if v == "so" else "so") if n == self.wrong_at else v


class RaisesOn(Right):
    def __init__(self, thing, amount, raises_at):
        super().__init__(thing, amount)
        self.raises_at = _amount(raises_at)

    def value(self, n):
        if n == self.raises_at:
            raise ZeroDivisionError("planted")
        return super().value(n)


class ValueWhenWithheld(Right):
    """Returns a value when its input is withheld, where the contract wants cannot tell."""

    def __call__(self, inputs):
        if self.thing not in inputs:
            return {"value": "not so", "grounds": [self.thing]}
        return super().__call__(inputs)


class DiffersOnSecondCall(Right):
    """Right on the first call for each amount and wrong on the second."""

    def __init__(self, thing, amount):
        super().__init__(thing, amount)
        self.seen = {}

    def value(self, n):
        self.seen[n] = self.seen.get(n, 0) + 1
        v = super().value(n)
        return ("not so" if v == "so" else "so") if self.seen[n] == 2 else v


class ReadsUndeclared(Right):
    """Reads an input that is not declared (and ignores what it finds)."""

    def __call__(self, inputs):
        inputs.get("the weather on the day")
        return super().__call__(inputs)


class SleepsOn(Right):
    def __init__(self, thing, amount, sleeps_at):
        super().__init__(thing, amount)
        self.sleeps_at = _amount(sleeps_at)

    def value(self, n):
        if n == self.sleeps_at:
            time.sleep(30)
        return super().value(n)


class ReturnsFloat(Right):
    def __call__(self, inputs):
        out = super().__call__(inputs)
        if "value" in out:
            out["confidence"] = 0.75
        return out


right = Right("the length of the tenancy", "730")
