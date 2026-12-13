import { useEffect, useRef } from 'react';
import { Replayer, type eventWithTime } from 'rrweb';
import type { Heatmap } from '@vpl/rrweb-plugin';

interface Props {
  title: string;
  events: eventWithTime[];
  heat: Heatmap;
  colour: string;
  width: number;
  height: number;
  scale: number;
}

/** An rrweb replay with the cursor trail, and a heatmap of cursor positions over it. */
export function ReplayPane({ title, events, heat, colour, width, height, scale }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    if (!host.current || events.length < 2) return;
    host.current.innerHTML = '';
    const replayer = new Replayer(events, {
      root: host.current,
      mouseTail: { strokeStyle: colour, duration: 1500, lineWidth: 3 },
      skipInactive: true,
      speed: 2,
    });
    replayer.play();
    return () => replayer.destroy();
  }, [events, colour]);

  useEffect(() => {
    const ctx = canvas.current?.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, width, height);
    const max = Math.max(1, ...heat.counts);
    heat.counts.forEach((v, i) => {
      if (v === 0) return;
      const x = (i % heat.cols) * heat.cell;
      const y = Math.floor(i / heat.cols) * heat.cell;
      ctx.fillStyle = colour;
      ctx.globalAlpha = 0.15 + 0.6 * (v / max);
      ctx.fillRect(x, y, heat.cell, heat.cell);
    });
    ctx.globalAlpha = 1;
  }, [heat, colour, width, height]);

  return (
    <section className="pane">
      <h3>{title}</h3>
      <div className="stage" style={{ width: width * scale, height: height * scale }}>
        <div className="scaled" style={{ width, height, transform: `scale(${scale})` }}>
          <div ref={host} className="replayer" />
        </div>
      </div>
      <div className="caption">Cursor heatmap</div>
      <div className="stage heat" style={{ width: width * scale, height: height * scale }}>
        <canvas
          ref={canvas}
          width={width}
          height={height}
          data-testid={`heat-${title.split(' ')[0]?.toLowerCase()}`}
          style={{ width: width * scale, height: height * scale }}
        />
      </div>
    </section>
  );
}
