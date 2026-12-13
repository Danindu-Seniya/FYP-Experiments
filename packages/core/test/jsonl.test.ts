import { describe, expect, it } from 'vitest';
import { createRng, formatSessionLine, getTransform, parseSessionLine } from '../src/index.js';

const line = '{"session_id":"a","user_id":"u1","samples":[[0,1,2,"m"],[16,3,4,"m"],[30,3,4,"d"]]}';

describe('JSONL wire format', () => {
  it('round-trips a session', () => {
    expect(formatSessionLine(parseSessionLine(line))).toBe(line);
  });

  it('rejects unknown sample kinds', () => {
    expect(() => parseSessionLine('{"session_id":"a","samples":[[0,1,2,"z"]]}')).toThrow(/unknown kind/);
  });

  it('rejects samples that go back in time', () => {
    expect(() => parseSessionLine('{"session_id":"a","samples":[[10,1,2,"m"],[5,1,2,"m"]]}')).toThrow(/back in time/);
  });
});

describe('transforms', () => {
  it('identity returns an equal but separate copy', () => {
    const s = parseSessionLine(line);
    const out = getTransform('identity').apply(s, createRng(1));
    expect(out).toEqual(s);
    expect(out.samples[0]).not.toBe(s.samples[0]);
  });

  it('unknown transform names fail loudly', () => {
    expect(() => getTransform('nope')).toThrow(/unknown transform/);
  });

  it('the RNG is deterministic for a seed', () => {
    const a = createRng(42);
    const b = createRng(42);
    expect([a(), a(), a()]).toEqual([b(), b(), b()]);
  });
});
