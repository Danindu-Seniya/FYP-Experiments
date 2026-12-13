import { describe, expect, it } from 'vitest';
import { heatmap, heatmapSimilarity, rageClicks } from '../src/index.js';

describe('analytics', () => {
  it('finds a rage-click burst', () => {
    const pts = [0, 200, 400, 600, 3000].map((t, i) => ({ t, x: 100 + i, y: 100 }));
    expect(rageClicks(pts)).toEqual([{ t: 0, x: 100, y: 100, count: 4 }]);
  });

  it('ignores clicks that are far apart', () => {
    const pts = [0, 200, 400].map((t, i) => ({ t, x: i * 100, y: 0 }));
    expect(rageClicks(pts)).toEqual([]);
  });

  it('heatmap similarity is 1 for the same points and 0 for disjoint ones', () => {
    const a = heatmap([{ t: 0, x: 10, y: 10 }], 100, 100, 20);
    const b = heatmap([{ t: 0, x: 90, y: 90 }], 100, 100, 20);
    expect(heatmapSimilarity(a, a)).toBe(1);
    expect(heatmapSimilarity(a, b)).toBe(0);
  });
});
