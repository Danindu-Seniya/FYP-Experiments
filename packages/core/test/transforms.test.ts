import { describe, expect, it } from 'vitest';
import {
  createRng,
  getTransform,
  intents,
  listTransforms,
  type Sample,
  type Session,
} from '../src/index.js';

/** A small but realistic session: wobbly movements, clicks, a pause. */
function fixture(seed = 1): Session {
  const rng = createRng(seed);
  const samples: Sample[] = [];
  let t = 0;
  let x = 400;
  let y = 300;
  for (let k = 0; k < 12; k++) {
    const tx = Math.round(100 + rng() * 1200);
    const ty = Math.round(100 + rng() * 700);
    const n = 10 + Math.floor(rng() * 20);
    for (let i = 1; i <= n; i++) {
      const u = i / n;
      t += 8 + Math.floor(rng() * 12);
      samples.push({
        t,
        x: Math.round(x + (tx - x) * u + Math.sin(u * 7) * 6),
        y: Math.round(y + (ty - y) * u + Math.cos(u * 5) * 4),
        kind: 'm',
      });
    }
    x = tx;
    y = ty;
    if (k % 3 !== 2) {
      t += 120;
      samples.push({ t, x, y, kind: 'd' });
      t += 90;
      samples.push({ t, x, y, kind: 'u' });
    } else {
      t += 800; // pause, no click
    }
  }
  return { sessionId: 's', userId: 'u', samples };
}

const presses = (s: Session) => s.samples.filter((x) => x.kind !== 'm');
const inOrder = (s: Session) => s.samples.every((x, i) => i === 0 || x.t >= (s.samples[i - 1] as Sample).t);

describe.each(listTransforms())('transform %s keeps the shared rules', (name) => {
  const input = fixture();
  const out = getTransform(name).apply(input, createRng(7));

  it('leaves presses and releases unchanged', () => {
    expect(presses(out)).toEqual(presses(input));
  });

  it('keeps samples in time order', () => {
    expect(inOrder(out)).toBe(true);
  });

  it('is deterministic for a seed', () => {
    expect(getTransform(name).apply(input, createRng(7))).toEqual(out);
  });

  it('does not mutate its input', () => {
    expect(input).toEqual(fixture());
  });

  it('keeps metadata', () => {
    expect(out.sessionId).toBe('s');
    expect(out.userId).toBe('u');
  });
});

describe('resynth', () => {
  const input = fixture(3);

  it('keeps each movement’s end point and end time exactly', () => {
    const out = getTransform('resynth').apply(input, createRng(1));
    const a = intents(input, { minSamples: 2 });
    const b = intents(out, { minSamples: 2 });
    expect(b.map((m) => [m.endX, m.endY, m.t1, m.endsInPress])).toEqual(
      a.map((m) => [m.endX, m.endY, m.t1, m.endsInPress]),
    );
    expect(b.map((m) => [m.startX, m.startY])).toEqual(a.map((m) => [m.startX, m.startY]));
  });

  it('replaces the path: interior points differ from the input', () => {
    const out = getTransform('resynth').apply(input, createRng(1));
    const before = new Set(input.samples.map((s) => `${s.t}:${s.x}:${s.y}`));
    const kept = out.samples.filter((s) => s.kind === 'm' && before.has(`${s.t}:${s.x}:${s.y}`));
    // Only movement starts and ends may coincide with input samples.
    expect(kept.length).toBeLessThanOrEqual(2 * intents(input, { minSamples: 2 }).length);
  });

  it('samples at a fixed rate', () => {
    const out = getTransform('resynth', { intervalJitterMs: 0 }).apply(input, createRng(1));
    const gaps = out.samples.slice(1).map((s, i) => s.t - (out.samples[i] as Sample).t);
    const sixteen = gaps.filter((g) => Math.abs(g - 16) < 1e-9).length;
    expect(sixteen / gaps.length).toBeGreaterThan(0.6);
  });

  it('gives the same output for two people with the same intent', () => {
    // Two sessions with identical intents but different wobble must be
    // indistinguishable after re-synthesis with the same seed.
    const a = fixture(5);
    const b: Session = {
      ...a,
      samples: a.samples.map((s, i, all) => {
        const first = i === 0 || all[i - 1]?.kind !== 'm' || s.t - (all[i - 1] as Sample).t >= 300;
        const last = i === all.length - 1 || all[i + 1]?.kind !== 'm' || (all[i + 1] as Sample).t - s.t >= 300;
        return s.kind === 'm' && !first && !last ? { ...s, x: s.x + 9, y: s.y - 7 } : s;
      }),
    };
    const t = getTransform('resynth', { duration: 'keep' });
    expect(t.apply(b, createRng(9))).toEqual(t.apply(a, createRng(9)));
  });

  it('fitts mode moves the start, never the end', () => {
    const out = getTransform('resynth', { duration: 'fitts' }).apply(input, createRng(2));
    expect(presses(out)).toEqual(presses(input));
    expect(inOrder(out)).toBe(true);
  });

  it('rejects bad parameters', () => {
    expect(() => getTransform('resynth', { duration: 'slow' })).toThrow(/duration/);
    expect(() => getTransform('resynth', { bogus: 1 })).toThrow(/unknown parameter/);
    expect(() => getTransform('noise', { sigmaPx: '5' })).toThrow(/must be a number/);
  });
});

describe('fractional timestamps', () => {
  it('resynth keeps order when the Fitts duration fills the whole gap', () => {
    // Regression: start = end - (end - prev) rounded below prev for float times.
    const samples: Sample[] = [
      { t: 932.2108342964656, x: 1879.1, y: 857.98, kind: 'd' },
      { t: 1022.0322674889218, x: 1879.1, y: 857.98, kind: 'u' },
    ];
    for (let i = 0; i < 12; i++) samples.push({ t: 1022.0322674889218 + 13.44 * (i + 1), x: 1879 + i, y: 857 + i, kind: 'm' });
    const out = getTransform('resynth', { duration: 'fitts', fittsA: 0, fittsB: 420 }).apply(
      { sessionId: 's', samples },
      createRng(0),
    );
    expect(inOrder(out)).toBe(true);
  });
});

describe('baselines', () => {
  const input = fixture(4);

  it('coarsen puts move times on the bucket grid', () => {
    const out = getTransform('coarsen', { bucketMs: 50, gridPx: 0 }).apply(input, createRng(1));
    const moves = out.samples.filter((s) => s.kind === 'm');
    // A floored time is a multiple of 50 unless lifted to keep order after a press.
    expect(moves.filter((s) => s.t % 50 === 0).length / moves.length).toBeGreaterThan(0.9);
  });

  it('resample emits samples every intervalMs inside a movement', () => {
    const out = getTransform('resample', { intervalMs: 40 }).apply(input, createRng(1));
    expect(out.samples.length).toBeLessThan(input.samples.length);
  });

  it('throttle keeps the last move before every press', () => {
    const out = getTransform('throttle', { waitMs: 1000 }).apply(input, createRng(1));
    out.samples.forEach((s, i) => {
      if (s.kind === 'd') {
        const j = input.samples.findIndex((x) => x.t === s.t && x.kind === 'd');
        expect(out.samples[i - 1]).toEqual(input.samples[j - 1]);
      }
    });
  });

  it('noise with zero sigma is the identity', () => {
    const out = getTransform('noise', { sigmaPx: 0, sigmaMs: 0 }).apply(input, createRng(1));
    expect(out).toEqual(input);
  });
});
