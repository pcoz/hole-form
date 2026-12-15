"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

The command line (specification 12). Run from a folder in which holeform can be imported:

    python -m holeform validate FILE
    python -m holeform interface FILE
    python -m holeform readiness FILE [LEDGER]

validate checks a hole, a hole set or a limit notice and names every fault. A hole that has no key and no sentences
is checked as an engine gives it, before form.finish() adds them. interface prints the host interface of a hole set
made with no case. readiness prints the readiness report of a hole set, with the trail of a ledger file where one is
given. Each prints exactly what the library's own function returns, in UTF-8 with plain line ends.

The exit status is 0 on good input, 1 on bad input with sentences naming the fault, and 2 when a command is used
wrongly.
"""
import os
import sys

from . import form, record, views

USAGE = "Usage: python -m holeform validate FILE, interface FILE, or readiness FILE [LEDGER]."
WHAT = {form.HOLE: "a valid hole", form.HOLE_SET: "a valid hole set", form.LIMIT: "a valid limit notice"}


class _Refused(Exception):
    def __init__(self, lines, status=1):
        super().__init__(" ".join(lines))
        self.lines = lines
        self.status = status


def _out(text, stream):
    stream.buffer.write(text.encode("utf-8"))
    stream.flush()


def _read(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        raise _Refused(["The file %s cannot be read: %s." % (path, e.strerror or e)])
    try:
        return form.parse(data)
    except form.FormError as e:
        raise _Refused(["The file %s does not hold JSON of the form: %s" % (path, e)])
    except ValueError as e:
        raise _Refused(["The file %s does not hold JSON: %s." % (path, e)])


def validate(path):
    obj = _read(path)
    if isinstance(obj, dict) and obj.get("form") == form.HOLE and "key" not in obj and "said" not in obj:
        faults = form._hole_faults(obj, (), computed=False)
        if not faults:
            return ("The file holds a hole as an engine gives it, before its key and sentences are added. It is well "
                    "formed.\n")
    else:
        faults = form.validate(obj)
        if not faults:
            return "The file holds %s.\n" % WHAT[obj["form"]]
    raise _Refused(["The file %s holds %d %s:" % (path, len(faults), "fault" if len(faults) == 1 else "faults")]
                   + list(faults))


def _hole_set(path):
    obj = _read(path)
    if not isinstance(obj, dict) or obj.get("form") != form.HOLE_SET:
        raise _Refused(["The file %s does not hold a hole set. This command reads a hole set." % path])
    faults = form.validate(obj)
    if faults:
        raise _Refused(["The file %s holds a hole set with %d %s:" % (path, len(faults),
                                                                      "fault" if len(faults) == 1 else "faults")]
                       + list(faults))
    return obj


def interface(path):
    s = _hole_set(path)
    try:
        return views.interface_text(s)
    except views.ViewError as e:
        raise _Refused([str(e)])


def readiness(path, ledger_path=None):
    s = _hole_set(path)
    ledger = None
    if ledger_path is not None:
        if not os.path.isfile(ledger_path):
            raise _Refused(["The ledger %s is not there." % ledger_path])
        try:
            ledger = record.Ledger(ledger_path)
        except (record.LedgerError, form.FormError, ValueError, KeyError, TypeError) as e:
            raise _Refused(["The ledger %s cannot be read: %s" % (ledger_path, e)])
    return views.readiness_text(s, ledger)


def main(argv):
    try:
        if not argv:
            raise _Refused([USAGE], 2)
        command, args = argv[0], argv[1:]
        if command == "validate" and len(args) == 1:
            text = validate(args[0])
        elif command == "interface" and len(args) == 1:
            text = interface(args[0])
        elif command == "readiness" and len(args) in (1, 2):
            text = readiness(*args)
        else:
            raise _Refused([USAGE], 2)
    except _Refused as e:
        _out("\n".join(e.lines) + "\n", sys.stderr)
        return e.status
    _out(text, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
