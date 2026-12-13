import type { Session } from '../schema.js';
import type { Rng } from '../rng.js';

/**
 * A transform maps a session to a protected session. Transforms run in the
 * browser (rrweb plugin) and in the evaluation harness (through the CLI), so
 * the evaluated code is the code that ships.
 *
 * Rules every transform keeps:
 * - press and release samples are unchanged (click position and time = intent);
 * - output samples are in time order;
 * - the same seed gives the same output.
 */
export interface Transform {
  readonly name: string;
  readonly params: Readonly<Record<string, unknown>>;
  apply(session: Session, rng: Rng): Session;
}

export type TransformFactory = (params?: Record<string, unknown>) => Transform;

/** Merge user params over defaults, rejecting unknown keys and non-numbers. */
export function resolveParams<T extends Record<string, number | string>>(
  name: string,
  defaults: T,
  params: Record<string, unknown> = {},
): T {
  const out: Record<string, number | string> = { ...defaults };
  for (const [k, v] of Object.entries(params)) {
    if (!(k in defaults)) {
      throw new Error(`${name}: unknown parameter "${k}". Known: ${Object.keys(defaults).join(', ')}`);
    }
    if (typeof defaults[k] !== typeof v) {
      throw new Error(`${name}: parameter "${k}" must be a ${typeof defaults[k]}`);
    }
    if (typeof v === 'number' && !Number.isFinite(v)) {
      throw new Error(`${name}: parameter "${k}" must be finite`);
    }
    out[k] = v as number | string;
  }
  return out as T;
}

/** Standard normal sample (Box-Muller). */
export function gaussian(rng: () => number): number {
  let u = 0;
  while (u === 0) u = rng();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rng());
}
