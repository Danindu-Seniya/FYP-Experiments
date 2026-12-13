import type { Sample, Session } from './schema.js';
import { segment, type Movement, type SegmentOptions } from './segment.js';

/**
 * The intent of a movement: what analytics need from it. A transform may
 * replace everything about a movement's path except this.
 */
export interface MovementIntent {
  startX: number;
  startY: number;
  endX: number;
  endY: number;
  /** Time of the first and last move sample, ms. */
  t0: number;
  t1: number;
  endsInPress: boolean;
}

export function intentOf(samples: readonly Sample[], m: Movement): MovementIntent {
  const a = samples[m.start] as Sample;
  const b = samples[m.end - 1] as Sample;
  return { startX: a.x, startY: a.y, endX: b.x, endY: b.y, t0: a.t, t1: b.t, endsInPress: m.endsInPress };
}

export function intents(session: Session, options: Partial<SegmentOptions> = {}): MovementIntent[] {
  return segment(session, options).map((m) => intentOf(session.samples, m));
}

/**
 * Rebuild a session by replacing each movement's samples with new ones. Samples
 * outside movements (presses, releases, short runs) are kept as they are. The
 * replacement must stay inside the movement's time span so order is preserved.
 */
export function replaceMovements(
  session: Session,
  movements: readonly Movement[],
  replace: (samples: readonly Sample[], m: Movement) => Sample[],
): Session {
  const out: Sample[] = [];
  let i = 0;
  for (const m of movements) {
    for (; i < m.start; i++) out.push({ ...(session.samples[i] as Sample) });
    out.push(...replace(session.samples, m));
    i = m.end;
  }
  for (; i < session.samples.length; i++) out.push({ ...(session.samples[i] as Sample) });
  return { ...session, samples: out };
}
