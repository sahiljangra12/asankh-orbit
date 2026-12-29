// Verified snapshot -> optimised public files under public/data/v1. Written in JavaScript on purpose, so the Python
// pipeline and the published files can be compared as two separate implementations (tests/scientific).
import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
const S = process.env.SNAPSHOT_DIR ?? 'snapshot/current', O = 'public/data/v1';
const J = f => JSON.parse(readFileSync(`${S}/${f}`, 'utf8'));
const man = J('manifest.json');
for (const [f, h] of Object.entries(man.files)) if (createHash('sha256').update(readFileSync(`${S}/${f}`)).digest('hex') !== h) throw new Error(`integrity check failed: ${f}`);
const ents = J('entities.json'), cat = J('catalog.json'), val = J('validation.json'), quar = J('quarantine.json');
const cross = existsSync(`${S}/crosscheck.json`) ? J('crosscheck.json') : { tests: [] };
const rules = JSON.parse(readFileSync('registry/data-rules.json', 'utf8'));
// Of the World Bank's 79 groups, publish the analytical regions, the income groups and a few widely used ones.
const KEEP = new Set(['AFE', 'AFW', 'ARB', 'EMU', 'EUU', 'LDC', 'OED', 'SST', 'FCV', 'LMY']);
const keep = e => ents[e].type !== 'aggregate' || ents[e].group !== 'other' || KEEP.has(e);
const obs = {};
const lines = gunzipSync(readFileSync(`${S}/observations.csv.gz`)).toString('utf8').split('\n');
for (let i = 1; i < lines.length; i++) {
  if (!lines[i]) continue;
  const [ind, e, y, v] = lines[i].split(',');
  if (!keep(e)) continue;
  ((obs[ind] ??= {})[e] ??= []).push([+y, +v]);
}
// 10 significant digits: more than any source reports, and enough for exact population counts.
const r = v => +v.toPrecision(10);
const pack = pts => { const s = pts[0][0], n = pts.at(-1)[0] - s + 1, v = Array(n).fill(null); for (const [y, x] of pts) v[y - s] = r(x); return { s, v }; };
rmSync('public/data', { recursive: true, force: true });
for (const d of ['indicators', 'countries', 'validation', 'csv']) mkdirSync(`${O}/${d}`, { recursive: true });
const W = (f, o) => writeFileSync(`${O}/${f}`, JSON.stringify(o));
const used = new Set(), byEntity = {}, light = [];
const cell = v => /[",\n]/.test(v) ? `"${v.replaceAll('"', '""')}"` : v;
for (const c of cat) {
  const data = {};
  let csv = 'entity_code,entity,entity_type,year,value\n';
  // Reference year: the latest year with at least 75% of the best country coverage. Rankings and map defaults use it.
  const cov = {};
  for (const e of Object.keys(obs[c.id]).sort()) {
    used.add(e); data[e] = pack(obs[c.id][e]);
    (byEntity[e] ??= {})[c.id] = data[e];
    for (const [y, v] of obs[c.id][e]) {
      if (ents[e].type !== 'aggregate') cov[y] = (cov[y] ?? 0) + 1;
      csv += [e, cell(ents[e].name), ents[e].type, y, v].join(',') + '\n';
    }
  }
  c.n_obs = Object.values(obs[c.id]).reduce((a, v) => a + v.length, 0);
  const best = Math.max(...Object.values(cov));
  c.ref_year = Math.max(...Object.keys(cov).map(Number).filter(y => cov[y] >= 0.75 * best));
  c.ref_n = cov[c.ref_year];
  c.cautions = rules.cautions.filter(x => x.indicators.includes(c.id)).map(({ entity, note }) => ({ entity, note }));
  c.withheld = (val[c.id].withheld ?? []).length;
  W(`indicators/${c.id}.json`, { schema: 1, version: man.version, meta: c, coverage: cov, data });
  W(`validation/${c.id}.json`, val[c.id]);
  writeFileSync(`${O}/csv/${c.id}.csv`, csv);
  light.push(Object.fromEntries(['id', 'source', 'code', 'topics', 'title', 'unit', 'kind', 'decimals', 'first_year', 'last_year', 'ref_year', 'ref_n', 'n_countries', 'n_obs', 'release', 'retrieved', 'license'].map(k => [k, c[k]])));
}
const all = Object.values(ents).filter(e => used.has(e.code)).sort((a, b) => a.name.localeCompare(b.name));
for (const e of all) if (e.type !== 'aggregate') W(`countries/${e.code}.json`, { schema: 1, version: man.version, entity: e, indicators: byEntity[e.code] });
const src = JSON.parse(readFileSync('pipeline/sources.json', 'utf8'));
W('manifest.json', { ...man, base: 'data/v1', n_published: light.reduce((a, l) => a + l.n_obs, 0) }); W('releases.json', man.history.slice().reverse());
W('countries.json', all.filter(e => e.type !== 'aggregate')); W('regions.json', all.filter(e => e.type === 'aggregate'));
W('indicators.json', light); W('sources.json', src); W('quarantine.json', quar); W('crosscheck.json', cross);
console.log(`published ${light.length} indicators, ${all.filter(e => e.type !== 'aggregate').length} economies, version ${man.version}`);
