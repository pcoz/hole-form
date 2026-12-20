"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The program that the checks of this folder are run on. It screens households for an invented food grant. It has the
usual parts of such a program: a profile with optional fields, tables of limits and a function that returns a status
and a reason. It makes no use of hole-form. README.md in this folder describes how it is checked.

Its rules, as its documentation would describe them:

- A household passes when its monthly income is at or under the gross limit for its size.
- A household with a member who is 60 or over, or disabled, skips the gross test and takes a net test instead:
  income less a standard deduction and less medical costs above a floor, against the net limit. Such a household
  also has a limit on savings.
- A person who runs a company is assessed on the wages the company pays them.
- The islands region has tables of its own, which this screen does not hold yet.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

GROSS_LIMIT = {1: Decimal("1700"), 2: Decimal("2300")}
NET_LIMIT = {1: Decimal("1600"), 2: Decimal("2200")}
STANDARD_DEDUCTION = Decimal("200")
MEDICAL_FLOOR = Decimal("35")
SAVINGS_LIMIT = Decimal("3000")
REGIONS_WITH_TABLES = ("north", "south", "east")


@dataclass
class Profile:
    """What the intake form collects. A field that was not stated is None."""
    region: Optional[str] = None
    household_size: Optional[int] = None
    monthly_income: Optional[Decimal] = None
    elderly_or_disabled: Optional[bool] = None
    has_disability: Optional[bool] = None
    medical_costs: Optional[Decimal] = None
    savings: Optional[Decimal] = None
    self_employed: Optional[bool] = None
    business_form: Optional[str] = None
    company_wages: Optional[Decimal] = None


def screen(p):
    """The status of a household and the reason for it."""
    if p.region is None or p.household_size is None or p.monthly_income is None:
        raise ValueError("the region, the household size and the monthly income are required")
    if p.region not in REGIONS_WITH_TABLES:
        return "undetermined", "The islands use separate tables that this screen does not include yet."
    income = p.monthly_income
    if p.business_form == "company" and p.company_wages is not None:
        income = p.company_wages
    if not p.elderly_or_disabled:
        limit = GROSS_LIMIT[p.household_size]
        if income <= limit:
            return "likely_eligible", "Monthly income %s is within the %s gross limit." % (income, limit)
        return "likely_ineligible", "Monthly income %s is above the %s gross limit." % (income, limit)
    if p.savings is not None and p.savings > SAVINGS_LIMIT:
        return "likely_ineligible", "Savings %s are above the %s limit." % (p.savings, SAVINGS_LIMIT)
    medical = max(Decimal(0), (p.medical_costs or Decimal(0)) - MEDICAL_FLOOR)
    net = income - STANDARD_DEDUCTION - medical
    limit = NET_LIMIT[p.household_size]
    if net <= limit:
        return "likely_eligible", "Net income %s is within the %s net limit." % (net, limit)
    return "likely_ineligible", "Net income %s is above the %s net limit." % (net, limit)
