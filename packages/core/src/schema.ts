/**
 * Common cursor trajectory schema.
 *
 * Every dataset loader (Python) and the rrweb plugin (TypeScript) converts its
 * input into this shape, so that the same transforms and the same attacks run on
 * every source. See docs/trajectory-schema.md.
 */

/** m = pointer moved, d = button pressed, u = button released. */
export type SampleKind = 'm' | 'd' | 'u';

export interface Sample {
  /** Milliseconds since the start of the session. */
  t: number;
  /** CSS pixels (or screen pixels for desktop datasets). */
  x: number;
  y: number;
  kind: SampleKind;
}

export interface Session {
  sessionId: string;
  /**
   * Pseudonymous person id. Only present in evaluation data, where it is the
   * attacker's ground truth. Never produced by the browser plugin.
   */
  userId?: string;
  samples: Sample[];
}

const KINDS: ReadonlySet<string> = new Set(['m', 'd', 'u']);

export function isSampleKind(value: unknown): value is SampleKind {
  return typeof value === 'string' && KINDS.has(value);
}

/** Throws if samples are not finite or not in time order. */
export function assertValidSession(session: Session): void {
  let last = -Infinity;
  session.samples.forEach((s, i) => {
    if (!Number.isFinite(s.t) || !Number.isFinite(s.x) || !Number.isFinite(s.y)) {
      throw new Error(`session ${session.sessionId}: sample ${i} has a non-finite value`);
    }
    if (!isSampleKind(s.kind)) {
      throw new Error(`session ${session.sessionId}: sample ${i} has unknown kind ${String(s.kind)}`);
    }
    if (s.t < last) {
      throw new Error(`session ${session.sessionId}: sample ${i} goes back in time`);
    }
    last = s.t;
  });
}
