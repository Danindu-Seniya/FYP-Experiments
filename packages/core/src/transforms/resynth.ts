import type { Sample } from '../schema.js';
import { segment } from '../segment.js';
import { replaceMovements } from '../intent.js';
import { gaussian, resolveParams, type TransformFactory } from './types.js';

/**
 * Intent-preserving re-synthesis (the project's main technique).
 *
 * Each movement keeps its intent: start point, end point, the time it ends and
 * whether it ends in a press. Everything else, the personal signature, is thrown
 * away and regenerated from a pointing model shared by everyone:
 *
 * - position along the path follows the minimum-jerk profile
 *   s(u) = 10u^3 - 15u^4 + 6u^5 (Flash and Hogan, 1985);
 * - the path bows sideways by a fraction of its length, the velocity peak is
 *   shifted, and a little tremor is added. These three are drawn fresh for every
 *   movement from population-level distributions, so they vary like human
 *   movement but carry nothing about the person;
 * - samples are emitted at a fixed rate with small jitter, so the device's and
 *   the person's sampling rhythm is gone;
 * - duration is quantised (default) or replaced by a Fitts' law estimate. The
 *   end time is kept fixed so click and funnel timing do not move; the start is
 *   shifted instead, and the cursor waits at the start point without emitting
 *   samples.
 *
 * Defaults are placeholders from the motor-control literature. M4 fits them on
 * people held out of the attack's evaluation.
 */
export const resynth: TransformFactory = (p) => {
  const params = resolveParams(
    'resynth',
    {
      /** 'keep' | 'quantise' | 'fitts' */
      duration: 'quantise',
      quantumMs: 50,
      /** Fitts' law MT = a + b * log2(D / W + 1), ms. */
      fittsA: 150,
      fittsB: 120,
      fittsWidthPx: 32,
      intervalMs: 16,
      intervalJitterMs: 1,
      bowSd: 0.06,
      /** Velocity-peak shift: the profile is warped by u^w with log w ~ N(skewMean, skewSd). */
      skewMean: 0,
      skewSd: 0.12,
      tremorPx: 0.6,
      pauseMs: 300,
    },
    p,
  );
  if (!['keep', 'quantise', 'fitts'].includes(params.duration)) {
    throw new Error(`resynth: duration must be keep, quantise or fitts, not ${params.duration}`);
  }

  return {
    name: 'resynth',
    params,
    apply(session, rng) {
      // minSamples 2: every run of moves is rebuilt, so no raw path is left over.
      const movements = segment(session, { pauseMs: params.pauseMs, minSamples: 2 });
      return replaceMovements(session, movements, (all, m) => {
        const first = all[m.start] as Sample;
        const last = all[m.end - 1] as Sample;
        // Earliest time this movement may start: just after the previous sample.
        const prev = m.start > 0 ? (all[m.start - 1] as Sample).t : first.t;
        const dx = last.x - first.x;
        const dy = last.y - first.y;
        const dist = Math.hypot(dx, dy);

        const original = last.t - first.t;
        let duration =
          params.duration === 'keep'
            ? original
            : params.duration === 'quantise'
              ? Math.max(params.quantumMs, Math.round(original / params.quantumMs) * params.quantumMs)
              : params.fittsA + params.fittsB * Math.log2(dist / params.fittsWidthPx + 1);
        duration = Math.min(duration, last.t - prev);

        // max() guards against floating-point rounding putting start before prev.
        const start = Math.max(prev, last.t - duration);
        const bow = params.bowSd * gaussian(rng);
        const warp = Math.exp(params.skewMean + params.skewSd * gaussian(rng));
        const nx = dist > 0 ? -dy / dist : 0;
        const ny = dist > 0 ? dx / dist : 0;

        // When the new duration is shorter, the cursor rests at the start point
        // until `start`. A resting cursor fires no move events, so nothing is
        // emitted for the wait; emitting a sample at the old start time would
        // leak the original duration.
        const out: Sample[] = [];
        let t = start;
        while (t < last.t) {
          const u = duration > 0 ? Math.min(Math.max((t - start) / duration, 0), 1) : 1;
          const uw = u ** warp;
          const s = 10 * uw ** 3 - 15 * uw ** 4 + 6 * uw ** 5;
          const lateral = bow * dist * Math.sin(Math.PI * s);
          const edge = u === 0 ? 0 : params.tremorPx;
          out.push({
            t,
            x: Math.round(first.x + s * dx + lateral * nx + edge * gaussian(rng)),
            y: Math.round(first.y + s * dy + lateral * ny + edge * gaussian(rng)),
            kind: 'm',
          });
          t += Math.max(1, params.intervalMs + params.intervalJitterMs * gaussian(rng));
        }
        // The end point and end time are the intent: kept exactly.
        out.push({ t: last.t, x: last.x, y: last.y, kind: 'm' });
        return out;
      });
    },
  };
};
