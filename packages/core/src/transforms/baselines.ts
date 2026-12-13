import type { Sample } from '../schema.js';
import { segment } from '../segment.js';
import { replaceMovements } from '../intent.js';
import { gaussian, resolveParams, type Transform, type TransformFactory } from './types.js';

/** Copy of the input. Used as the "raw" condition. */
export const identity: TransformFactory = () => ({
  name: 'identity',
  params: {},
  apply: (session) => ({ ...session, samples: session.samples.map((s) => ({ ...s })) }),
});

/** For each index, the time of the next press or release (Infinity if none). */
function nextBoundaryTimes(samples: readonly Sample[]): number[] {
  const out = new Array<number>(samples.length);
  let next = Infinity;
  for (let i = samples.length - 1; i >= 0; i--) {
    out[i] = next;
    const s = samples[i] as Sample;
    if (s.kind !== 'm') next = s.t;
  }
  return out;
}

/**
 * Gaussian noise on every move sample's position and time, as in Leiva,
 * Arapakis and Iordanou (2021), "My Mouse, My Rules". Time noise is clamped so
 * samples stay in order and never cross a press or release.
 */
export const noise: TransformFactory = (p) => {
  const params = resolveParams('noise', { sigmaPx: 5, sigmaMs: 5 }, p);
  return {
    name: 'noise',
    params,
    apply(session, rng) {
      const ceilings = nextBoundaryTimes(session.samples);
      let floor = -Infinity;
      const samples = session.samples.map((s, i): Sample => {
        if (s.kind !== 'm') {
          floor = s.t;
          return { ...s };
        }
        const ceil = ceilings[i] as number;
        const t = Math.min(Math.max(s.t + params.sigmaMs * gaussian(rng), floor), ceil);
        floor = t;
        return {
          t,
          x: Math.round(s.x + params.sigmaPx * gaussian(rng)),
          y: Math.round(s.y + params.sigmaPx * gaussian(rng)),
          kind: 'm',
        };
      });
      return { ...session, samples };
    },
  };
};

/**
 * Coarsen timestamps to buckets and positions to a grid (Koch and Federrath,
 * 2024, show coarse timestamps weaken keystroke biometrics). Presses keep their
 * exact values. Flooring keeps samples in order.
 */
export const coarsen: TransformFactory = (p) => {
  const params = resolveParams('coarsen', { bucketMs: 50, gridPx: 8 }, p);
  const q = (v: number, step: number): number => (step > 0 ? Math.floor(v / step) * step : v);
  return {
    name: 'coarsen',
    params,
    apply(session) {
      let floor = -Infinity;
      const samples = session.samples.map((s): Sample => {
        if (s.kind !== 'm') {
          floor = s.t;
          return { ...s };
        }
        const t = Math.max(q(s.t, params.bucketMs), floor);
        floor = t;
        return { t, x: q(s.x, params.gridPx), y: q(s.y, params.gridPx), kind: 'm' };
      });
      return { ...session, samples };
    },
  };
};

/**
 * Resample each movement at a fixed rate by linear interpolation. Removes the
 * device's and the person's sampling rhythm; keeps start, end and timing.
 */
export const resample: TransformFactory = (p) => {
  const params = resolveParams('resample', { intervalMs: 50, pauseMs: 300 }, p);
  return {
    name: 'resample',
    params,
    apply(session) {
      const movements = segment(session, { pauseMs: params.pauseMs, minSamples: 2 });
      return replaceMovements(session, movements, (all, m) => {
        const src = all.slice(m.start, m.end);
        const first = src[0] as Sample;
        const last = src[src.length - 1] as Sample;
        const out: Sample[] = [];
        let j = 0;
        for (let t = first.t; t < last.t; t += params.intervalMs) {
          while (j < src.length - 2 && (src[j + 1] as Sample).t <= t) j++;
          const a = src[j] as Sample;
          const b = src[j + 1] as Sample;
          const f = b.t > a.t ? (t - a.t) / (b.t - a.t) : 0;
          out.push({ t, x: Math.round(a.x + f * (b.x - a.x)), y: Math.round(a.y + f * (b.y - a.y)), kind: 'm' });
        }
        out.push({ ...last });
        return out;
      });
    },
  };
};

/**
 * rrweb's own mouse-move throttle (`sampling.mousemove`): keep a move sample
 * only if `waitMs` has passed since the last one kept. The last move before a
 * press is always kept so the click target is right. This is what a site gets
 * today with no privacy layer, so it is the "do nothing new" baseline.
 */
export const throttle: TransformFactory = (p) => {
  const params = resolveParams('throttle', { waitMs: 50 }, p);
  return {
    name: 'throttle',
    params,
    apply(session) {
      const s = session.samples;
      let lastKept = -Infinity;
      const samples = s.filter((cur, i) => {
        if (cur.kind !== 'm') return true;
        const next = s[i + 1];
        if (cur.t - lastKept >= params.waitMs || !next || next.kind === 'd') {
          lastKept = cur.t;
          return true;
        }
        return false;
      });
      return { ...session, samples: samples.map((x) => ({ ...x })) };
    },
  };
};

export type { Transform };
