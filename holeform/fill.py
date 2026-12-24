"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Fillers and fillings (specification 2): the proposal, the filler, the life of a proposal, and the gates of 2.4.

A person, a program or a language model may propose. The engine decides whether to accept. The package carries the
proposal to the engine, applies the gates, and writes the record. It reads three fields of a proposal: for, returns
and content. It copies the filler (by) and the cost into the record as the proposer's own statements, and lists
every other field as ignored. A proposal outside the contract is recorded as "cannot tell" with its reason. The
engine receives no value from it, and it closes no hole.

A choice between two courses. A program may only point to a listed one, and what it offers waits for the decider. The
decider's own choice needs no confirmation:

>>> hole = form.finish({
...     "form": "hole/1", "kind": "choice", "about": ["the boiler"], "case": None,
...     "in": [{"piece": "repairs", "version": "1", "fingerprint": form.fingerprint("repairs 1")}],
...     "blocks": [{"question": "What is done?", "stands": "open"}], "for_whom": "decider", "owner": None,
...     "position": [1], "matter": "the boiler", "allowed_by": [], "decider": "Dana Levi",
...     "between": [{"option": o, "text": o, "leads_to": [], "bears_on": []} for o in ("repair", "replace")]})
>>> program = {"role": "proposer", "what": "model", "name": "a program", "version": "1"}
>>> proposal = {"form": "proposal/1", "for": hole["key"], "returns": "choice", "by": program, "cost": None,
...             "content": {"option": "sell the flat", "why": None}}
>>> read_proposal(proposal, hole, [hole["key"]])["cannot_tell"]
'the option is not one of the listed courses'
>>> needs_confirmation(hole, "choice", program)
True
>>> needs_confirmation(hole, "choice", {"role": "decider", "what": "person", "name": "Dana Levi", "version": None})
False
"""
from . import LIMITS, form, harness, times, words

PROPOSAL = "proposal/1"
RETURNS = ("value", "function", "definition", "statement", "choice", "repair", "cannot tell")
ROLES = ("owner", "holder of the case", "developer", "decider", "proposer")
WHAT = ("person", "function", "source", "model")
READ = ("form", "for", "returns", "content", "by", "cost")
STATES = ("proposed", "checked", "refused", "accepted", "confirmed", "in use", "withdrawn")
STEPS = {"proposed": ("checked",), "checked": ("refused", "accepted"), "accepted": ("confirmed", "in use"),
         "confirmed": ("in use",), "in use": ("withdrawn",), "refused": (), "withdrawn": ()}
CONTRACT_WORDS = ("A proposal returns one of the returns that the hole's kind admits, with its content. A proposer "
                  "that cannot supply it returns cannot tell and says in words what is missing. Any other answer is "
                  "recorded as cannot tell, and the engine receives no value from it. A proposal cannot state that "
                  "nothing is to be supplied. A named person must confirm every rule, choice, repair, grade 3 "
                  "definition and function registration, and every fact that does not come from the holder of the "
                  "case or a named source. A choice between courses made by the decider as a named person needs no "
                  "further confirmation.")


class StepError(ValueError):
    pass


def admissible(hole):
    """The returns admissible for the hole (specification 2.3), "cannot tell" beside them always."""
    kind = hole["kind"]
    if kind == "missing fact":
        out = ["value"]
    elif kind == "missing computation":
        out = {1: [], 2: ["function"], 3: ["definition"]}[hole["grade"]]
    elif kind == "missing rule":
        out = ["statement"] + (["choice"] if hole["choice"] is not None else [])
    elif kind == "choice":
        out = ["choice"]
    else:
        out = ["repair"]
    return out + ["cannot tell"]


def _named(by):
    return isinstance(by, dict) and isinstance(by.get("name"), str) and bool(by["name"].strip())


def filler_faults(by):
    if not isinstance(by, dict):
        return "the filler is not given"
    if by.get("role") not in ROLES:
        return "the filler's role is not one of %s" % ", ".join(ROLES)
    if by.get("what") not in WHAT:
        return "the filler's what is not one of %s" % ", ".join(WHAT)
    if not isinstance(by.get("name"), str):
        return "the filler has no name"
    if by.get("version") is not None and not isinstance(by.get("version"), str):
        return "the filler's version is not a string"
    return None


def by_the_decider(hole, by):
    """Whether the filler is the decider of a choice as a named person: the person the hole names, where it names one
    (specification 2.4)."""
    if not (isinstance(by, dict) and by.get("role") == "decider" and by.get("what") == "person" and _named(by)):
        return False
    return hole.get("decider") is None or by["name"] == hole["decider"]


def needs_confirmation(hole, returns, by):
    """Specification 2.4: what always needs a person's confirmation, and what never does."""
    if hole["kind"] == "choice":
        return not by_the_decider(hole, by)
    if returns == "value":
        from_holder = by.get("role") == "holder of the case" and by.get("what") == "person" and _named(by)
        named_source = by.get("what") == "source" and _named(by)
        return not (from_holder or named_source)
    return True


def confirmer(hole, returns, content):
    """The role whose named person confirms a filling of this hole."""
    if hole["kind"] == "choice":
        return "decider"
    if returns == "value":
        return "holder of the case"
    if returns == "function":
        return "developer"
    if returns == "repair" and isinstance(content, int) and not isinstance(content, bool):
        member = hole["repairs"][content]["member"]
        return "holder of the case" if member["what"] in ("particular", "report") else "owner"
    return "owner"


def may_propose(hole, returns, by, content):
    """Specification 2.2: who may propose for each kind. None, or the reason the proposer may not."""
    role, what = by["role"], by["what"]
    model = what == "model"
    kind = hole["kind"]
    if kind == "missing fact":
        if role == "holder of the case" and what == "person":
            return None
        if what == "source" or model:
            return None
        return "a fact is proposed by the holder of the case, a source or a model"
    if kind == "missing computation":
        g = hole["grade"]
        if g == 1:
            return "nobody proposes for a grade 1 computation, because the checked component works it out"
        if g == 2:
            if (role == "developer" and what == "person") or model:
                return None
            return "a function is proposed by a developer or a model"
        if (role == "owner" and what == "person") or model:
            return None
        return "a definition is proposed by the owner, or drafted by a model"
    if kind in ("missing rule", "choice"):
        return None
    # A clash.
    index = isinstance(content, int) and not isinstance(content, bool)
    if model:
        return None if index else "a model may only point to one of the listed repairs"
    if role == "owner" and what == "person":
        return None
    if role == "holder of the case" and what == "person":
        if index and isinstance(hole["repairs"], list) and 0 <= content < len(hole["repairs"]) \
                and hole["repairs"][content]["member"]["what"] in ("particular", "report"):
            return None
        return "the holder of the case proposes repairs only of a particular or a report"
    return "a repair is proposed by the owner of a member or by the holder of the case for a particular"


def _has_float(obj):
    if isinstance(obj, float):
        return True
    if isinstance(obj, dict):
        return any(_has_float(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_has_float(v) for v in obj)
    return False


def read_proposal(proposal, hole, open_keys):
    """Read a proposal against its hole: a dict with returns, content, by, cost, ignored, and cannot_tell (a reason,
    or None where the proposal is within the contract)."""
    out = {"returns": "cannot tell", "content": None, "by": None, "cost": None, "ignored": [], "cannot_tell": None}

    def ct(reason):
        out["returns"], out["cannot_tell"] = "cannot tell", reason
        return out

    if proposal is None:
        return ct("no return")
    if not isinstance(proposal, dict):
        return ct("what came back is not a proposal")
    out["ignored"] = sorted(k for k in proposal if isinstance(k, str) and k not in READ)
    by = proposal.get("by")
    out["by"] = by if isinstance(by, dict) else None
    if any(_has_float(proposal.get(k)) for k in ("for", "returns", "content", "by", "cost")):
        out["by"] = None
        return ct("a float where an exact number is wanted")
    out["cost"] = proposal.get("cost")
    if proposal.get("form") != PROPOSAL:
        return ct('the form is not "%s"' % PROPOSAL)
    f = filler_faults(by)
    if f:
        return ct(f)
    if proposal.get("for") != hole["key"] or hole["key"] not in open_keys:
        return ct("a proposal for a key that is not open")
    returns = proposal.get("returns")
    if returns not in RETURNS:
        return ct("the returns %s is not in the table" % words.q(str(returns)))
    content = proposal.get("content")
    if returns == "function" and hole["kind"] == "missing computation" and hole["grade"] == 3:
        out["returns"] = returns
        out["content"] = None
        return out  # refused unread at the gate
    if returns not in admissible(hole):
        return ct("the returns %s is not admissible for a %s" % (words.q(returns), hole["kind"]))
    out["returns"] = returns
    if returns == "cannot tell":
        out["content"] = content if isinstance(content, str) else None
        return ct("the filler cannot tell: %s" % (content if isinstance(content, str) and content.strip()
                                                  else "it said nothing of what is missing"))
    if returns == "value":
        if not isinstance(content, dict) or "value" not in content:
            return ct("a value is given as an object with its value")
        v = content["value"]
        if hole["takes"] == "an amount":
            if not isinstance(v, str) or harness.amount(v) is None:
                return ct("an amount is an exact number written as a string")
        elif v not in hole["values"]:
            return ct("the value %s is not among the hole's values" % words.q(str(v)))
        for s in ("source", "firmness"):
            if s in content and not isinstance(content[s], str):
                return ct("the %s is not words" % s)
        why = _time_of_value(hole, content)
        if why:
            return ct(why)
    if returns == "function":
        if not isinstance(content, dict) or not callable(content.get("callable")) \
                or not isinstance(content.get("name"), str) or not isinstance(content.get("version"), str):
            return ct("a function is given with its callable, name and version")
    if returns == "choice" and hole["kind"] == "choice":
        if not (isinstance(content, dict) and set(content) == {"option", "why"}
                and (content["why"] is None or isinstance(content["why"], str))):
            return ct('a choice is given as {"option": the name of a listed course, "why": words or null}')
        if content["option"] not in [o["option"] for o in hole["between"]]:
            return ct("the option is not one of the listed courses")
    elif returns == "choice":
        values = [r["value"] for r in hole["choice"]["readings"]]
        if content not in values:
            return ct("the choice is not one of the listed readings")
    if returns == "repair":
        if isinstance(content, bool) or not (isinstance(content, int) or (isinstance(content, dict)
                                                                          and set(content) == {"statement"})):
            return ct("a repair is one of the listed repairs by its place, or a replacement statement")
        if isinstance(content, int) and not (isinstance(hole["repairs"], list)
                                             and 0 <= content < len(hole["repairs"])):
            return ct("the repair named by its place is not in the list")
    out["content"] = content
    return out


def _time_of_value(hole, content):
    """The fault of the time a proposed value says it is true of, or None (specification 2.3). A value for a hole with
    true_of or good_for says it: "at", or for a throughout hole "from" and "until"."""
    t = times.time_of(hole)
    if t is None or (t["true_of"] is None and t["good_for"] is None):
        return None
    form_ = next(iter(t["true_of"])) if t["true_of"] is not None else "at"
    own = times.notation_of(hole)
    ends = ("from", "until") if form_ == "throughout" else ("at",)
    for e in ends:
        if e not in content:
            return "the value does not say the time it is true of (%s)" % words.join(ends)
        n = times.notation(content[e])
        if n is None:
            return "the time the value is true of (%s) is not a real date or time" % e
        if own is not None and n != own:
            return "the time the value is true of is not in the hole's notation"
        if own is None and n == times.DATE and t["good_for"]["unit"] not in times.DATE_UNITS:
            return "the time the value is true of is a date, and the hole counts in %s" % plural_unit(t)
    if form_ == "throughout":
        if times.compare(content["from"], content["until"]) > 0:
            return "the value's from is after its until"
    span = t["true_of"][form_] if t["true_of"] is not None else None
    if form_ == "at" and t["true_of"] is not None and times.compare(content["at"], span) != 0:
        return "the value is true of %s, and the hole asks for %s" % (content["at"], span)
    if form_ == "within" and not (times.compare(span["from"], content["at"]) <= 0
                                  and times.compare(content["at"], span["until"]) <= 0):
        return "the value is true of %s, outside the span from %s until %s" % (content["at"], span["from"],
                                                                               span["until"])
    if form_ == "throughout" and not (times.compare(content["from"], span["from"]) <= 0
                                      and times.compare(span["until"], content["until"]) <= 0):
        return "the value is true from %s until %s, which does not cover the span from %s until %s" % (
            content["from"], content["until"], span["from"], span["until"])
    return None


def plural_unit(t):
    return words.plural(t["good_for"]["unit"])


def true_of_value(hole, content):
    """The time a proposed value is true of, as the ledger records it: {"at"} or {"from", "until"}; None where the hole
    asks for no time of its value."""
    t = times.time_of(hole)
    if t is None or (t["true_of"] is None and t["good_for"] is None) or not isinstance(content, dict):
        return None
    if t["true_of"] is not None and "throughout" in t["true_of"]:
        return {"from": content["from"], "until": content["until"]}
    return {"at": content["at"]}


def recordable(returns, content):
    """The content as the ledger keeps it: a function by its name, version and source fingerprint."""
    if returns == "function" and isinstance(content, dict):
        return {"name": content.get("name"), "version": content.get("version"),
                "fingerprint": harness.source_fingerprint(content.get("callable"))}
    return content


class Life:
    """The life of one proposal (specification 2.1). Every step not in the table is refused."""

    def __init__(self, hole, returns, needs_confirmation, ledger=None, filling=None, content=None, by=None):
        self.hole = hole
        self.returns = returns
        self.needs_confirmation = needs_confirmation
        self.ledger = ledger
        self.filling = filling
        self.content = content
        self.by = by
        self.state = "proposed"
        self.confirmed_by = None
        self.reason = None
        self.cannot_tell = False
        self.notice = ""
        self.harness = None

    @property
    def in_force(self):
        if self.state not in ("accepted", "confirmed", "in use"):
            return False
        return self.confirmed_by is not None or not self.needs_confirmation

    def step(self, to, by=None):
        if to not in STEPS.get(self.state, ()):
            raise StepError("A proposal cannot go from %s to %s." % (self.state, to))
        if to == "confirmed":
            want = confirmer(self.hole, self.returns, self.content)
            if not _named(by) or not isinstance(by, dict) or by.get("role") not in form.PARTIES:
                raise StepError("A confirmation needs a named person in one of the roles %s." % ", ".join(
                    form.PARTIES))
            if by["role"] != want:
                raise StepError("This filling is confirmed by the %s. The %s cannot confirm it." % (want, by["role"]))
            if want == "decider" and self.hole.get("decider") is not None and by["name"] != self.hole["decider"]:
                raise StepError("This choice is confirmed by the decider the hole names, %s." % self.hole["decider"])
            self.confirmed_by = {"role": by["role"], "name": by["name"]}
        if to == "in use" and self.needs_confirmation and self.confirmed_by is None:
            raise StepError("This filling waits for a named person's confirmation before it is in use.")
        if to == "withdrawn" and not _named(by):
            raise StepError("A withdrawal names the person who withdraws.")
        self.state = to

    def confirm(self, by, when):
        self.step("confirmed", by)
        if self.ledger is not None:
            self.ledger.append(entry="confirmed", filling=self.filling, hole=self.hole,
                               confirmed_by=self.confirmed_by, when=when)

    def use(self, when):
        self.step("in use")
        if self.ledger is not None:
            self.ledger.append(entry="in use", filling=self.filling, hole=self.hole, when=when)

    def withdraw(self, by, when):
        """Withdraw the filling; returns the keys that must reopen (specification 4.3)."""
        self.step("withdrawn", by)
        if self.ledger is not None:
            return self.ledger.withdraw(self.filling, by, when)
        return []


class Desk:
    """Takes proposals to the engine through the gates, and writes every step to the ledger."""

    def __init__(self, engine, ledger, time_limit=5, run_unexpected=True, isolate=True):
        self.engine = engine
        self.ledger = ledger
        self.time_limit = time_limit
        self.run_unexpected = run_unexpected
        self.isolate = isolate
        d = engine.describe()
        self.engine_name, self.engine_version = d.get("name"), d.get("version")
        self.internal = list(d.get("internal_patterns") or [])

    def versions(self, hole):
        from . import RELEASE
        return {"pieces": hole["in"], "release": RELEASE, "engine": self.engine_version}

    def offered(self, hole):
        """What a proposer is given (specification 2.3): the hole as data, the sentence to its addressee, the list of
        what was refused and why, and the contract. The proposer is given nothing else of the piece's working."""
        who = hole["for_whom"]
        if hole["kind"] == "missing computation" and hole["grade"] == 2:
            who = "developer"
        return {"hole": hole, "said": hole["said"][who], "refused": self.ledger.refusals(hole["key"]),
                "contract": CONTRACT_WORDS}

    def offer(self, source, hole, open_keys, when, before=None, after=None, on=None):
        """Carry one proposal (a dict, or a callable given what is offered) through the gates; returns its Life.

        For a hole that carries time the present moment is when for a hole in dates and times, and on, a calendar
        date, for a hole in dates (specification 2.4). A hole in dates offered without on raises times.TimeError.

        >>> from holeform import find
        >>> wanted = {"from": None, "until": "2027-03-05", "at_close": "lapses", "if_unfilled": []}
        >>> hole = find.facts(lambda f: {"so": "yes", "not so": "no"}.get(f.get("it is paid")),
        ...                   [{"name": "it is paid", "takes": "so or not so"}], "Is it sent?", piece="dispatch",
        ...                   time={"it is paid": {"wanted": wanted, "true_of": None, "good_for": None}})["holes"][0]
        >>> class Engine:
        ...     def describe(self):
        ...         return {"name": "dispatch", "version": "1", "internal_patterns": [], "statement_form": "words"}
        ...     def check_value(self, hole, value):
        ...         return {"closes": True, "clash": None}
        >>> from holeform import record
        >>> bank = {"role": "holder of the case", "what": "source", "name": "the bank", "version": None}
        >>> paid = {"form": "proposal/1", "for": hole["key"], "returns": "value", "by": bank, "cost": None,
        ...         "content": {"value": "so", "source": "the bank"}}
        >>> desk = Desk(Engine(), record.Ledger(), isolate=False)
        >>> for day in ("2027-03-05", "2027-03-06"):
        ...     life = desk.offer(paid, hole, [hole["key"]], day + "T09:00:00Z", on=day)
        ...     print(life.state, life.reason)
        accepted None
        refused the hole lapsed when its span closed at 2027-03-05
        """
        form.check(hole, self.internal)
        timed = times.time_of(hole) is not None
        if timed:
            own = times.notation_of(hole)
            if own == times.DATE and on is None:
                raise times.TimeError("The hole is in dates, and the present date was not given (on). The package "
                                      "does not read the clock.")
            if on is not None and times.notation(on) != times.DATE:
                raise times.TimeError("The present date on is %r, which is not a calendar date (YYYY-MM-DD)." % (on,))
        if callable(source):
            status, value = harness.guarded(source, self.offered(hole), self.time_limit, self.isolate)
            if status == "returned":
                proposal, pre = value, None
            elif status == "raised":
                proposal, pre = None, "the proposer raised %s" % value
            else:
                proposal, pre = None, "the proposer gave nothing within its time: %s" % value
        else:
            proposal, pre = source, None
        r = read_proposal(proposal, hole, open_keys) if pre is None else {
            "returns": "cannot tell", "content": None, "by": None, "cost": None, "ignored": [], "cannot_tell": pre}
        by = r["by"] if r["by"] is not None and filler_faults(r["by"]) is None else \
            {"role": "proposer", "what": "model", "name": "unknown", "version": None}
        n = self.ledger.append(entry="proposed", hole=hole, content={"returns": r["returns"],
                                                                     "content": recordable(r["returns"], r["content"])},
                               proposed_by=by, when=when, versions=self.versions(hole), ignored=r["ignored"],
                               cost=r["cost"])
        life = Life(hole, r["returns"], True, self.ledger, n, r["content"], by)
        life.step("checked")
        if r["cannot_tell"]:
            life.cannot_tell = True
            return self._refuse(life, when, r["cannot_tell"], entry="cannot tell")
        returns, content = r["returns"], r["content"]
        why = may_propose(hole, returns, by, content)
        if returns == "function" and hole["kind"] == "missing computation" and hole["grade"] == 3:
            why = "a function offered for a grade 3 hole is refused unread, because the owner has to define the " \
                  "thing first"
        if why:
            return self._refuse(life, when, why)
        stands, tof, good = None, None, None
        if timed:
            now = on if times.notation_of(hole) == times.DATE else when
            stands = times.standing(hole, now)
            w = hole["time"]["wanted"]
            if stands == "not yet wanted":
                return self._refuse(life, when, "the hole is not yet wanted: it is wanted from %s" % w["from"])
            if stands == "lapsed":
                return self._refuse(life, when, "the hole lapsed when its span closed at %s" % w["until"])
            tof = true_of_value(hole, content) if returns == "value" else None
            if tof is not None:
                good = times.good_until(hole, tof.get("until", tof.get("at")))
                if good is not None:
                    present = on if times.notation(good) == times.DATE else when
                    if present is None:
                        raise times.TimeError("The value is true of a date, and the present date was not given "
                                              "(on). The package does not read the clock.")
                    if times.compare(present, good) > 0:
                        return self._refuse(life, when, "the value was good until %s, which has passed" % good)
        life.needs_confirmation = needs_confirmation(hole, returns, by)
        check, harness_fp = None, None
        if returns == "value":
            missing = [s for s in hole["standing_wanted"] if not (isinstance(content.get(s), str)
                                                                  and content[s].strip())]
            if missing:
                return self._refuse(life, when, "the value comes without its %s" % words.join(missing))
            verdict = self.engine.check_value(hole, content["value"])
            ok = isinstance(verdict, dict) and verdict.get("closes") is True and verdict.get("clash") is None
            check = "the value closes the hole and makes no clash"
            if not ok:
                return self._refuse(life, when, self._engine_no(verdict, "closes", "clash"))
        elif returns == "function":
            report = harness.run(hole, content, self.engine, self.time_limit, self.run_unexpected, self.isolate)
            life.harness = report
            harness_fp = form.fingerprint(report)
            if not report["passed"]:
                return self._refuse(life, when, report["first_failure"]["said"], harness_fp=harness_fp)
            check = "the harness passed: every case and the checks %s" % words.join(
                [c["check"] for c in report["checks"]])
        elif returns in ("definition", "statement", "choice"):
            if returns == "definition" and not (isinstance(content, dict) and (
                    set(content) == {"equation"} and content["equation"] not in (None, "", [], {})
                    or set(content) == {"words"} and isinstance(content["words"], str) and content["words"].strip())):
                return self._refuse(life, when, "a definition is an equation in the declared form, or words")
            if returns == "statement" and not ((isinstance(content, str) and content.strip())
                                               or (isinstance(content, dict) and content)):
                return self._refuse(life, when, "the statement is empty")
            if returns == "choice" and hole["kind"] == "choice":
                verdict = self.engine.check_statement(hole, {"choice": content["option"]})
            else:
                verdict = self.engine.check_statement(hole, {"choice": content} if returns == "choice" else content)
            ok = isinstance(verdict, dict) and verdict.get("closes") is True and verdict.get("clashes") == []
            check = "it closes the hole and clashes with nothing"
            if not ok:
                return self._refuse(life, when, self._engine_no(verdict, "closes", "clashes"))
        else:  # repair
            repair = hole["repairs"][content] if isinstance(content, int) else content
            verdict = self.engine.check_repair(hole, repair)
            ok = isinstance(verdict, dict) and verdict.get("resolved") is True and verdict.get("clashes") == []
            check = "the clash is gone and no new clash appears"
            if not ok:
                return self._refuse(life, when, self._engine_no(verdict, "resolved", "clashes"))
        closes, opens = [hole["key"]], []
        if before is not None and after is not None:
            from . import record
            closes, opens = record.closes_opens(before, after)
        self.ledger.append(entry="accepted", filling=n, hole=hole, when=when, accepted_by={
            "engine": self.engine_name, "version": self.engine_version, "check": check,
            "confirmation": "required" if life.needs_confirmation else "not required"},
            harness=harness_fp, closes=closes, opens=opens,
            time={"standing": stands, "true_of": tof, "good_until": good} if timed else None)
        life.step("accepted")
        life.notice = " ".join(["Accepted: %s." % check, "Acceptance means that the filling closes the hole and "
                                "clashes with nothing the engine holds."]
                               + list(LIMITS)
                               + (["It waits for the confirmation of a named %s." % confirmer(hole, returns, content)]
                                  if life.needs_confirmation else [])
                               + (["It came late: the span in which it was wanted closed at %s." %
                                   hole["time"]["wanted"]["until"]] if stands == "late" else []))
        return life

    def _engine_no(self, verdict, yes, clash):
        if not isinstance(verdict, dict):
            return "the engine's answer was not of the form"
        if verdict.get(clash):
            return "the engine found a clash"
        why = verdict.get("why")
        return "the engine found that it does not close the hole" + (": %s" % why if isinstance(why, str) else "")

    def _refuse(self, life, when, reason, entry="refused", harness_fp=None):
        life.reason = reason
        self.ledger.append(entry=entry, filling=life.filling, hole=life.hole, when=when, reason=reason,
                           harness=harness_fp)
        life.step("refused")
        return life

