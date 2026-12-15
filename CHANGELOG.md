# Changelog

## 1.6

The first release on the Python Package Index.

- The format of a hole, in four kinds: a missing fact, a missing computation, a missing rule and a clash. Hole sets group the holes of an answer into the ways of settling it, and a limit notice records a search that stopped before it finished.
- Proposals and fillings, with the checks a proposal passes before it is used and the people who confirm it.
- A harness that runs a proposed function against the cases of a missing computation.
- A ledger of fillings, with withdrawal and the check for holes that reopen.
- Views for a host system: the facts to collect as a JSON Schema and as tool descriptions, and a readiness report.
- A finder that reports the holes of any decision function by calling it: the missing facts, what each value decides, the ways of settling a question, missing rules, and whether an answer already given is stable.
- Threshold cases, boundaries found by halving, boundary maps, and the comparison of two functions on stored cases.
- A wrapper that turns a decision function into an engine, and a command line.
- A manifest of the release, carried in the package, that names every file of the library with its sha256.
