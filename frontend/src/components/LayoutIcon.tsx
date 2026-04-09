'use client';

import type { LayoutId } from './WorkspaceContext';

interface LayoutIconProps {
  layout: LayoutId;
  size?: number;
  active?: boolean;
}

/**
 * Renders a miniature SVG preview of the layout grid.
 */
export default function LayoutIcon({ layout, size = 26, active = false }: LayoutIconProps) {
  const gap = 1.5;
  const pad = 2;
  const w = size;
  const h = size * 0.7;
  const fill = active ? 'var(--text-primary)' : 'var(--text-tertiary)';

  const rects = getLayoutRects(layout, w, h, pad, gap);

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ display: 'block' }}>
      {rects.map((r, i) => (
        <rect key={i} x={r.x} y={r.y} width={r.w} height={r.h} rx={1} fill={fill} opacity={active ? 0.85 : 0.45} />
      ))}
    </svg>
  );
}

function getLayoutRects(layout: LayoutId, W: number, H: number, pad: number, gap: number) {
  const iw = W - pad * 2;
  const ih = H - pad * 2;

  switch (layout) {
    case '1x1':
      return [{ x: pad, y: pad, w: iw, h: ih }];
    case '2x1': {
      const cw = (iw - gap) / 2;
      return [
        { x: pad, y: pad, w: cw, h: ih },
        { x: pad + cw + gap, y: pad, w: cw, h: ih },
      ];
    }
    case '2x2': {
      const cw = (iw - gap) / 2;
      const ch = (ih - gap) / 2;
      return [
        { x: pad, y: pad, w: cw, h: ch },
        { x: pad + cw + gap, y: pad, w: cw, h: ch },
        { x: pad, y: pad + ch + gap, w: cw, h: ch },
        { x: pad + cw + gap, y: pad + ch + gap, w: cw, h: ch },
      ];
    }
    default:
      return [{ x: pad, y: pad, w: iw, h: ih }];
  }
}
