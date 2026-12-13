import { coarsen, identity, noise, resample, throttle } from './baselines.js';
import { resynth } from './resynth.js';
import type { Transform, TransformFactory } from './types.js';

const REGISTRY = new Map<string, TransformFactory>([
  ['identity', identity],
  ['noise', noise],
  ['coarsen', coarsen],
  ['resample', resample],
  ['throttle', throttle],
  ['resynth', resynth],
]);

export function getTransform(name: string, params?: Record<string, unknown>): Transform {
  const factory = REGISTRY.get(name);
  if (!factory) {
    throw new Error(`unknown transform "${name}". Known: ${[...REGISTRY.keys()].join(', ')}`);
  }
  return factory(params);
}

export function listTransforms(): string[] {
  return [...REGISTRY.keys()];
}
