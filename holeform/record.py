"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The record (specification 4). There is one append-only ledger of fillings for each piece, or for each piece and case
where the fillings belong to a case, kept as JSON lines. What a filling closed and opened is the difference of two
hole sets the engine supplies. When a filling is withdrawn, the ledger states which holes should reopen, and
check_reopening() compares that statement with what the engine finds.

Nothing is deleted. The caller passes in every time and the package does not read the clock, so a ledger can be
reproduced byte for byte.

A filling of a hole that carries time records on its accepted entry the time it is true of and until when it is good.
expire() closes the fillings that have gone stale, and lapse() records that a hole's span closed with no filling
(specification 4.4).

The accepted and the lapsed entry of a hole that carries meanwhile keep a copy of it, so that the record shows what
stood when the matter was settled (specification 4.1).
"""
import copy
import datetime
import os
import re

from . import RELEASE, form, times

ENTRIES = ("proposed", "refused", "accepted", "confirmed", "in use", "withdrawn", "cannot tell", "expired", "lapsed")
FIELDS = ("form", "entry", "filling", "hole", "kind", "content", "proposed_by", "accepted_by", "confirmed_by",
          "withdrawn_by",
          "when", "versions", "harness", "closes", "opens", "ignored", "cost", "reason")
WHEN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
# Which entry may follow which, for one filling (specification 2.1 as the ledger writes it).
NEXT = {None: ("proposed",), "proposed": ("refused", "accepted", "cannot tell"),
        "accepted": ("confirmed", "in use", "expired"), "confirmed": ("in use", "expired"),
        "in use": ("withdrawn", "expired"), "refused": (), "cannot tell": (), "withdrawn": (), "expired": ()}


class LedgerError(ValueError):
    pass


def closes_opens(before, after):
    """The keys present before and absent after (closes), and the reverse (opens), each in its set's order."""
    kb = [h["key"] for h in before["holes"]]
    ka = [h["key"] for h in after["holes"]]
    sa, sb = set(ka), set(kb)
    return [k for k in kb if k not in sa], [k for k in ka if k not in sb]


def check_reopening(stated, before, after):
    """Compare the holes an engine found again after a withdrawal with the keys the ledger stated.

    before: the set with the filling in force; after: the set found again without it. The reopened keys must equal
    the stated keys, and no other key may change. A difference names the keys.
    """
    closed, reopened = closes_opens(before, after)
    st = set(stated)
    too_many = [k for k in reopened if k not in st]
    too_few = [k for k in stated if k not in set(reopened)]
    parts = []
    if too_many:
        parts.append("The engine reopened %d key%s the ledger did not state: %s." % (
            len(too_many), "" if len(too_many) == 1 else "s", ", ".join(too_many)))
    if too_few:
        parts.append("The ledger stated %d key%s that the engine did not reopen: %s." % (
            len(too_few), "" if len(too_few) == 1 else "s", ", ".join(too_few)))
    if closed:
        parts.append("Withdrawing the filling also closed %d key%s: %s. No other key may change when a filling is "
                     "withdrawn." % (len(closed), "" if len(closed) == 1 else "s", ", ".join(closed)))
    agrees = not parts
    if agrees:
        parts.append("The holes that reopened are the holes the ledger stated.")
    else:
        parts.insert(0, "The engine or the ledger is at fault.")
    return {"agrees": agrees, "too many": too_many, "too few": too_few, "closed": closed, "said": " ".join(parts)}


def utc(instant):
    """A date and time written in UTC, as YYYY-MM-DDTHH:MM:SSZ."""
    _, moment, _ = times.parse(instant)
    day, sec = divmod(moment, 86400)
    d = datetime.date.fromordinal(day)
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (d.year, d.month, d.day, sec // 3600, sec % 3600 // 60, sec % 60)


class Ledger:
    """An append-only ledger. With a path, each entry is also appended to the file as one line of canonical JSON."""

    def __init__(self, path=None):
        self.path = path
        self.entries = []
        self._state = {}
        if path and os.path.exists(path):
            with open(path, "rb") as f:
                for line in f.read().split(b"\n"):
                    if line:
                        self._take(form.parse(line))

    # -- writing --------------------------------------------------------------------------------------------
    def _take(self, e):
        n = len(self.entries) + 1
        filling = e["filling"]
        if e["entry"] == "lapsed":
            if filling is not None:
                raise LedgerError("A lapsed entry is of a hole with no filling: entry %d names filling %s." % (
                    n, filling))
            self.entries.append(e)
            return n
        prev = self._state.get(filling)
        if e["entry"] == "proposed":
            if filling != n:
                raise LedgerError("A proposed entry is its own filling: entry %d names filling %s." % (n, filling))
            prev = None
        elif filling not in self._state:
            raise LedgerError("Entry %d names filling %s, which was never proposed." % (n, filling))
        if e["entry"] not in NEXT[prev]:
            raise LedgerError("A %s entry cannot follow %s for filling %s." % (
                e["entry"], "nothing" if prev is None else "a %s entry" % prev, filling))
        self._state[filling] = e["entry"]
        self.entries.append(e)
        return n

    def append(self, entry, hole, when, filling=None, content=None, proposed_by=None, accepted_by=None,
               confirmed_by=None, withdrawn_by=None, versions=None, harness=None, closes=(), opens=(), ignored=(),
               cost=None, reason=None, time=None):
        """Append one entry and return its filling's number (the line of its proposed entry, from 1).

        hole is the hole as it stood; for later entries of a filling it may be None, and the proposed entry's
        reference to the hole is carried. A confirmed entry names who confirmed (confirmed_by), a withdrawn entry who
        withdrew (withdrawn_by); each is {"role", "name"} and null on every other entry. time, where given, is written
        as the field time of the entry; an entry without it has the fields it had before time existed. A lapsed entry
        names its hole and no filling. An accepted or a lapsed entry given a hole that carries meanwhile gets a copy of
        that field.
        """
        if entry not in ENTRIES:
            raise LedgerError("The entry %r is not one of %s." % (entry, ", ".join(ENTRIES)))
        if not (isinstance(when, str) and WHEN.match(when)):
            raise LedgerError("The time %r is not UTC to the second (YYYY-MM-DDTHH:MM:SSZ). The caller passes in "
                              "every time." % (when,))
        if entry == "confirmed":
            if not (isinstance(confirmed_by, dict) and isinstance(confirmed_by.get("name"), str)
                    and confirmed_by["name"].strip() and confirmed_by.get("role") in form.PARTIES):
                raise LedgerError("A confirmed entry names a person: a role and a name.")
        if entry == "withdrawn":
            if not (isinstance(withdrawn_by, dict) and isinstance(withdrawn_by.get("name"), str)
                    and withdrawn_by["name"].strip()):
                raise LedgerError("A withdrawn entry names the person who withdrew.")
        if (confirmed_by is not None and entry != "confirmed") or (withdrawn_by is not None and entry != "withdrawn"):
            raise LedgerError("Only a confirmed entry names who confirmed, and only a withdrawn entry who withdrew.")
        n = len(self.entries) + 1
        if entry == "proposed":
            filling = n
        if entry == "lapsed":
            filling = None
            if hole is None:
                raise LedgerError("A lapsed entry names its hole.")
        prev = self.entries[filling - 1] if isinstance(filling, int) and 0 < filling <= len(self.entries) else None
        if hole is None and prev is None:
            raise LedgerError("An entry names its hole, or the filling whose proposed entry names it.")
        if versions is None:
            versions = {"pieces": copy.deepcopy(hole["in"]), "release": RELEASE, "engine": None} if hole is not None \
                else copy.deepcopy(prev["versions"])
        e = {
            "form": "filling/1", "entry": entry, "filling": filling,
            "hole": ({"key": hole["key"], "fingerprint": form.fingerprint(hole)} if hole is not None
                     else copy.deepcopy(prev["hole"])),
            "kind": hole["kind"] if hole is not None else prev["kind"],
            "content": copy.deepcopy(content if content is not None else (prev or {}).get("content")),
            "proposed_by": copy.deepcopy(proposed_by if proposed_by is not None else (prev or {}).get("proposed_by")),
            "accepted_by": copy.deepcopy(accepted_by), "confirmed_by": copy.deepcopy(confirmed_by),
            "withdrawn_by": copy.deepcopy(withdrawn_by), "when": when,
            "versions": copy.deepcopy(versions),
            "harness": harness, "closes": list(closes), "opens": list(opens), "ignored": sorted(ignored),
            "cost": copy.deepcopy(cost), "reason": reason,
        }
        if time is not None:
            e["time"] = copy.deepcopy(time)
        if entry in ("accepted", "lapsed") and hole is not None and "meanwhile" in hole:
            e["meanwhile"] = copy.deepcopy(hole["meanwhile"])
        line = form.canonical(e)  # refuses a float or anything not JSON before anything is written
        self._take(e)
        if self.path:
            with open(self.path, "ab") as f:
                f.write(line + b"\n")
        return filling

    # -- reading --------------------------------------------------------------------------------------------
    def entries_of(self, filling):
        return [e for e in self.entries if e["filling"] == filling]

    def state(self, filling):
        return self._state.get(filling)

    def _accepted(self, filling):
        for e in self.entries_of(filling):
            if e["entry"] == "accepted":
                return e
        return None

    def in_force(self, filling):
        st = self._state.get(filling)
        if st not in ("accepted", "confirmed", "in use"):
            return False
        acc = self._accepted(filling)
        needs = (acc["accepted_by"] or {}).get("confirmation") != "not required"
        confirmed = any(e["entry"] == "confirmed" for e in self.entries_of(filling))
        return confirmed or not needs

    def standing(self):
        """The fillings in force, by number, in the order they were proposed."""
        return [n for n in sorted(self._state) if self.in_force(n)]

    def closes_of(self, filling):
        acc = self._accepted(filling)
        return list(acc["closes"]) if acc else []

    def refusals(self, key):
        """What was refused for a hole and why, to be offered to the next proposer (specification 2.3)."""
        out = []
        for e in self.entries:
            if e["entry"] in ("refused", "cannot tell") and e["hole"]["key"] == key:
                out.append({"content": e["content"], "returns": (e["content"] or {}).get("returns")
                            if isinstance(e["content"], dict) else None,
                            "entry": e["entry"], "reason": e["reason"]})
        return out

    def in_force_for(self, keys):
        """The entries in force among an answer's grounds: those whose fillings closed one of the keys."""
        ks = set(keys)
        return [n for n in self.standing() if ks & set(self.closes_of(n))]

    # -- withdrawal -----------------------------------------------------------------------------------------
    def withdraw(self, filling, by, when):
        """Append a withdrawn entry and return the keys that must reopen.

        Those are the keys the filling closed that no other standing filling also closes, in the filling's order.
        """
        if self._state.get(filling) != "in use":
            raise LedgerError("Filling %s is not in use, so it cannot be withdrawn." % filling)
        if not (isinstance(by, dict) and isinstance(by.get("name"), str) and by["name"].strip()):
            raise LedgerError("A withdrawal names the person who withdraws.")
        closes = self.closes_of(filling)
        others = set()
        for n in self.standing():
            if n != filling:
                others.update(self.closes_of(n))
        stated = [k for k in closes if k not in others]
        self.append(entry="withdrawn", filling=filling, hole=None, when=when,
                    withdrawn_by={"role": by.get("role"), "name": by["name"]},
                    reason="withdrawn; to reopen: %d" % len(stated))
        return stated

    # -- time ---------------------------------------------------------------------------------------------------
    def good_until(self, filling):
        """The last instant at which the filling is good, or None where it has none.

        >>> ledger = Ledger()
        >>> who = {"role": "holder of the case", "name": "the bureau"}
        >>> hole = {"key": "sha256:1", "kind": "missing fact", "in": []}
        >>> n = ledger.append("proposed", hole, "2027-03-03T09:00:00Z", content={}, proposed_by=who)
        >>> _ = ledger.append("accepted", hole, "2027-03-03T09:00:00Z", filling=n, closes=["sha256:1"],
        ...                   accepted_by={"confirmation": "not required"},
        ...                   time={"standing": "wanted", "true_of": {"at": "2027-03-03"}, "good_until": "2027-04-02"})
        >>> ledger.good_until(n)
        '2027-04-02'

        It goes stale after that day, and its hole is to be reopened:

        >>> ledger.expire("2027-04-02", when="2027-04-02T09:00:00Z")
        []
        >>> ledger.expire("2027-04-03", when="2027-04-03T09:00:00Z")
        ['sha256:1']
        """
        acc = self._accepted(filling)
        return ((acc or {}).get("time") or {}).get("good_until")

    def expire(self, at, when=None):
        """Append an expired entry for each filling in force whose good_until is before at, and return the keys to
        reopen, by the rule of a withdrawal (specification 4.4).

        at is compared with fillings whose good_until is in its notation; a ledger with fillings in dates and in dates
        and times is expired once with a date and once with a date and time. when is the time of the entries, UTC to
        the second; without it at must be a date and time, and is written in UTC. good_until() has an example."""
        kind = times.check(at)
        when = self._when(at, when)
        out = []
        for n in self.standing():
            good = self.good_until(n)
            if good is None or times.notation(good) != kind or times.compare(good, at) >= 0:
                continue
            closes = self.closes_of(n)
            others = set()
            for m in self.standing():
                if m != n:
                    others.update(self.closes_of(m))
            stated = [k for k in closes if k not in others]
            self.append(entry="expired", filling=n, hole=None, when=when,
                        reason="good until %s; expired at %s; to reopen: %d" % (good, at, len(stated)))
            out += [k for k in stated if k not in out]
        return out

    def lapse(self, hole, at, when=None):
        """Append a lapsed entry for a hole whose span closed at at with "lapses" and no filling in force, once only.
        Returns the entry's line number, or None where nothing was written: the hole has not lapsed at at, a filling
        is in force for it, or its lapse is already recorded. when is as for expire().

        >>> from holeform import find
        >>> wanted = {"from": None, "until": "2027-03-05", "at_close": "lapses", "if_unfilled": []}
        >>> hole = find.facts(lambda f: {"so": "yes", "not so": "no"}.get(f.get("it is paid")),
        ...                   [{"name": "it is paid", "takes": "so or not so"}], "Is it sent?", piece="dispatch",
        ...                   time={"it is paid": {"wanted": wanted, "true_of": None, "good_for": None}})["holes"][0]
        >>> ledger = Ledger()
        >>> [ledger.lapse(hole, day, when="2027-03-06T09:00:00Z") for day in ("2027-03-05", "2027-03-06", "2027-03-06")]
        [None, 1, None]

        The entry keeps a copy of what stood, where the hole said it:

        >>> hole["meanwhile"] = {"what_stands": "the parcel stays here", "kept_by": None, "ground": "bare fact",
        ...                      "stated_in": [], "in_fact": "so", "instead": None, "bears_on": []}
        >>> ledger = Ledger()
        >>> _ = ledger.lapse(hole, "2027-03-06", when="2027-03-06T09:00:00Z")
        >>> ledger.entries[0]["meanwhile"]["what_stands"]
        'the parcel stays here'
        """
        if times.standing(hole, at) != "lapsed":
            return None
        key = hole["key"]
        if any(e["entry"] == "lapsed" and e["hole"]["key"] == key for e in self.entries):
            return None
        for n in self.standing():
            if self.entries[n - 1]["hole"]["key"] == key or key in self.closes_of(n):
                return None
        when = self._when(at, when)
        self.append(entry="lapsed", hole=hole, when=when, time={"at": at},
                    reason="the span closed at %s with no filling in force" % hole["time"]["wanted"]["until"])
        return len(self.entries)

    @staticmethod
    def _when(at, when):
        if when is not None:
            return when
        if times.notation(at) != times.DATE_TIME:
            raise LedgerError("The moment %s is a date, and an entry is written at a time to the second; give when."
                              % at)
        return utc(at)

    def to_be_carried_over(self, current_in):
        """Standing fillings recorded against a piece fingerprint that is no longer the piece's: to be proposed again."""
        now = {p["piece"]: p["fingerprint"] for p in current_in}
        out = []
        for n in self.standing():
            pieces = (self.entries[n - 1]["versions"] or {}).get("pieces") or []
            if any(now.get(p["piece"]) not in (None, p["fingerprint"]) for p in pieces):
                out.append(n)
        return out
