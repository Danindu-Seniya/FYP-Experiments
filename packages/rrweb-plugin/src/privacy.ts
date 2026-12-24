import {
  EventType,
  IncrementalSource,
  MouseInteractions,
  type eventWithTime,
  type mousePosition,
} from '@rrweb/types';
import { createRng, getTransform, type Rng, type Sample, type Session, type Transform } from '@vpl/core';

export type Emit = (event: eventWithTime, isCheckout?: boolean) => void;

export interface CursorPrivacyOptions {
  /** Filter name from @vpl/core. Default: 'resynth'. */
  transform?: string;
  /** Filter parameters. Default for resynth: quantised durations (best trade-off in M4), 50 ms sampling (rrweb's own rate). */
  params?: Record<string, unknown>;
  /** Seed for the filter's randomness. Default: a fresh random seed per page load. */
  seed?: number;
  /** A gap with no cursor movement this long ends a movement. Default 300 ms. */
  pauseMs?: number;
  /** Never hold events longer than this, in event time. Default 5000 ms. */
  maxHoldMs?: number;
}

export interface CursorPrivacyStats {
  eventsIn: number;
  eventsOut: number;
  positionsIn: number;
  positionsOut: number;
  movements: number;
}

export interface CursorPrivacy {
  /** Wrap rrweb's emit: `record({ emit: privacy.wrap(send) })`. */
  wrap(emit: Emit): Emit;
  /** Release everything held now, for example on `pagehide`. */
  flush(): void;
  stats(): CursorPrivacyStats;
  readonly transform: Transform;
}

interface Held {
  event: eventWithTime;
  isCheckout: boolean | undefined;
}

const isMouseMove = (e: eventWithTime): boolean =>
  e.type === EventType.IncrementalSnapshot && e.data.source === IncrementalSource.MouseMove;

const isMouseDown = (e: eventWithTime): boolean =>
  e.type === EventType.IncrementalSnapshot &&
  e.data.source === IncrementalSource.MouseInteraction &&
  e.data.type === MouseInteractions.MouseDown;

function randomSeed(): number {
  const c = globalThis.crypto;
  if (c?.getRandomValues) return c.getRandomValues(new Uint32Array(1))[0] as number;
  return Math.floor(Math.random() * 2 ** 32);
}

/**
 * Cursor privacy for rrweb. It sits between rrweb's recorder and the code that
 * uploads events, and rewrites mouse-move positions with a @vpl/core filter.
 *
 * How it works:
 * 1. Mouse-move events are held until the movement ends: at a mouse-down, at a
 *    pause of `pauseMs`, or after `maxHoldMs`. Any other event that arrives
 *    while a movement is held is held too, so the output order never changes.
 * 2. The held positions become one session and go through the filter.
 * 3. The filtered positions are packed back into the same mouse-move events,
 *    with the same timestamps, so batching reveals nothing new. Each position
 *    gets the node id of the nearest original position.
 * 4. Everything else (snapshots, mutations, clicks, inputs, scrolls) passes
 *    through unchanged. Clicks keep their exact position and time.
 *
 * With the `identity` filter the output equals the input.
 */
export function createCursorPrivacy(options: CursorPrivacyOptions = {}): CursorPrivacy {
  const name = options.transform ?? 'resynth';
  const params =
    options.params ?? (name === 'resynth' ? { duration: 'quantise', intervalMs: 50, intervalJitterMs: 2 } : {});
  const transform = getTransform(name, params);
  const pauseMs = options.pauseMs ?? 300;
  const maxHoldMs = options.maxHoldMs ?? 5000;
  const rng: Rng = createRng(options.seed ?? randomSeed());

  const stats: CursorPrivacyStats = { eventsIn: 0, eventsOut: 0, positionsIn: 0, positionsOut: 0, movements: 0 };
  let held: Held[] = [];
  let lastMoveT = -Infinity;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let out: Emit = () => undefined;

  const send = (h: Held): void => {
    stats.eventsOut++;
    out(h.event, h.isCheckout);
  };

  function flush(): void {
    if (timer !== undefined) clearTimeout(timer);
    timer = undefined;
    if (held.length === 0) return;
    const batch = held;
    held = [];
    lastMoveT = -Infinity;
    rewrite(batch);
    batch.forEach((h) => {
      if (isMouseMove(h.event) && (h.event.data as { positions: mousePosition[] }).positions.length === 0) return;
      send(h);
    });
  }

  /** Replace the positions inside the batch's mouse-move events, in place. */
  function rewrite(batch: Held[]): void {
    const moves = batch.filter((h) => isMouseMove(h.event)).map((h) => h.event);
    if (moves.length === 0) return;
    const original: (mousePosition & { t: number; event: number })[] = [];
    moves.forEach((e, event) => {
      for (const p of (e.data as { positions: mousePosition[] }).positions) {
        original.push({ ...p, t: e.timestamp + p.timeOffset, event });
      }
    });
    // Stable sort: positions with the same time keep their event order.
    original.sort((a, b) => a.t - b.t);
    stats.positionsIn += original.length;
    stats.movements++;

    const samples: Sample[] = original.map((p) => ({ t: p.t, x: p.x, y: p.y, kind: 'm' }));
    const down = batch.find((h) => isMouseDown(h.event))?.event;
    const downData = down?.data as { x?: number; y?: number } | undefined;
    if (down && downData?.x !== undefined && downData.y !== undefined && down.timestamp >= (samples.at(-1)?.t ?? -Infinity)) {
      samples.push({ t: down.timestamp, x: downData.x, y: downData.y, kind: 'd' });
    }
    const session: Session = { sessionId: 'live', samples };
    const filtered = transform.apply(session, rng).samples.filter((s) => s.kind === 'm');

    // Each new position goes into the event that held the first original
    // position at or after its time. An exact time match uses up that original
    // position, so two positions recorded in the same millisecond but sent in
    // different events stay in their own events, and identity is lossless.
    const buckets: mousePosition[][] = moves.map(() => []);
    let j = 0;
    let lastT = -Infinity;
    for (const s of filtered) {
      // rrweb stores whole milliseconds; keep order after rounding.
      const t = Math.max(Math.round(s.t), lastT);
      lastT = t;
      while (j < original.length && (original[j] as { t: number }).t < t) j++;
      const match = original[Math.min(j, original.length - 1)] as { t: number; event: number };
      if (j < original.length && match.t === t) j++;
      const k = match.event;
      const e = moves[k] as eventWithTime;
      buckets[k]?.push({ x: Math.round(s.x), y: Math.round(s.y), id: nearestId(original, s), timeOffset: Math.min(0, t - e.timestamp) });
    }
    moves.forEach((e, i) => {
      (e.data as { positions: mousePosition[] }).positions = buckets[i] as mousePosition[];
    });
    stats.positionsOut += filtered.length;
  }

  function nearestId(original: readonly { x: number; y: number; id: number }[], s: Sample): number {
    let best = original[0]?.id ?? -1;
    let bestD = Infinity;
    for (const p of original) {
      const d = (p.x - s.x) ** 2 + (p.y - s.y) ** 2;
      if (d < bestD) {
        bestD = d;
        best = p.id;
      }
    }
    return best;
  }

  function onEvent(event: eventWithTime, isCheckout?: boolean): void {
    stats.eventsIn++;
    // Never change the caller's object: rrweb or other plugins may hold it.
    const h: Held = { event: structuredClone(event), isCheckout };

    if (isMouseMove(h.event)) {
      const positions = (h.event.data as { positions: mousePosition[] }).positions;
      const first = Math.min(...positions.map((p) => h.event.timestamp + p.timeOffset));
      if (held.length > 0 && first - lastMoveT >= pauseMs) flush(); // the previous movement ended at a pause
      held.push(h);
      lastMoveT = Math.max(lastMoveT, ...positions.map((p) => h.event.timestamp + p.timeOffset));
      if (timer !== undefined) clearTimeout(timer);
      timer = setTimeout(flush, pauseMs);
      const start = held[0]?.event.timestamp ?? h.event.timestamp;
      if (h.event.timestamp - start >= maxHoldMs) flush();
      return;
    }
    if (held.length === 0) {
      send(h);
      return;
    }
    held.push(h);
    if (isMouseDown(h.event)) flush();
  }

  return {
    transform,
    wrap(emit) {
      out = emit;
      return onEvent;
    },
    flush,
    stats: () => ({ ...stats }),
  };
}
