#!/usr/bin/env node
/**
 * Real-data check of the shipped rrweb plugin.
 *
 * The plugin's unit tests use small hand-made streams. This script turns every
 * session of a dataset (JSONL in the vpl wire format) into the event stream
 * rrweb would record, runs it through createCursorPrivacy exactly as a page
 * would, and checks the plugin's contract on every session:
 *
 *   1. The identity filter returns the input unchanged.
 *   2. Every non-move event comes out unchanged and in the same order.
 *   3. Clicks (position and time) are unchanged.
 *   4. Move events keep their timestamps; every position stays inside its
 *      event (timeOffset <= 0) and positions never go back in time.
 *
 * It also measures what the page pays: CPU time inside the plugin per minute of
 * recording, the slowest single emit call, and how long events are held back
 * (in recorded time) before the upload code sees them.
 *
 * Usage (after `npm run build`):
 *   node packages/rrweb-plugin/scripts/replay-check.mjs data.jsonl [--out result.json]
 * Make the JSONL with `python -m vpl_eval.experiments.export_jsonl` (eval/).
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { isDeepStrictEqual } from 'node:util';
import { EventType, IncrementalSource, MouseInteractions } from '@rrweb/types';
import { parseSessionLine } from '@vpl/core';
import { clicks, createCursorPrivacy, heatmap, heatmapSimilarity, movePoints } from '../dist/src/index.js';

const args = process.argv.slice(2);
const input = args.find((a) => !a.startsWith('--'));
const outIdx = args.indexOf('--out');
const outPath = outIdx >= 0 ? args[outIdx + 1] : undefined;
if (!input) {
  console.error('usage: replay-check.mjs <sessions.jsonl> [--out result.json]');
  process.exit(2);
}

const SAMPLING_MS = 50; // rrweb `sampling: { mousemove: 50 }`, the setting the README recommends
const BATCH_MS = 500; // rrweb flushes buffered positions about every 500 ms
const NODE_ID = 7;
const PAUSE_MS = 300; // the plugin's default pauseMs

/** The events rrweb would emit for one recorded session. */
function toRrweb(session) {
  const t0 = session.samples[0]?.t ?? 0;
  const base = 1_700_000_000_000; // any epoch; rrweb timestamps are absolute
  const events = [{ type: EventType.Meta, timestamp: base, data: { href: 'https://example.test/', width: 1920, height: 1080 } }];
  let buffer = [];
  let lastKept = -Infinity;
  const flushMoves = (now) => {
    if (buffer.length === 0) return;
    const ts = Math.max(now, buffer.at(-1).t);
    events.push({
      type: EventType.IncrementalSnapshot,
      timestamp: ts,
      data: { source: IncrementalSource.MouseMove, positions: buffer.map((p) => ({ x: p.x, y: p.y, id: NODE_ID, timeOffset: p.t - ts })) },
    });
    buffer = [];
  };
  for (const s of session.samples) {
    const t = base + Math.round(s.t - t0);
    if (buffer.length > 0 && t - buffer[0].t >= BATCH_MS) flushMoves(t);
    const x = Math.round(s.x);
    const y = Math.round(s.y);
    if (s.kind === 'm') {
      if (t - lastKept < SAMPLING_MS) continue;
      lastKept = t;
      buffer.push({ t, x, y });
      continue;
    }
    // rrweb sends buffered moves before a mouse interaction.
    flushMoves(t);
    const interaction = (type, ts) => ({
      type: EventType.IncrementalSnapshot,
      timestamp: ts,
      data: { source: IncrementalSource.MouseInteraction, type, id: NODE_ID, x, y },
    });
    if (s.kind === 'd') events.push(interaction(MouseInteractions.MouseDown, t));
    else events.push(interaction(MouseInteractions.MouseUp, t), interaction(MouseInteractions.Click, t));
  }
  flushMoves(events.at(-1).timestamp);
  return events;
}

const isMove = (e) => e.type === EventType.IncrementalSnapshot && e.data.source === IncrementalSource.MouseMove;

function run(events, transform, seed) {
  const privacy = createCursorPrivacy(transform === 'identity' ? { transform, seed } : { seed });
  const out = [];
  const holds = [];
  let now = events[0]?.timestamp ?? 0;
  const emit = privacy.wrap((e) => {
    out.push(e);
    holds.push(now - e.timestamp);
  });
  const latencies = [];
  let cpu = 0;
  let lastMoveTs;
  for (const e of events) {
    // The plugin's pause timer: in a page it fires PAUSE_MS after the last
    // move event. Replaying synchronously, fire it by hand at that time.
    if (lastMoveTs !== undefined && e.timestamp - lastMoveTs >= PAUSE_MS) {
      now = lastMoveTs + PAUSE_MS;
      const a = performance.now();
      privacy.flush();
      cpu += performance.now() - a;
      lastMoveTs = undefined;
    }
    if (isMove(e)) lastMoveTs = e.timestamp;
    now = e.timestamp;
    const a = performance.now();
    emit(e);
    const d = performance.now() - a;
    latencies.push(d);
    cpu += d;
  }
  const a = performance.now();
  privacy.flush();
  cpu += performance.now() - a;
  return { out, cpu, latencies, holds, stats: privacy.stats() };
}

function contractErrors(inEvents, outEvents) {
  const errors = [];
  const inOther = inEvents.filter((e) => !isMove(e));
  const outOther = outEvents.filter((e) => !isMove(e));
  if (!isDeepStrictEqual(inOther, outOther)) errors.push('non-move events changed or reordered');
  if (!isDeepStrictEqual(clicks(inEvents), clicks(outEvents))) errors.push('clicks changed');
  const inMoveTs = new Set(inEvents.filter(isMove).map((e) => e.timestamp));
  let lastT = -Infinity;
  let prevTs = -Infinity;
  for (const e of outEvents) {
    if (e.timestamp < prevTs) errors.push('event order changed');
    prevTs = e.timestamp;
    if (!isMove(e)) continue;
    if (!inMoveTs.has(e.timestamp)) errors.push('move event timestamp changed');
    for (const p of e.data.positions) {
      if (p.timeOffset > 0) errors.push('position after its event');
      const t = e.timestamp + p.timeOffset;
      if (t < lastT) errors.push('positions out of time order');
      lastT = t;
    }
  }
  return [...new Set(errors)];
}

const quantile = (xs, q) => {
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.floor(q * s.length))] ?? 0;
};

const sessions = readFileSync(input, 'utf8')
  .split('\n')
  .filter((l) => l.trim())
  .map(parseSessionLine);

const failures = [];
const cpuPerMin = [];
const allLatencies = [];
const allHolds = [];
const overlaps = [];
let minutes = 0;
let eventsIn = 0;
let eventsOut = 0;
let movements = 0;

sessions.forEach((session, i) => {
  const events = toRrweb(session);
  const id = run(events, 'identity', i);
  if (!isDeepStrictEqual(id.out, events)) failures.push({ session: session.sessionId, errors: ['identity changed the stream'] });

  const prot = run(events, 'resynth', i);
  const errors = contractErrors(events, prot.out);
  if (errors.length) failures.push({ session: session.sessionId, errors });

  const span = (events.at(-1).timestamp - events[0].timestamp) / 60000;
  minutes += span;
  if (span > 0) cpuPerMin.push(prot.cpu / span);
  for (const v of prot.latencies) allLatencies.push(v);
  for (const v of prot.holds) allHolds.push(v);
  eventsIn += prot.stats.eventsIn;
  eventsOut += prot.stats.eventsOut;
  movements += prot.stats.movements;
  overlaps.push(heatmapSimilarity(heatmap(movePoints(events), 1920, 1080), heatmap(movePoints(prot.out), 1920, 1080)));
});

const result = {
  input,
  sessions: sessions.length,
  recorded_minutes: Number(minutes.toFixed(1)),
  events_in: eventsIn,
  events_out: eventsOut,
  movements,
  contract_failures: failures.length,
  failures: failures.slice(0, 20),
  cpu_ms_per_recorded_minute: { median: quantile(cpuPerMin, 0.5), p95: quantile(cpuPerMin, 0.95), max: quantile(cpuPerMin, 1) },
  emit_call_ms: { p50: quantile(allLatencies, 0.5), p99: quantile(allLatencies, 0.99), max: quantile(allLatencies, 1) },
  hold_ms: { p50: quantile(allHolds, 0.5), p95: quantile(allHolds, 0.95), max: quantile(allHolds, 1) },
  move_heatmap_overlap: { median: quantile(overlaps, 0.5), min: quantile(overlaps, 0) },
  node: process.version,
};
const round = (v) => (typeof v === 'number' && !Number.isInteger(v) ? Number(v.toFixed(3)) : v);
const text = JSON.stringify(result, (_k, v) => round(v), 2);
console.log(text);
if (outPath) writeFileSync(outPath, `${text}\n`);
process.exit(failures.length ? 1 : 0);
