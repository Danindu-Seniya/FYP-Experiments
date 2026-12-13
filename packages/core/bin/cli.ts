#!/usr/bin/env node
/**
 * vpl-transform: read sessions as JSONL on stdin, apply a transform, write JSONL
 * to stdout. The Python harness calls this so that it evaluates exactly the
 * filter the browser runs.
 *
 *   vpl-transform --transform identity --seed 7 < in.jsonl > out.jsonl
 *   vpl-transform --transform resynth --params '{"duration":"fitts"}' < in.jsonl
 */
import { createInterface } from 'node:readline';
import { parseArgs } from 'node:util';
import { createRng } from '../src/rng.js';
import { formatSessionLine, parseSessionLine } from '../src/jsonl.js';
import { getTransform, listTransforms } from '../src/transforms/registry.js';

const { values } = parseArgs({
  options: {
    transform: { type: 'string', default: 'identity' },
    seed: { type: 'string', default: '0' },
    params: { type: 'string', default: '{}' },
    list: { type: 'boolean', default: false },
  },
});

if (values.list) {
  process.stdout.write(listTransforms().join('\n') + '\n');
  process.exit(0);
}

const transform = getTransform(values.transform, JSON.parse(values.params) as Record<string, unknown>);
const seed = Number.parseInt(values.seed, 10);
if (!Number.isInteger(seed)) throw new Error('--seed must be an integer');

const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
let lineNo = 0;
for await (const line of rl) {
  lineNo++;
  if (line.trim() === '') continue;
  try {
    // One RNG per session, seeded from the run seed and line number, so results
    // do not depend on how sessions are batched.
    const out = transform.apply(parseSessionLine(line), createRng(seed * 1_000_003 + lineNo));
    process.stdout.write(formatSessionLine(out) + '\n');
  } catch (err) {
    process.stderr.write(`line ${lineNo}: ${(err as Error).message}\n`);
    process.exit(1);
  }
}
