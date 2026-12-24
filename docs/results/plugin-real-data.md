# rrweb plugin on real data: contract and cost

Run on 24 Dec 2026. Raw numbers: `docs/results/plugin/replay_check_*.json`.

The M4 results measure the filter through the `vpl-transform` CLI. This check
covers the other half of "evaluated = shipped": the browser plugin itself
(`createCursorPrivacy`), fed every real session as the event stream rrweb would
record (`sampling: { mousemove: 50 }`, positions sent about every 500 ms, a
mouse-down event per press and mouse-up plus click per release).

```bash
npm run build
cd eval && python -m vpl_eval.experiments.export_jsonl --dataset sapimouse \
    --root ../data/raw/sapimouse --out ../results/sapimouse.jsonl && cd ..
node packages/rrweb-plugin/scripts/replay-check.mjs results/sapimouse.jsonl
```

CI runs the same check on synthetic sessions on every pull request.

## Contract

Every session is run twice, with `identity` and with the default filter
(re-synthesis, quantised durations). It passes when:

1. `identity` returns the stream unchanged, event for event.
2. Every event other than a mouse move comes out unchanged and in the same order.
3. Clicks keep their exact position and time.
4. Mouse-move events keep their timestamps, no position falls after its event,
   and positions never go back in time.

| Dataset | Sessions | Recorded time | Events | Contract failures |
| --- | --- | --- | --- | --- |
| SapiMouse | 236 | 8.4 h | 156,001 | 0 |
| Balabit | 65 | 177 h | 549,856 | 0 |

**Bug found and fixed.** The first run failed `identity` on all 236 SapiMouse
sessions. When rrweb sends a batch at time *t* and the next batch's first
position was also recorded at *t*, the plugin moved that position into the
earlier event, which emptied and dropped some events. Each new position now goes
into the event that held the first original position at or after its time, and
an exact time match uses that original position up. A unit test reproduces the
case. The M4 privacy numbers are unaffected, because they come from the CLI,
which does not repack events.

The protected stream has slightly fewer events than the raw one (0.2% on
SapiMouse, 0.01% on Balabit): a mouse-move event whose positions all moved
into a neighbouring event is dropped rather than sent empty.

## Cost to the page

Node 22 on the sandbox's shared CPU, single thread. A browser main thread will
be similar in order of magnitude; the demo's Playwright test covers the browser itself.

| Dataset | CPU per recorded minute (median / p95) | One emit call (p99 / max) | Time an event is held (p95 / max) |
| --- | --- | --- | --- |
| SapiMouse (fast target game) | 1.7 / 3.0 ms | 0.02 / 3.2 ms | 300 / 599 ms |
| Balabit (office work) | 0.4 / 0.8 ms | 0.02 / 4.9 ms | 300 / 597 ms |

The plugin costs a few milliseconds of CPU per minute of recording, and no
single call comes near a 16 ms frame. Holding a movement until it ends delays
upload by at most about 0.6 s, well inside rrweb's usual batching of several
seconds before upload.

## Movement heatmap

Overlap of the raw and protected movement heatmaps per session (24 px cells),
median 0.60 on SapiMouse and 0.90 on Balabit. Short, fast SapiMouse
movements change most; Balabit's long sessions average out. Click heatmaps are
identical by the contract above.
