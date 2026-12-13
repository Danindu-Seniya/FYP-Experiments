import type { Session } from './schema.js';
import type { Rng } from './rng.js';

/**
 * A transform maps a session to a protected session. Transforms run in the
 * browser (rrweb plugin) and in the evaluation harness (through the CLI), so
 * the evaluated code is the code that ships.
 *
 * M1 provides only the identity transform, which the harness uses as the "raw"
 * condition. M2 adds noise, coarsening, resampling and minimum-jerk re-synthesis.
 */
export interface Transform {
  readonly name: string;
  apply(session: Session, rng: Rng): Session;
}

export const identity: Transform = {
  name: 'identity',
  apply: (session) => ({ ...session, samples: session.samples.map((s) => ({ ...s })) }),
};

const REGISTRY = new Map<string, Transform>([[identity.name, identity]]);

export function getTransform(name: string): Transform {
  const t = REGISTRY.get(name);
  if (!t) {
    throw new Error(`unknown transform "${name}". Known: ${[...REGISTRY.keys()].join(', ')}`);
  }
  return t;
}

export function listTransforms(): string[] {
  return [...REGISTRY.keys()];
}
