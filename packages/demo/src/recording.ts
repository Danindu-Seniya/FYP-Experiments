import { record, type eventWithTime } from 'rrweb';
import { createCursorPrivacy, type CursorPrivacyStats } from '@vpl/rrweb-plugin';

/**
 * One rrweb recorder, two outputs: the raw stream (what a replay vendor
 * receives today) and the protected stream (what it receives with the privacy
 * layer). In a real site only the protected stream would be uploaded.
 */
export interface Recording {
  raw: eventWithTime[];
  protectedEvents: eventWithTime[];
  stats: CursorPrivacyStats;
}

let stopFn: (() => void) | undefined;
let current: Recording | undefined;
let flushAndStats: (() => CursorPrivacyStats) | undefined;

export function startRecording(): void {
  if (stopFn) return;
  const raw: eventWithTime[] = [];
  const protectedEvents: eventWithTime[] = [];
  const privacy = createCursorPrivacy(); // resynth with quantised durations, fresh seed
  const protectedEmit = privacy.wrap((e) => protectedEvents.push(e as eventWithTime));
  stopFn =
    record({
      emit(event, isCheckout) {
        raw.push(event);
        protectedEmit(event, isCheckout);
      },
      // Mask all text and inputs: this demo is about the cursor, not content.
      maskAllInputs: true,
      sampling: { mousemove: 50 },
    }) ?? undefined;
  current = { raw, protectedEvents, stats: privacy.stats() };
  flushAndStats = () => {
    privacy.flush();
    return privacy.stats();
  };
}

export function stopRecording(): Recording | undefined {
  stopFn?.();
  stopFn = undefined;
  if (current && flushAndStats) current.stats = flushAndStats();
  return current;
}

export function lastRecording(): Recording | undefined {
  return current;
}
