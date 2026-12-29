import type { Packed, Pt } from './types';
export const points = (p?: Packed, from = -Infinity, to = Infinity): Pt[] => {
  const out: Pt[] = [];
  if (p) p.v.forEach((v, i) => { const y = p.s + i; if (v !== null && y >= from && y <= to) out.push([y, v]); });
  return out;
};
export const at = (p: Packed | undefined, y: number): number | null => p?.v[y - p.s] ?? null;
export const latest = (p?: Packed): Pt | null => { if (p) for (let i = p.v.length - 1; i >= 0; i--) if (p.v[i] !== null) return [p.s + i, p.v[i]!]; return null; };
/** The observation before the latest one, whatever the gap in years. */
export const previous = (p?: Packed): Pt | null => { const q = points(p); return q.length > 1 ? q[q.length - 2] : null; };
/** Latest year in which every listed series has a value. */
export function commonYear(ps: (Packed | undefined)[], max = Infinity): number | null {
  if (!ps.length || ps.some(p => !p)) return null;
  const hi = Math.min(max, ...ps.map(p => p!.s + p!.v.length - 1)), lo = Math.max(...ps.map(p => p!.s));
  for (let y = hi; y >= lo; y--) if (ps.every(p => at(p, y) !== null)) return y;
  return null;
}
