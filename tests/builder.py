"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A builder of holes for the tests of canonical bytes, identity, order, internal identifiers and the record, and the
oracle of identity and order those tests compare with.

Its tables are written from the specification's tables (1.1 to 1.8), not from form.py: it imports nothing of the
package, so that a fault in the package's tables cannot hide in the tests. Its holes are raw, as an engine would give
them (no key, no sentences); the package's finish() adds those. Its own key() and order are worked out apart from the
package, from specification 1.7 and 1.8, so that a test can hold the package's answer against them.
"""
import hashlib
import json
import random

# --- the builder's own tables, written from the specification, not from form.py -----------------------------------

KIND_ORDER = ["clash", "missing rule", "missing computation", "missing fact"]          # specification 1.8, rule 1
ADDRESSEES = ["owner", "holder of the case", "developer"]
STANDS = ["open", "refused", "leaning", "supposed"]
WHERE = ["within a piece", "across pieces", "in the case", "between the case and the piece", "among reports",
         "under a supposition"]
CHECK_NAMES = ["same again", "inputs only", "missing input", "threshold side", "one change", "no clash"]
CONTRACT = {"returns": "one of the hole's returns, with grounds naming the inputs it used",
            "or": "cannot tell, naming what is missing", "never": "a guess"}
IDENTITY = {                                                                            # specification 1.7
    "missing fact": ["thing"],
    "missing computation": ["thing", "grade", "definition"],
    "missing rule": ["target", "unsettled", "choice"],
    "clash": ["members"],
}
COMMON_IDENTITY = ["form", "kind", "in", "case"]

NOUNS = ["tenant", "landlord", "kitchen", "boiler", "garden", "lease", "meter", "window", "carpet", "garage",
         "roof", "stair", "fence", "cellar", "agent", "inventory", "key", "door", "lift", "drain"]
STATES = ["was repaired", "was inspected", "was paid for", "was handed back", "was left clean", "was damaged",
          "was replaced", "was reported", "was shared", "was insured", "was let", "was signed"]
QUESTIONS = ["Is the deposit to be returned in full?", "May the landlord keep part of the deposit?",
             "Is a late fee owed?", "Must the agent refund the fee?", "Is the lease ended?",
             "Is notice valid?", "May the rent be raised?", "Is the tenant liable for the repair?"]
PIECES = ["tenancy-deposit", "letting-standards", "agency-terms", "repair-code"]


def _hex(rnd):
    return "".join(rnd.choice("0123456789abcdef") for _ in range(64))


def canonical(obj):
    """Keys sorted, no white space, UTF-8 kept (specification 1.7), written apart from the package."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def key(hole):
    ident = {f: hole[f] for f in COMMON_IDENTITY}
    if hole["kind"] == "clash":
        reduced = [{f: m[f] for f in ("what", "piece", "number", "text")} for m in hole["members"]]
        ident["members"] = sorted(reduced, key=canonical)
    else:
        for f in IDENTITY[hole["kind"]]:
            ident[f] = hole[f]
    return "sha256:" + hashlib.sha256(canonical(ident)).hexdigest()


def _position_key(position):
    return [(0, e, "") if isinstance(e, int) else (1, 0, e) for e in position]


def order_key(hole):
    """Specification 1.8: kind, then position element by element (an integer before a string), then key as text."""
    return (KIND_ORDER.index(hole["kind"]), _position_key(hole["position"]), hole.get("key") or key(hole))


class Builder:
    def __init__(self, seed, internal_positions=False):
        self.rnd = random.Random(seed)
        self.internal_positions = internal_positions
        self.pieces = [{"piece": p, "version": str(self.rnd.randint(1, 9)), "fingerprint": "sha256:" + _hex(self.rnd)}
                       for p in PIECES]
        self.cases = [None, {"name": "Flat 4, Elm Road", "fingerprint": "sha256:" + _hex(self.rnd)},
                      {"name": None, "fingerprint": "sha256:" + _hex(self.rnd)}]
        self.n = 0

    # phrases and references
    def phrase(self):
        self.n += 1
        return "the %s %s %s" % (self.rnd.choice(NOUNS), self.rnd.choice(STATES), _word_number(self.n))

    def statement(self, piece=None):
        piece = piece or self.rnd.choice(self.pieces)["piece"]
        number = self.rnd.randint(1, 40)
        return {"piece": piece, "number": number, "text": "Statement text %s of %s." % (_word_number(number), piece)}

    def position(self):
        p = [self.rnd.randint(0, 3)]
        if self.rnd.random() < 0.5:
            p.append(self.rnd.randint(0, 3))
        if self.internal_positions:
            p.append(self.rnd.choice(["h%08x" % self.rnd.getrandbits(32), "mem#%d" % self.rnd.randint(1, 999),
                                      "slot:QXZ%d" % self.rnd.randint(1, 99)]))
        elif self.rnd.random() < 0.3:
            p.append(self.rnd.choice(["a", "b"]))
        return p

    def blocks(self, questions, stands=None):
        k = self.rnd.randint(1, min(3, len(questions)))
        chosen = sorted(self.rnd.sample(range(len(questions)), k))
        return [{"question": questions[i], "stands": stands or self.rnd.choice(STANDS)} for i in chosen]

    def common(self, kind, questions, case="any"):
        pieces = self.rnd.sample(self.pieces, self.rnd.choice([1, 1, 1, 2]))
        return {
            "form": "hole/1", "kind": kind, "about": [],
            "in": [dict(p) for p in pieces],
            "case": (self.rnd.choice(self.cases) if case == "any" else case),
            "blocks": self.blocks(questions),
            "for_whom": None, "owner": self.rnd.choice([None, "Dana Levi", "Omer Tal"]),
            "position": self.position(),
        }

    def _stmts(self, pieces, k):
        out = {}
        while len(out) < k:
            s = self.statement(self.rnd.choice(pieces)["piece"])
            out[(s["piece"], s["number"])] = s
        return [out[x] for x in sorted(out, key=lambda pn: ([p["piece"] for p in pieces].index(pn[0]), pn[1]))]

    def nwo(self, reason="the engine does not work this out for this piece"):
        return {"not worked out": reason}

    def fact(self, questions, case="any"):
        h = self.common("missing fact", questions, case)
        thing = self.phrase()
        takes = self.rnd.choice(["so or not so", "one of", "an amount"])
        values = (["so", "not so"] if takes == "so or not so" else
                  ["first %s" % _word_number(i) for i in range(self.rnd.randint(2, 4))] if takes == "one of" else [])
        h.update({"about": [thing], "for_whom": "holder of the case", "thing": thing, "takes": takes,
                  "values": values, "unit": ("shekel" if takes == "an amount" else None),
                  "needed_by": self._stmts(h["in"], self.rnd.randint(1, 3)) if self.rnd.random() < 0.8 else self.nwo(),
                  "may_be_unknown": True,
                  "standing_wanted": self.rnd.choice([[], ["source"], ["firmness"], ["source", "firmness"]])})
        q = h["blocks"][0]["question"]
        if self.rnd.random() < 0.2:
            h["each_value"] = self.nwo()
        elif takes == "an amount":
            h["each_value"] = [{"range": "below 5,000", "question": q, "outcome": "no", "holds": "firmly"},
                               {"range": "5,000 or more", "question": q, "outcome": "yes", "holds": "firmly"}]
        else:
            h["each_value"] = [{"value": v, "question": q, "outcome": self.rnd.choice(["yes", "no"]), "holds": "firmly"}
                               for v in values]
        return h

    def computation(self, questions, case="any"):
        h = self.common("missing computation", questions, case)
        thing = self.phrase()
        grade = self.rnd.choice([1, 2, 3])
        inp = {"thing": self.phrase(), "takes": "an amount", "values": [], "unit": "day"}
        amount = str(self.rnd.randint(10, 900))
        h.update({"about": [thing], "thing": thing, "grade": grade, "returns": ["so", "not so"],
                  "contract": dict(CONTRACT), "needed_by": self._stmts(h["in"], 1)})
        if grade == 1:
            h.update({"for_whom": "holder of the case", "inputs": [inp],
                      "definition": {"equation": {"compare": "at least", "left": inp["thing"], "right": amount}},
                      "thresholds": [], "cases": [], "checks": []})
        elif grade == 2:
            src = self.statement(h["in"][0]["piece"])
            q = h["blocks"][0]["question"]
            follows = [{"value": "so", "question": q, "outcome": "yes", "holds": "firmly"},
                       {"value": "not so", "question": q, "outcome": "no", "holds": "firmly"}]
            n = int(amount)
            cases = [{"name": "%s %s" % (label, thing), "inputs": {inp["thing"]: str(v)}, "expected": exp,
                      "why": "about the threshold", "follows": follows}
                     for label, v, exp in (("far under for", n // 2, "not so"), ("just under for", n - 1, "not so"),
                                           ("at the threshold for", n, "so"), ("just over for", n + 1, "so"),
                                           ("far over for", n * 2, "so"))]
            h.update({"for_whom": "developer", "inputs": [inp],
                      "definition": {"words": "It holds when %s is at least %s days." % (inp["thing"], amount),
                                     "source": src},
                      "thresholds": [{"input": inp["thing"], "comparison": "at least", "amount": amount,
                                      "unit": "day", "used_by": [src]}],
                      "cases": cases,
                      "checks": [{"check": c} for c in CHECK_NAMES]})
        else:
            h.update({"for_whom": "owner", "inputs": self.nwo("the piece names no inputs for it"),
                      "definition": {"none": True}, "thresholds": [], "cases": self.nwo("there is no definition"),
                      "checks": []})
        return h

    def rule(self, questions, case="any"):
        h = self.common("missing rule", questions, case)
        target = self.phrase()
        h.update({"about": [target], "for_whom": "owner", "target": target})
        if self.rnd.random() < 0.4:
            cites = self._stmts(h["in"], 1)
            h.update({"unsettled": [], "examples": [], "form_wanted": [],
                      "choice": {"readings": [{"value": "reading %s" % _word_number(i), "text": self.phrase() + ".",
                                               "cites": cites} for i in range(2)]}})
        else:
            conds = [{"thing": self.phrase(), "value": "so"} for _ in range(self.rnd.randint(0, 2))]
            ex = {c["thing"]: c["value"] for c in conds}
            h.update({"unsettled": conds if self.rnd.random() < 0.9 else self.nwo(),
                      "examples": [dict(ex), dict(ex)],
                      "form_wanted": [{"kind": "rule", "about": [c["thing"] for c in conds], "to": target,
                                       "said": "When ___, then ___."}],
                      "choice": None})
        h["needed_by"] = [dict(b) for b in h["blocks"]]
        return h

    def clash(self, questions, case="any"):
        h = self.common("clash", questions, case)
        whats = self.rnd.choice([["statement", "statement"], ["particular", "report"], ["particular", "statement"],
                                 ["statement", "supposition", "statement"]])
        members, used = [], []
        for w in whats:
            if w == "statement":
                s = self.statement(self.rnd.choice(h["in"])["piece"])
                while (s["piece"], s["number"]) in used:
                    s = self.statement(self.rnd.choice(h["in"])["piece"])
                used.append((s["piece"], s["number"]))
                members.append(dict(s, what=w, owner="Dana Levi", source=None, firmness=None))
            else:
                members.append({"what": w, "piece": None, "number": None, "text": self.phrase() + ".", "owner": None,
                                "source": "a file", "firmness": "on record"})
        if all(m["what"] == "statement" for m in members):
            fw, also = "owner", []
        elif all(m["what"] in ("particular", "report") for m in members):
            fw, also = "holder of the case", []
        else:
            fw, also = "owner", ["holder of the case"]
        reduced = {f: members[0][f] for f in ("what", "piece", "number", "text")}
        repairs = ([{"repair": "withdraw", "member": reduced, "other": None,
                     "changes": [{"question": h["blocks"][0]["question"], "from": "refused", "to": "yes"}]}]
                   if self.rnd.random() < 0.7 else self.nwo())
        h.update({"for_whom": fw, "members": members, "where": self.rnd.choice(WHERE), "repairs": repairs,
                  "also": also})
        return h

    def any_hole(self, questions, case="any"):
        return getattr(self, self.rnd.choice(["fact", "computation", "rule", "clash"]))(questions, case)

    def holes(self, count, questions, case="any"):
        return [self.any_hole(questions, case) for _ in range(count)]


def ways_for(finished, questions):
    """Each hole is a way by itself for each question it blocks: a smallest set, none a superset of another."""
    out = []
    for q in questions:
        ks = [h["key"] for h in finished if any(b["question"] == q for b in h["blocks"])]
        if ks:
            out.append({"question": q, "ways": [[k] for k in ks], "complete": True})
    return out


def _word_number(n):
    words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    return " ".join(words[int(d)] for d in str(n))
