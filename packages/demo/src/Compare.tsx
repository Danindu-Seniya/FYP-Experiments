import { useMemo, useState } from 'react';
import type { eventWithTime } from 'rrweb';
import { listTransforms } from '@vpl/core';
import {
  clicks,
  createCursorPrivacy,
  deadClicks,
  heatmap,
  heatmapSimilarity,
  movePoints,
  rageClicks,
} from '@vpl/rrweb-plugin';
import { ReplayPane } from './ReplayPane';
import type { Recording } from './recording';

const LIVE = 'live (resynth, recorded in the browser)';

function refilter(raw: eventWithTime[], transform: string): eventWithTime[] {
  const out: eventWithTime[] = [];
  const p = createCursorPrivacy({ transform, seed: 1 });
  const emit = p.wrap((e) => out.push(e as eventWithTime));
  raw.forEach((e) => emit(e));
  p.flush();
  return out;
}

function download(name: string, events: eventWithTime[]) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(events)], { type: 'application/json' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  a.click();
  URL.revokeObjectURL(url);
}

export function Compare({ recording, onRestart }: { recording: Recording; onRestart: () => void }) {
  const [choice, setChoice] = useState(LIVE);
  const raw = recording.raw;
  const filtered = useMemo(
    () => (choice === LIVE ? recording.protectedEvents : refilter(raw, choice)),
    [choice, raw, recording.protectedEvents],
  );

  const meta = raw.find((e) => e.type === 4)?.data as { width: number; height: number } | undefined;
  const width = meta?.width ?? 1280;
  const height = meta?.height ?? 800;
  const scale = Math.min(1, 560 / width);

  const m = useMemo(() => {
    const a = movePoints(raw);
    const b = movePoints(filtered);
    const ha = heatmap(a, width, height);
    const hb = heatmap(b, width, height);
    const ca = clicks(raw);
    const cb = clicks(filtered);
    return {
      ha,
      hb,
      rows: [
        ['Cursor positions sent', a.length, b.length],
        ['Clicks', ca.length, cb.length],
        ['Clicks identical', '', JSON.stringify(ca) === JSON.stringify(cb) ? 'yes' : 'no'],
        ['Rage-click bursts', rageClicks(ca).length, rageClicks(cb).length],
        ['Dead clicks', deadClicks(raw).length, deadClicks(filtered).length],
        ['Move heatmap similarity to raw', '1.00', heatmapSimilarity(ha, hb).toFixed(2)],
      ] as [string, string | number, string | number][],
    };
  }, [raw, filtered, width, height]);

  return (
    <div className="compare">
      <div className="toolbar">
        <label>
          Filter{' '}
          <select data-testid="filter" value={choice} onChange={(e) => setChoice(e.target.value)}>
            <option>{LIVE}</option>
            {listTransforms()
              .filter((t) => t !== 'identity')
              .map((t) => (
                <option key={t}>{t}</option>
              ))}
          </select>
        </label>
        <button className="secondary" onClick={() => download('raw.json', raw)}>
          Download raw
        </button>
        <button className="secondary" onClick={() => download('protected.json', filtered)}>
          Download protected
        </button>
        <button onClick={onRestart}>Record again</button>
      </div>

      <table className="metrics" data-testid="metrics">
        <thead>
          <tr>
            <th />
            <th>Raw</th>
            <th>Protected</th>
          </tr>
        </thead>
        <tbody>
          {m.rows.map(([k, a, b]) => (
            <tr key={k}>
              <td>{k}</td>
              <td>{a}</td>
              <td data-testid={`protected-${k}`}>{b}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="panes">
        <ReplayPane title="Raw recording" events={raw} heat={m.ha} colour="#d9480f" {...{ width, height, scale }} />
        <ReplayPane
          title="Protected recording"
          events={filtered}
          heat={m.hb}
          colour="#2b6cb0"
          {...{ width, height, scale }}
        />
      </div>
    </div>
  );
}
