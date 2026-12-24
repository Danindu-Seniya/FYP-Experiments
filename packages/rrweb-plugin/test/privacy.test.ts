import { EventType, IncrementalSource, MouseInteractions, type eventWithTime, type mousePosition } from '@rrweb/types';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { clicks, createCursorPrivacy, movePoints } from '../src/index.js';

/** rrweb-shaped event stream: moves batched like rrweb, clicks, a mutation. */
function stream(): eventWithTime[] {
  const ev: eventWithTime[] = [
    { type: EventType.Meta, data: { href: 'https://shop.example/', width: 1280, height: 800 }, timestamp: 1000 },
  ];
  let t = 1000;
  let x = 100;
  let y = 100;
  const targets: [number, number][] = [
    [600, 300],
    [900, 650],
    [200, 500],
  ];
  for (const [tx, ty] of targets) {
    // 30 positions every 20 ms, batched into events of 10 (rrweb batches every ~500 ms).
    const pos: { x: number; y: number; t: number }[] = [];
    for (let i = 1; i <= 30; i++) {
      t += 20;
      const u = i / 30;
      pos.push({ x: Math.round(x + (tx - x) * u + Math.sin(u * 9) * 5), y: Math.round(y + (ty - y) * u), t });
    }
    for (let b = 0; b < 3; b++) {
      const chunk = pos.slice(b * 10, b * 10 + 10);
      const ts = (chunk.at(-1) as { t: number }).t + 5;
      ev.push({
        type: EventType.IncrementalSnapshot,
        timestamp: ts,
        data: {
          source: IncrementalSource.MouseMove,
          positions: chunk.map((p) => ({ x: p.x, y: p.y, id: 7, timeOffset: p.t - ts })),
        },
      });
      if (b === 1) {
        ev.push({
          type: EventType.IncrementalSnapshot,
          timestamp: ts + 1,
          data: { source: IncrementalSource.Mutation, texts: [], attributes: [], removes: [], adds: [] },
        });
      }
    }
    x = tx;
    y = ty;
    t += 100;
    for (const type of [MouseInteractions.MouseDown, MouseInteractions.MouseUp, MouseInteractions.Click]) {
      ev.push({
        type: EventType.IncrementalSnapshot,
        timestamp: t,
        data: { source: IncrementalSource.MouseInteraction, type, id: 9, x, y },
      });
      t += 40;
    }
    t += 600;
  }
  return ev;
}

function run(transform: string, events = stream(), params?: Record<string, unknown>) {
  const out: eventWithTime[] = [];
  const p = createCursorPrivacy({ transform, seed: 1, ...(params ? { params } : {}) });
  const emit = p.wrap((e) => out.push(e));
  events.forEach((e) => emit(e));
  p.flush();
  return { out, stats: p.stats() };
}

const nonMove = (es: eventWithTime[]) =>
  es.filter((e) => !(e.type === EventType.IncrementalSnapshot && e.data.source === IncrementalSource.MouseMove));

describe('createCursorPrivacy', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('with identity, output equals input', () => {
    const input = stream();
    expect(run('identity', input).out).toEqual(input);
  });

  it('with identity, keeps a position in its own event when it shares a millisecond with the previous event', () => {
    // Found on real SapiMouse sessions: rrweb sent an event at t=1368 and the
    // next event's first position was also recorded at t=1368.
    const move = (timestamp: number, offsets: number[], x0: number): eventWithTime => ({
      type: EventType.IncrementalSnapshot,
      timestamp,
      data: {
        source: IncrementalSource.MouseMove,
        positions: offsets.map((timeOffset, i) => ({ x: x0 + i * 10, y: 100, id: 7, timeOffset })),
      },
    });
    const input = [move(1368, [-100, -50], 100), move(1500, [-132, -50, 0], 200)];
    expect(run('identity', input).out).toEqual(input);
  });

  it('does not mutate the caller’s events', () => {
    const input = stream();
    const copy = structuredClone(input);
    run('resynth', input);
    expect(input).toEqual(copy);
  });

  it('passes every non-move event through unchanged and in order', () => {
    const input = stream();
    expect(nonMove(run('resynth', input).out)).toEqual(nonMove(input));
  });

  it('keeps clicks exactly', () => {
    const input = stream();
    expect(clicks(run('resynth', input).out)).toEqual(clicks(input));
  });

  it('keeps event timestamps in order and positions inside their event', () => {
    const { out } = run('resynth');
    out.forEach((e, i) => {
      if (i > 0) expect(e.timestamp).toBeGreaterThanOrEqual((out[i - 1] as eventWithTime).timestamp);
      if (e.type === EventType.IncrementalSnapshot && e.data.source === IncrementalSource.MouseMove) {
        (e.data.positions as mousePosition[]).forEach((p) => expect(p.timeOffset).toBeLessThanOrEqual(0));
      }
    });
  });

  it('replaces the path but keeps the point the cursor reached before each click', () => {
    const input = stream();
    const { out } = run('resynth', input);
    const before = movePoints(input);
    const after = movePoints(out);
    expect(after).not.toEqual(before);
    for (const c of clicks(input)) {
      const lastBefore = (ps: typeof before) => ps.filter((p) => p.t <= c.t).at(-1);
      expect([lastBefore(after)?.x, lastBefore(after)?.y]).toEqual([lastBefore(before)?.x, lastBefore(before)?.y]);
    }
  });

  it('is deterministic for a seed', () => {
    expect(run('resynth').out).toEqual(run('resynth').out);
  });

  it('flushes a held movement after a pause with no further events', () => {
    const out: eventWithTime[] = [];
    const p = createCursorPrivacy({ transform: 'identity', seed: 1 });
    const emit = p.wrap((e) => out.push(e));
    const move = stream()[1] as eventWithTime;
    emit(move);
    expect(out).toHaveLength(0);
    vi.advanceTimersByTime(300);
    expect(out).toEqual([move]);
  });

  it('counts what it did', () => {
    const { stats } = run('resynth');
    expect(stats.eventsIn).toBe(stream().length);
    expect(stats.movements).toBe(3);
    expect(stats.positionsIn).toBe(90);
  });
});
