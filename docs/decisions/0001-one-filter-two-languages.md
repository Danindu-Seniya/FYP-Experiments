# 0001: The filter is written once, in TypeScript

Date: 13 Dec 2026. Status: accepted.

## Context

The filter must run in the browser inside rrweb. The attacks and metrics are
easiest to write in Python with scikit-learn. Writing the filter twice risks
evaluating something different from what ships.

## Decision

Filters live only in `packages/core` (TypeScript). The Python harness calls them
through the `vpl-transform` CLI over JSONL. Python keeps its own segmentation and
features because those belong to the attacker, which is independent of the
defence.

## Consequences

* Evaluated code equals shipped code, which is a validity argument for the report.
* Node is needed to run experiments. The CLI is built by `npm run build`.
* Piping large datasets through a subprocess costs some seconds per run; fine at
  these dataset sizes.
