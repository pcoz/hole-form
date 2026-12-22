"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Shared helpers of the tests of time in a hole and of a choice: a missing fact and other holes with a given time, and a
well-formed choice, each as an engine gives it (before finish() adds key and said).
"""
import copy

import support

Q1 = "Is the deposit to be returned in full?"
Q2 = "May the landlord keep part of the deposit?"
PIECE = {"piece": "tenancy-deposit", "version": "3",
         "fingerprint": "sha256:11786ca277261e99e730c3fbb7de2b6bc1e4c32b28eb46a003d40d7084f917b3"}
CASE = {"name": "Flat 4, Elm Road",
        "fingerprint": "sha256:a0b6521a67849d391440f2f0c18f05876efa8bdd548663525c91c19936b6f1fa"}
ALLOWED = [{"piece": "tenancy-deposit", "number": 9,
            "text": "The deposit is returned by bank transfer or by cheque."}]


def wanted(frm=None, until=None, at_close="stays wanted", if_unfilled=None):
    return {"from": frm, "until": until, "at_close": at_close, "if_unfilled": if_unfilled}


def time(wanted_=None, true_of=None, good_for=None):
    return {"wanted": wanted_, "true_of": true_of, "good_for": good_for}


def with_time(raw, t):
    out = copy.deepcopy(raw)
    if t is not None:
        out["time"] = copy.deepcopy(t)
    return out


def fact(t=None):
    """The fixture fact "the tenant gave written notice", with the time t where it is given."""
    return with_time(support.raw_hole("fact-written-notice.json"), t)


def lapse_row(question=Q1, outcome="no", holds="firmly"):
    return {"question": question, "outcome": outcome, "holds": holds}


def choice(options=("bank transfer", "cheque"), matter="the way the deposit is returned", decider="Noa Levi",
           t=None, for_whom="decider", about=None, leads_to=None):
    """A well-formed choice between the given options."""
    between = []
    for i, name in enumerate(options):
        between.append({
            "option": name, "text": "The deposit is returned by %s." % name,
            "leads_to": leads_to if leads_to is not None else [
                {"question": Q1, "outcome": "yes" if i == 0 else "yes, a week later", "holds": "firmly"}],
            "bears_on": [{"what": "days to arrive", "value": str(1 + 4 * i)}]})
    raw = {"form": "hole/1", "kind": "choice", "about": about if about is not None else [matter], "in": [PIECE],
           "case": CASE, "blocks": [{"question": Q1, "stands": "open"}], "for_whom": for_whom, "owner": "Dana Levi",
           "position": [9], "matter": matter, "between": between, "allowed_by": copy.deepcopy(ALLOWED),
           "decider": decider}
    return with_time(raw, t)
