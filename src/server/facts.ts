/** Sentences for country pages, built by fixed rules from the data. */
import { points, latest, at } from '@/lib/series'; import { num, withUnit } from '@/lib/format'; import type { Entity, Packed } from '@/lib/types'; import { doc, entity, rank } from './db';
export const the = (n: string) => (/^(United|Netherlands|Philippines|Maldives|Bahamas|Gambia|Marshall|Solomon|Channel|Cayman|Faroe|Isle|Virgin|Turks|British)/.test(n) ? 'the ' + n : n); export const cap = (s: string) => s[0].toUpperCase() + s.slice(1);
export function overview(e: Entity, I: Record<string, Packed>): string[] {
  const out: string[] = [], N = cap(the(e.name)), L = (i: string) => latest(I[i]);
  const p = L('population-total'), g = L('population-growth'); if (p) { const r = rank('population-total', e.code); out.push(`${N} had ${withUnit(p[1], '', 'count', 0).trim()} people in ${p[0]}${r ? `, number ${r.rank} of ${r.of} economies by population` : ''}.${g ? ` The population ${Math.abs(g[1]) < 0.05 ? 'was almost unchanged' : g[1] > 0 ? `grew by ${num(g[1], 1)}%` : `shrank by ${num(-g[1], 1)}%`} in ${g[0]}.` : ''}`); }
  const l = L('life-expectancy'), l0 = l && points(I['life-expectancy']).find(q => q[0] >= l[0] - 20); if (l) out.push(`Life expectancy was ${num(l[1], 1)} years in ${l[0]}${l0 && l0[0] < l[0] ? `, compared with ${num(l0[1], 1)} in ${l0[0]}` : ''}.`);
  const y = L('gdp-per-capita-ppp'), rg = e.region ? at(doc('gdp-per-capita-ppp').data[e.region], y?.[0] ?? 0) : null; if (y) out.push(`GDP per person, adjusted for price levels, was $${num(y[1], 0)} in ${y[0]}${rg ? `. The regional figure for ${entity(e.region!).name} was $${num(rg, 0)}` : ''}.`);
  const a = L('electricity-access'), n = L('internet-users'); if (a && n) out.push(`${a[1] > 99.4 && a[1] < 100 ? 'More than 99%' : num(a[1], 0) + '%'} of people had electricity in ${a[0]}, and ${num(n[1], 0)}% used the internet in ${n[0]}.`);
  return out;
}
export const KEY = ['population-total', 'gdp-per-capita-ppp', 'life-expectancy', 'gdp-growth', 'co2-per-capita', 'internet-users'];
