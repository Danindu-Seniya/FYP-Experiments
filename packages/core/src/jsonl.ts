import { assertValidSession, isSampleKind, type Session } from './schema.js';

/**
 * Wire format shared with the Python harness: one session per line,
 *   {"session_id": "...", "user_id": "...", "samples": [[t, x, y, "m"|"d"|"u"], ...]}
 * Compact arrays keep large datasets small on disk.
 */
interface WireSession {
  session_id: string;
  user_id?: string;
  samples: [number, number, number, string][];
}

export function parseSessionLine(line: string): Session {
  const raw = JSON.parse(line) as WireSession;
  if (typeof raw.session_id !== 'string' || !Array.isArray(raw.samples)) {
    throw new Error('line is not a session: needs session_id and samples');
  }
  const session: Session = {
    sessionId: raw.session_id,
    samples: raw.samples.map(([t, x, y, kind], i) => {
      if (!isSampleKind(kind)) throw new Error(`sample ${i}: unknown kind ${String(kind)}`);
      return { t, x, y, kind };
    }),
  };
  if (raw.user_id !== undefined) session.userId = raw.user_id;
  assertValidSession(session);
  return session;
}

export function formatSessionLine(session: Session): string {
  const wire: WireSession = {
    session_id: session.sessionId,
    ...(session.userId !== undefined ? { user_id: session.userId } : {}),
    samples: session.samples.map((s) => [s.t, s.x, s.y, s.kind]),
  };
  return JSON.stringify(wire);
}
