import type { Sample, Session } from './schema.js';

/**
 * A movement is the unit the filter works on: a run of pointer samples that
 * ends at a button press or at a pause. Its intent (start, end, timing, whether
 * it ended in a press) is what analytics need; the path in between is the
 * personal signature.
 */
export interface Movement {
  /** Index of the first sample in the session. */
  start: number;
  /** Index one past the last sample in the session. */
  end: number;
  /** True when the movement ends at a button press. */
  endsInPress: boolean;
}

export interface SegmentOptions {
  /** A gap between consecutive samples of at least this many ms ends a movement. */
  pauseMs: number;
  /** Movements with fewer move samples than this are dropped. */
  minSamples: number;
}

export const DEFAULT_SEGMENT_OPTIONS: SegmentOptions = { pauseMs: 300, minSamples: 4 };

/**
 * Split a session into movements. Press and release samples are boundaries and
 * are never part of a movement's path; they are kept untouched by transforms.
 */
export function segment(session: Session, options: Partial<SegmentOptions> = {}): Movement[] {
  const { pauseMs, minSamples } = { ...DEFAULT_SEGMENT_OPTIONS, ...options };
  const samples = session.samples;
  const movements: Movement[] = [];
  let runStart = -1;

  const close = (end: number, endsInPress: boolean): void => {
    if (runStart >= 0 && end - runStart >= minSamples) {
      movements.push({ start: runStart, end, endsInPress });
    }
    runStart = -1;
  };

  for (let i = 0; i < samples.length; i++) {
    const s = samples[i] as Sample;
    if (s.kind !== 'm') {
      close(i, s.kind === 'd');
      continue;
    }
    if (runStart >= 0) {
      const prev = samples[i - 1] as Sample;
      if (s.t - prev.t >= pauseMs) close(i, false);
    }
    if (runStart < 0) runStart = i;
  }
  close(samples.length, false);
  return movements;
}
