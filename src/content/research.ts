import { readFileSync } from 'node:fs';
const J = (id: string, f: string) => JSON.parse(readFileSync(`research/investigations/${id}/${f}`, 'utf8'));
export const results = (id: string) => J(id, 'results.json'); export const provenance = (id: string) => J(id, 'provenance.json');
const e = results('AO-2026-001'), i = results('AO-2026-002'), m = results('AO-2026-003'); const mil = (v: number) => Math.round(v / 1e6).toLocaleString('en-US'), pc = (v: number) => Math.round(v * 100);
export const STATUS = 'Computationally reproduced. Not peer reviewed';
export const STUDIES = [
  { id: 'AO-2026-001', title: 'Where people without electricity live now', question: 'How has access to electricity changed since 2000, and where do people without it live?', status: STATUS, date: '2026-12-29', finding: `The number without electricity fell from ${mil(e.without_total[e.start])} to ${mil(e.without_total[e.end])} million between ${e.start} and ${e.end}. In sub-Saharan Africa it rose, although access there more than doubled.`, topics: ['energy', 'infrastructure'] },
  { id: 'AO-2026-002', title: 'Richer countries live longer, but growth alone does not explain the gains', question: 'How does average income relate to life expectancy across countries?', status: STATUS, date: '2026-12-29', finding: `Twice the income goes with about ${i.per_doubling.est.toFixed(1)} more years of life across countries. Countries that grew faster since 1990 did not clearly gain more years.`, topics: ['health', 'economy'] },
  { id: 'AO-2026-003', title: 'What the world does not measure', question: 'Which development indicators have the biggest gaps, and whose data is missing?', status: STATUS, date: '2026-12-29', finding: `${100 - pc(m.filled)}% of the yearly values that could exist for ${m.from}–${m.to} are missing. Poverty and inequality data has the widest gaps.`, topics: ['poverty', 'governance'] },
];
