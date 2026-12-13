# Trajectory schema

Every source (dataset loaders in Python, the rrweb plugin in TypeScript) is
converted to one schema, so the same filters and attacks run everywhere.

| Field | Type | Meaning |
| --- | --- | --- |
| `session_id` | string | Unique per session |
| `user_id` | string, optional | Pseudonymous person id. Evaluation data only; the plugin never sets it |
| `samples[i].t` | number | Milliseconds since the session's first sample |
| `samples[i].x`, `y` | number | Pixels |
| `samples[i].kind` | `m`, `d`, `u` | Move, button pressed, button released |

Wire format (JSONL, one session per line), used between the harness and the
`vpl-transform` CLI:

```json
{"session_id":"sapimouse-1/s1","user_id":"sapimouse-1","samples":[[0,100,100,"m"],[16,110,104,"m"],[80,150,120,"d"]]}
```

## Movements

A movement is a run of `m` samples that ends at a press (`d`) or at a gap of at
least 300 ms, with at least 4 samples. Presses and releases are never part of a
movement and transforms leave them untouched, so click positions and times (the
intent) survive. The rules are implemented twice, in `packages/core/src/segment.ts`
and `eval/vpl_eval/segment.py`, and both test suites use the same cases.

Scroll and wheel events are dropped by the loaders in M1.
