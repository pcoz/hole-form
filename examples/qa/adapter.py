"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The adapter between hole-form and the screen in screener.py. It is the only code that has to be written in order to
check a program that somebody else wrote. It has two parts.

1. A list of the facts that the screen reads, each with the values to try. The limits on the amounts are read from
   the screen's own tables.
2. A function that takes the facts known so far, calls the screen and returns the screen's own status. It returns
   "cannot tell" when the screen declines to answer or refuses the profile.

Each value reaches the screen unchanged. "so" and "not so" become True and False, and an amount given as a decimal
string becomes a Decimal. The adapter applies no rule of its own, so that whatever the checks report comes from the
screen.
"""
from decimal import Decimal

import screener

QUESTION = "What does the screen find for this household?"
PIECE = "food-grant-screen"

REGION = "the region"
SIZE = "the number of people in the household"
INCOME = "the household's monthly income"
ELDERLY = "someone in the household is 60 or over or disabled"
DISABILITY = "someone in the household has a disability"
MEDICAL = "the household's monthly medical costs"
SAVINGS = "the household's savings"
SELF_EMPLOYED = "the income comes from the person's own business"
FORM = "the form of the business"
WAGES = "the wages the company pays the person"

# The field of the profile that each fact fills, and how its value is read.
FIELDS = {
    REGION: ("region", str),
    SIZE: ("household_size", int),
    INCOME: ("monthly_income", Decimal),
    ELDERLY: ("elderly_or_disabled", lambda v: v == "so"),
    DISABILITY: ("has_disability", lambda v: v == "so"),
    MEDICAL: ("medical_costs", Decimal),
    SAVINGS: ("savings", Decimal),
    SELF_EMPLOYED: ("self_employed", lambda v: v == "so"),
    FORM: ("business_form", str),
    WAGES: ("company_wages", Decimal),
}


def income_thresholds():
    """Every limit on income in the screen's tables. The net limit applies to income after the standard deduction
    is taken off, so the matching amount of income is the net limit plus that deduction."""
    amounts = sorted(set(screener.GROSS_LIMIT.values())
                     | {v + screener.STANDARD_DEDUCTION for v in screener.NET_LIMIT.values()})
    return [{"comparison": "at most", "amount": str(a)} for a in amounts]


DECLARED = {
    REGION: {"name": REGION, "takes": "one of", "values": list(screener.REGIONS_WITH_TABLES) + ["islands"]},
    SIZE: {"name": SIZE, "takes": "one of", "values": [str(n) for n in sorted(screener.GROSS_LIMIT)]},
    INCOME: {"name": INCOME, "takes": "an amount", "unit": "dollar", "thresholds": income_thresholds()},
    ELDERLY: {"name": ELDERLY, "takes": "so or not so"},
    DISABILITY: {"name": DISABILITY, "takes": "so or not so"},
    MEDICAL: {"name": MEDICAL, "takes": "an amount", "unit": "dollar", "samples": ["0", "300"]},
    SAVINGS: {"name": SAVINGS, "takes": "an amount", "unit": "dollar",
              "thresholds": [{"comparison": "at most", "amount": str(screener.SAVINGS_LIMIT)}]},
    SELF_EMPLOYED: {"name": SELF_EMPLOYED, "takes": "so or not so"},
    FORM: {"name": FORM, "takes": "one of", "values": ["sole trader", "company"]},
    WAGES: {"name": WAGES, "takes": "an amount", "unit": "dollar", "samples": ["800"]},
}


def facts(*names):
    """The declaration of the named facts, or of every fact when none is named."""
    return [DECLARED[n] for n in (names or DECLARED)]


def call(known):
    """The screen's own status and reason for a set of facts, or None where it refuses the profile."""
    profile = screener.Profile(**{FIELDS[name][0]: FIELDS[name][1](value) for name, value in known.items()})
    try:
        return screener.screen(profile)
    except ValueError:
        return None


def decide(known):
    """The screen's status for a set of facts. "undetermined" and a refused profile are returned as "cannot tell"."""
    result = call(known)
    if result is None or result[0] == "undetermined":
        return "cannot tell"
    return result[0]
