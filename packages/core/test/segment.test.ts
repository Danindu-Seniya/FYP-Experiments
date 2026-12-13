import { describe, expect, it } from 'vitest';
import { segment, type Sample, type Session } from '../src/index.js';

const moves = (t0: number, n: number, dt = 16): Sample[] =>
  Array.from({ length: n }, (_, i) => ({ t: t0 + i * dt, x: i * 5, y: i * 2, kind: 'm' as const }));

const session = (samples: Sample[]): Session => ({ sessionId: 's1', samples });

describe('segment', () => {
  it('ends a movement at a press and skips the press and release', () => {
    const s = session([...moves(0, 6), { t: 100, x: 30, y: 12, kind: 'd' }, { t: 180, x: 30, y: 12, kind: 'u' }]);
    expect(segment(s)).toEqual([{ start: 0, end: 6, endsInPress: true }]);
  });

  it('splits at a pause', () => {
    const s = session([...moves(0, 5), ...moves(1000, 5)]);
    expect(segment(s)).toEqual([
      { start: 0, end: 5, endsInPress: false },
      { start: 5, end: 10, endsInPress: false },
    ]);
  });

  it('drops movements shorter than minSamples', () => {
    const s = session([...moves(0, 2), { t: 40, x: 0, y: 0, kind: 'd' }, ...moves(50, 6)]);
    expect(segment(s)).toEqual([{ start: 3, end: 9, endsInPress: false }]);
  });

  it('respects a custom pause threshold', () => {
    const s = session(moves(0, 8, 50));
    expect(segment(s, { pauseMs: 40 })).toEqual([]);
    expect(segment(s, { pauseMs: 60 })).toHaveLength(1);
  });

  it('returns nothing for an empty session', () => {
    expect(segment(session([]))).toEqual([]);
  });
});
