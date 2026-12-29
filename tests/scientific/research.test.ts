/** Pass B. Rebuilds the main results of each investigation in TypeScript, from the frozen data, without the Python code. */
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { ols, pearson, spearman, median } from '@/lib/stats';
const R = (i: string) => `research/investigations/${i}/`, J = (p: string) => JSON.parse(readFileSync(p, 'utf8')), csv = (i: string) => gunzipSync(readFileSync(R(i) + 'data.csv.gz')).toString().trim().split('\n').slice(1).map(l => l.split(','));
const near = (a: number, b: number, rel = 1e-4) => expect(Math.abs(a - b)).toBeLessThanOrEqual(Math.max(1e-9, Math.abs(b) * rel));
describe('AO-2026-001 electricity access', () => {
  const E = J(R('AO-2026-001') + 'entities.json'), res = J(R('AO-2026-001') + 'results.json'), D: Record<string, Map<string, number>> = {}; for (const [i, e, y, v] of csv('AO-2026-001')) (D[i] ??= new Map()).set(e + y, +v);
  const acc = D['electricity-access'], pop = D['population-total'], years = Array.from({ length: res.end - res.start + 1 }, (_, k) => res.start + k), panel = Object.keys(E).filter(e => E[e].type !== 'aggregate' && years.every(y => acc.has(e + y) && pop.has(e + y))), without = (y: number, f = (_: string) => true) => panel.filter(f).reduce((s, e) => s + (1 - acc.get(e + y)! / 100) * pop.get(e + y)!, 0);
  it('uses the same countries', () => expect(panel.length).toBe(res.panel_n));
  it('counts the same people without access', () => { near(without(res.start), res.without_total[res.start]); near(without(res.end), res.without_total[res.end]); });
  it('agrees for sub-Saharan Africa and the fixed-population case', () => { const f = (e: string) => E[e].region === 'SSF'; near(without(res.end, f), res.ssa.without_end); near(panel.filter(f).reduce((s, e) => s + (1 - acc.get(e + res.end)! / 100) * pop.get(e + res.start)!, 0), res.ssa.without_end_if_population_fixed); });
});
describe('AO-2026-002 income and life expectancy', () => {
  const E = J(R('AO-2026-002') + 'entities.json'), res = J(R('AO-2026-002') + 'results.json'), D: Record<string, Map<string, number>> = {}; for (const [i, e, y, v] of csv('AO-2026-002')) (D[i] ??= new Map()).set(e + y, +v);
  const g = D['gdp-per-capita-ppp'], l = D['life-expectancy'], eco = Object.keys(E).filter(e => E[e].type !== 'aggregate'), xy = (y: number) => eco.filter(e => g.has(e + y) && l.has(e + y));
  it('gives the same slope, robust interval and fit', () => { const k = xy(res.year), r = ols(k.map(e => l.get(e + res.year)!), [k.map(e => Math.log10(g.get(e + res.year)!))]); expect(r.n).toBe(res.main.n); near(r.coef[1], res.main.slope); near(r.se[1], res.main.se); near(r.ci[1][0], res.main.lo); near(r.r2, res.main.r2); near(spearman(k.map(e => g.get(e + res.year)!), k.map(e => l.get(e + res.year)!)).r, res.main.spearman); });
  it('gives the same weak link between changes', () => { const k = eco.filter(e => [1990, res.year].every(y => g.has(e + y) && l.has(e + y))), a = k.map(e => Math.log10(g.get(e + res.year)! / g.get(e + 1990)!)), b = k.map(e => l.get(e + res.year)! - l.get(e + 1990)!); expect(k.length).toBe(res.changes.n); near(pearson(a, b).r, res.changes.pearson); near(spearman(a, b).r, res.changes.spearman); });
});
describe('AO-2026-003 missing data', () => {
  const E = J(R('AO-2026-003') + 'entities.json'), res = J(R('AO-2026-003') + 'results.json'), I = J(R('AO-2026-003') + 'indicators.json') as any[], eco = Object.keys(E).filter(e => E[e].type !== 'aggregate'), use = I.filter(i => i.first_year <= 2014 && i.last_year >= 2022 && i.active_years >= 8).map(i => i.id), y = new Map(csv('AO-2026-003').map(r => [r[0] + r[1], +r[3]]));
  it('agrees on the overall share and the median indicator', () => { const f = use.map(i => eco.reduce((s, e) => s + (y.get(i + e) ?? 0), 0) / eco.length / 10); expect(use.length).toBe(res.indicators); near(f.reduce((a, b) => a + b, 0) / f.length, res.filled); near(median(f), res.median_indicator); expect(f.filter(v => v < 0.5).length).toBe(res.under_half); });
});
