import { EventType, IncrementalSource, MouseInteractions, type eventWithTime, type mousePosition } from '@rrweb/types';

/**
 * Analytics computed from rrweb events, the outputs the privacy layer must not
 * break. The demo shows them for the raw and the protected stream; the Python
 * harness reports the formal metrics.
 */

export interface Point {
  t: number;
  x: number;
  y: number;
}

export function clicks(events: readonly eventWithTime[]): Point[] {
  const out: Point[] = [];
  for (const e of events) {
    if (e.type !== EventType.IncrementalSnapshot || e.data.source !== IncrementalSource.MouseInteraction) continue;
    if (e.data.type !== MouseInteractions.Click || e.data.x === undefined || e.data.y === undefined) continue;
    out.push({ t: e.timestamp, x: e.data.x, y: e.data.y });
  }
  return out;
}

export function movePoints(events: readonly eventWithTime[]): Point[] {
  const out: Point[] = [];
  for (const e of events) {
    if (e.type !== EventType.IncrementalSnapshot || e.data.source !== IncrementalSource.MouseMove) continue;
    for (const p of e.data.positions as mousePosition[]) out.push({ t: e.timestamp + p.timeOffset, x: p.x, y: p.y });
  }
  return out.sort((a, b) => a.t - b.t);
}

export interface RageClick {
  t: number;
  x: number;
  y: number;
  count: number;
}

/** Bursts of at least `count` clicks within `windowMs` and `radiusPx` (common industry rule: 3 in 1 s). */
export function rageClicks(
  points: readonly Point[],
  { count = 3, windowMs = 1000, radiusPx = 30 } = {},
): RageClick[] {
  const out: RageClick[] = [];
  let i = 0;
  while (i < points.length) {
    const a = points[i] as Point;
    let j = i + 1;
    while (j < points.length) {
      const b = points[j] as Point;
      if (b.t - a.t > windowMs || Math.hypot(b.x - a.x, b.y - a.y) > radiusPx) break;
      j++;
    }
    if (j - i >= count) {
      out.push({ t: a.t, x: a.x, y: a.y, count: j - i });
      i = j;
    } else {
      i++;
    }
  }
  return out;
}

/** Clicks after which the page did not change (no DOM mutation) within `windowMs`. */
export function deadClicks(events: readonly eventWithTime[], windowMs = 1000): Point[] {
  const mutations = events
    .filter((e) => e.type === EventType.IncrementalSnapshot && e.data.source === IncrementalSource.Mutation)
    .map((e) => e.timestamp);
  return clicks(events).filter((c) => !mutations.some((t) => t >= c.t && t - c.t <= windowMs));
}

export interface Heatmap {
  cell: number;
  cols: number;
  rows: number;
  counts: number[];
}

export function heatmap(points: readonly Point[], width: number, height: number, cell = 24): Heatmap {
  const cols = Math.ceil(width / cell);
  const rows = Math.ceil(height / cell);
  const counts = new Array<number>(cols * rows).fill(0);
  for (const p of points) {
    const c = Math.floor(p.x / cell);
    const r = Math.floor(p.y / cell);
    if (c >= 0 && c < cols && r >= 0 && r < rows) counts[r * cols + c]! += 1;
  }
  return { cell, cols, rows, counts };
}

/** Histogram intersection of two normalised heatmaps: 1 = same shape, 0 = disjoint. */
export function heatmapSimilarity(a: Heatmap, b: Heatmap): number {
  const sa = a.counts.reduce((s, v) => s + v, 0);
  const sb = b.counts.reduce((s, v) => s + v, 0);
  if (sa === 0 || sb === 0) return sa === sb ? 1 : 0;
  let inter = 0;
  a.counts.forEach((v, i) => {
    inter += Math.min(v / sa, (b.counts[i] ?? 0) / sb);
  });
  return inter;
}
