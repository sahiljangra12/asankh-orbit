/** Deterministic question parser. It finds the place, indicator, period and task in a sentence, and asks when a word has several meanings. */
import type { Entity, Light } from './types';
export type Intent = 'value' | 'trend' | 'compare' | 'rank' | 'relate' | 'download';
export interface Choice { label: string; id: string; note?: string }
export interface Parsed {
  text: string; entities: Entity[]; indicators: Light[]; from?: number; to?: number; intent: Intent; order: 'high' | 'low'; limit: number; group?: Entity;
  ambiguousIndicator?: Choice[]; ambiguousEntity?: { word: string; choices: Choice[] }; corrected: string[]; suggestions: Light[];
}
export const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/₂/g, '2').replace(/[’']s\b/g, '').replace(/\bu\.s\.a?\.?/g, 'usa').replace(/\bu\.k\.?/g, 'uk').replace(/&/g, ' and ').replace(/[^a-z0-9.%-]+/g, ' ').replace(/\.(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const ALIAS: Record<string, string> = {
  usa: 'USA', america: 'USA', 'united states of america': 'USA', 'the states': 'USA', uk: 'GBR', britain: 'GBR', 'great britain': 'GBR', england: 'GBR', russia: 'RUS', 'south korea': 'KOR', 'north korea': 'PRK', iran: 'IRN', egypt: 'EGY', venezuela: 'VEN', syria: 'SYR', yemen: 'YEM', laos: 'LAO', vietnam: 'VNM', 'viet nam': 'VNM', turkey: 'TUR', turkiye: 'TUR', 'ivory coast': 'CIV', 'cape verde': 'CPV', czechia: 'CZE', 'czech republic': 'CZE', slovakia: 'SVK', kyrgyzstan: 'KGZ', macedonia: 'MKD', swaziland: 'SWZ', eswatini: 'SWZ', burma: 'MMR', myanmar: 'MMR', 'hong kong': 'HKG', macau: 'MAC', macao: 'MAC', palestine: 'PSE', gaza: 'PSE', 'west bank': 'PSE', bahamas: 'BHS', gambia: 'GMB', micronesia: 'FSM', brunei: 'BRN', uae: 'ARE', emirates: 'ARE', drc: 'COD', 'dr congo': 'COD', 'democratic republic of congo': 'COD', 'democratic republic of the congo': 'COD', 'republic of congo': 'COG', 'republic of the congo': 'COG', holland: 'NLD', 'east timor': 'TLS', bharat: 'IND', ksa: 'SAU', 'saint lucia': 'LCA', 'saint kitts': 'KNA', 'saint vincent': 'VCT', somalia: 'SOM', nauru: 'NRU', 'puerto rico': 'PRI',
  world: 'WLD', global: 'WLD', globally: 'WLD', worldwide: 'WLD', 'south asia': 'SAS', 'sub-saharan africa': 'SSF', 'sub saharan africa': 'SSF', 'latin america': 'LCN', 'east asia': 'EAS', 'north america': 'NAC', 'european union': 'EUU', eu: 'EUU', eurozone: 'EMU', 'euro area': 'EMU', oecd: 'OED', 'middle east': 'MEA', 'arab world': 'ARB', 'low income countries': 'LIC', 'low income': 'LIC', 'high income countries': 'HIC', 'high income': 'HIC', 'lower middle income': 'LMC', 'upper middle income': 'UMC', 'least developed countries': 'LDC', 'europe and central asia': 'ECS',
};
const UNSURE: Record<string, [string, string][]> = {
  congo: [['COD', ''], ['COG', '']], korea: [['KOR', ''], ['PRK', '']], africa: [['SSF', 'Main World Bank region south of the Sahara'], ['AFE', ''], ['AFW', '']], europe: [['EUU', 'The 27 member states'], ['ECS', 'Wider region, including Türkiye and Central Asia'], ['EMU', 'Members that use the euro']], asia: [['EAS', ''], ['SAS', '']], 'virgin islands': [['VIR', ''], ['VGB', '']],
};
/** Phrases with exactly one sensible reading. Longest match wins. */
const SYN: [string, string][] = [
  ['poorest countries', 'gdp-per-capita-ppp'], ['poorest country', 'gdp-per-capita-ppp'], ['poorest nations', 'gdp-per-capita-ppp'], ['poorest economies', 'gdp-per-capita-ppp'], ['richest countries', 'gdp-per-capita-ppp'], ['richest country', 'gdp-per-capita-ppp'], ['richest nations', 'gdp-per-capita-ppp'], ['richest economies', 'gdp-per-capita-ppp'], ['wealthiest countries', 'gdp-per-capita-ppp'], ['wealthiest country', 'gdp-per-capita-ppp'], ['wealthiest nations', 'gdp-per-capita-ppp'], ['wealthiest economies', 'gdp-per-capita-ppp'],
  ['population growth', 'population-growth'], ['population density', 'population-density'], ['urban population', 'urban-population-share'], ['urbanization', 'urban-population-share'], ['urbanisation', 'urban-population-share'], ['rural population', 'rural-population'], ['population', 'population-total'], ['how many people live', 'population-total'], ['people live in', 'population-total'],
  ['fertility', 'fertility-rate'], ['births per woman', 'fertility-rate'], ['birth rate', 'birth-rate'], ['death rate', 'death-rate'], ['migration', 'net-migration'], ['elderly', 'population-ages-65-plus'], ['old people', 'population-ages-65-plus'], ['aging', 'population-ages-65-plus'], ['ageing', 'population-ages-65-plus'],
  ['gdp growth', 'gdp-growth'], ['economic growth', 'gdp-growth'], ['real gdp per capita', 'gdp-per-capita-constant'], ['gdp per capita ppp', 'gdp-per-capita-ppp'], ['gdp per capita growth', 'gdp-per-capita-growth'], ['real gdp', 'gdp-constant'], ['nominal gdp per capita', 'gdp-per-capita'], ['nominal gdp', 'gdp-current'], ['gdp ppp', 'gdp-ppp'], ['ppp gdp', 'gdp-ppp'], ['inflation', 'inflation-consumer'], ['prices rising', 'inflation-consumer'], ['trade balance', 'trade-balance'], ['exports', 'exports-share-gdp'], ['imports', 'imports-share-gdp'], ['trade', 'trade-share-gdp'], ['foreign direct investment', 'fdi-inflows'], ['fdi', 'fdi-inflows'], ['government debt', 'government-debt'], ['public debt', 'government-debt'], ['national debt', 'government-debt'], ['remittances', 'remittances'], ['tax', 'tax-revenue'],
  ['gini', 'gini-index'], ['inequality', 'gini-index'], ['income inequality', 'gini-index'], ['extreme poverty', 'poverty-extreme'], ['bank account', 'account-ownership'],
  ['youth literacy', 'literacy-youth'], ['literacy', 'literacy-adult'], ['education expenditure', 'education-spending'], ['education spending', 'education-spending'], ['spending on education', 'education-spending'], ['primary enrollment', 'enrollment-primary'], ['secondary enrollment', 'enrollment-secondary'], ['tertiary enrollment', 'enrollment-tertiary'], ['university', 'enrollment-tertiary'], ['college', 'enrollment-tertiary'], ['years of schooling', 'mean-schooling'], ['out of school', 'out-of-school-primary'],
  ['life expectancy', 'life-expectancy'], ['how long do people live', 'life-expectancy'], ['infant mortality', 'infant-mortality'], ['child mortality', 'under5-mortality'], ['under-5 mortality', 'under5-mortality'], ['maternal mortality', 'maternal-mortality'], ['health expenditure', 'health-spending-gdp'], ['health spending', 'health-spending-gdp'], ['healthcare spending', 'health-spending-gdp'], ['doctors', 'physicians'], ['physicians', 'physicians'], ['nurses', 'nurses'], ['hospital beds', 'hospital-beds'], ['tuberculosis', 'tuberculosis-incidence'], ['hiv', 'hiv-prevalence'], ['diabetes', 'diabetes-prevalence'], ['stunting', 'stunting'], ['road deaths', 'road-traffic-deaths'],
  ['co2 per capita', 'co2-per-capita'], ['co2 emissions per capita', 'co2-per-capita'], ['carbon emissions per capita', 'co2-per-capita'], ['carbon footprint', 'co2-consumption-per-capita'], ['consumption-based', 'co2-consumption-per-capita'], ['methane', 'methane-emissions'], ['forest', 'forest-area'], ['deforestation', 'forest-area'], ['air pollution', 'pm25-exposure'], ['pm2.5', 'pm25-exposure'], ['protected areas', 'protected-terrestrial'], ['water stress', 'water-stress'], ['freshwater', 'freshwater-per-capita'],
  ['renewable electricity', 'renewable-electricity-share'], ['renewable electricity share', 'renewable-electricity-share'], ['renewable energy consumption', 'renewable-energy-share'], ['solar', 'solar-electricity-share'], ['wind', 'wind-electricity-share'], ['fossil', 'fossil-electricity-share'], ['nuclear', 'electricity-nuclear'], ['coal', 'electricity-coal'], ['hydro', 'electricity-hydro'], ['access to electricity', 'electricity-access'], ['electricity access', 'electricity-access'], ['electrification', 'electricity-access'], ['electricity consumption', 'electricity-demand-per-capita'], ['electricity use', 'electricity-demand-per-capita'], ['clean cooking', 'clean-cooking'], ['carbon intensity of electricity', 'electricity-carbon-intensity'],
  ['internet access', 'internet-users'], ['internet', 'internet-users'], ['online', 'internet-users'], ['broadband', 'broadband'], ['mobile phone', 'mobile-subscriptions'], ['mobile', 'mobile-subscriptions'], ['cell phone', 'mobile-subscriptions'],
  ['youth unemployment', 'unemployment-youth'], ['female unemployment', 'unemployment-female'], ['unemployment', 'unemployment'], ['jobless', 'unemployment'], ['female labor participation', 'labor-participation-female'], ['female labor force', 'labor-participation-female'], ['women in the workforce', 'labor-participation-female'], ['labor force participation', 'labor-participation'], ['labour force participation', 'labor-participation'], ['productivity', 'labor-productivity'],
  ['cereal yield', 'cereal-yield'], ['crop yield', 'cereal-yield'], ['fertilizer', 'fertilizer-consumption'], ['undernourishment', 'undernourishment'], ['hunger', 'undernourishment'], ['food insecurity', 'food-insecurity'], ['agricultural land', 'agricultural-land'], ['drinking water', 'water-basic'], ['sanitation', 'sanitation-basic'], ['logistics', 'logistics-index'], ['rail', 'rail-lines'], ['air passengers', 'air-passengers'],
  ['women in parliament', 'women-parliament'], ['human development', 'hdi'], ['hdi', 'hdi'], ['gender inequality', 'gender-inequality-index'], ['foreign aid', 'oda-received-gni'], ['research and development', 'rd-expenditure'], ['r and d', 'rd-expenditure'], ['research spending', 'rd-expenditure'], ['patents', 'patents-resident'], ['researchers', 'researchers'], ['journal articles', 'journal-articles'], ['scientific publications', 'journal-articles'], ['slums', 'slum-population'],
];
/** Phrases that professionals use for several different measures. The interface shows the choices instead of picking one. */
const MULTI: Record<string, [string, string][]> = {
  'gdp per capita': [['gdp-per-capita-ppp', 'Best for comparing living standards between countries'], ['gdp-per-capita-constant', 'Best for change over time, inflation removed'], ['gdp-per-capita', 'At market exchange rates and each year’s prices']],
  'income per person': [['gdp-per-capita-ppp', 'Adjusted for price levels'], ['gni-per-capita-atlas', 'Used for World Bank income groups']],
  gdp: [['gdp-current', 'Size at market exchange rates'], ['gdp-constant', 'Real size over time, inflation removed'], ['gdp-ppp', 'Size adjusted for price levels']],
  economy: [['gdp-current', 'Size at market exchange rates'], ['gdp-growth', 'Yearly real growth']],
  poverty: [['poverty-extreme', 'International extreme poverty line'], ['poverty-upper-middle', 'Higher international line'], ['poverty-national', 'Each country’s own line, not comparable between countries']],
  emissions: [['co2-per-capita', 'CO₂ per person'], ['co2-emissions', 'Total CO₂'], ['ghg-emissions', 'All greenhouse gases']],
  'co2 emissions': [['co2-emissions', 'Total for the country'], ['co2-per-capita', 'Per person'], ['co2-consumption-per-capita', 'Counts imported goods']], 'carbon emissions': [['co2-emissions', 'Total for the country'], ['co2-per-capita', 'Per person'], ['co2-consumption-per-capita', 'Counts imported goods']], co2: [['co2-emissions', 'Total for the country'], ['co2-per-capita', 'Per person']],
  'renewable energy': [['renewable-electricity-share', 'Share of electricity only'], ['renewable-energy-share', 'Share of all energy, including heat and transport']], renewables: [['renewable-electricity-share', 'Share of electricity only'], ['renewable-energy-share', 'Share of all energy, including heat and transport']],
  mortality: [['under5-mortality', 'Children under 5'], ['infant-mortality', 'First year of life'], ['maternal-mortality', 'Mothers'], ['death-rate', 'All ages, not adjusted for age']],
  electricity: [['electricity-access', 'Share of people with a connection'], ['electricity-demand-per-capita', 'Use per person'], ['electricity-generation', 'Total produced']],
  enrollment: [['enrollment-primary', ''], ['enrollment-secondary', ''], ['enrollment-tertiary', '']], education: [['mean-schooling', 'Years completed by adults'], ['education-spending', 'Public spending'], ['literacy-adult', 'Adults who can read']], health: [['life-expectancy', ''], ['health-spending-gdp', ''], ['under5-mortality', '']],
};
export function lev(a: string, b: string, max = 2): number {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let p = Array.from({ length: b.length + 1 }, (_, i) => i), pp: number[] = [];
  for (let i = 1; i <= a.length; i++) { const c = [i]; for (let j = 1; j <= b.length; j++) { c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], pp[j - 2] + 1); } pp = p; p = c; }
  return p[b.length];
}
const STOP = new Set('the a an of in on for and or to is was are were what which show me compare with between from since until by versus vs how has have had been changed change over time last year years countries country highest lowest most least top bottom rank ranking share rate per capita data download trend trends chart graph map current latest total average history did does do many much people live region regions world'.split(' '));
export class Asker {
  names = new Map<string, Entity>(); byCode = new Map<string, Entity>(); ind = new Map<string, Light>(); syn = new Map<string, string>(); vocab: string[];
  constructor(ents: Entity[], inds: Light[]) {
    for (const e of ents) this.byCode.set(e.code, e);
    for (const e of ents) { const n = norm(e.name); this.names.set(n, e); this.names.set(n.replace(/\b(rep|republic|islamic|dem|arab|fed|sts|rb|pdr)\b/g, '').replace(/\s+/g, ' ').trim(), e); if (e.type !== 'aggregate') this.names.set(e.code.toLowerCase(), e); }
    for (const w of ['and', 'are', 'can', 'mar', 'per', 'tha', 'fin', 'pan', 'sen', 'ton', 'gab', 'men', 'bel', 'nor', 'mus', 'cub', 'rus', '']) if (!ents.some(e => norm(e.name) === w)) this.names.delete(w);
    for (const w of Object.keys(UNSURE)) this.names.delete(w); // “Congo, Rep.” must not claim the plain word Congo
    for (const [a, c] of Object.entries(ALIAS)) { const e = this.byCode.get(c); if (e) this.names.set(a, e); }
    for (const i of inds) { this.ind.set(i.id, i); this.syn.set(norm(i.title), i.id); this.syn.set(i.code.toLowerCase(), i.id); }
    for (const [w, id] of SYN) if (this.ind.has(id)) this.syn.set(w, id);
    this.vocab = [...new Set([...this.names.keys(), ...this.syn.keys(), ...Object.keys(MULTI), ...Object.keys(UNSURE)].flatMap(k => k.split(' ')).filter(w => w.length >= 5))];
  }
  parse(raw: string, force: { indicator?: string; entity?: string } = {}): Parsed {
    let q = ` ${norm(raw)} `; const corrected: string[] = [], known = new Set(this.vocab);
    q = ` ${q.trim().split(' ').map(w => { if (w.length < 5 || known.has(w) || STOP.has(w) || /\d/.test(w) || known.has(w.replace(/s$/, '')) || known.has(w + 's')) return w; const m = this.vocab.map(v => [lev(w, v, w.length >= 8 ? 2 : 1), v] as const).filter(x => x[0] <= (w.length >= 8 ? 2 : 1)).sort((a, b) => a[0] - b[0])[0]; if (m && m[0] > 0) { corrected.push(`${w} → ${m[1]}`); return m[1]; } return w; }).join(' ')} `;
    const out: Parsed = { text: raw, entities: [], indicators: [], intent: 'value', order: /\b(lowest|least|smallest|fewest|bottom|worst|poorest)\b/.test(q) ? 'low' : 'high', limit: 10, corrected, suggestions: [] };
    // Period
    const ys = [...q.matchAll(/\b(1[89]\d\d|20\d\d)\b/g)].map(m => +m[1]);
    if (/\b(since|after|from)\s+(1[89]\d\d|20\d\d)\b/.test(q) && ys.length === 1) out.from = ys[0]; else if (/\b(until|before|to)\s+(1[89]\d\d|20\d\d)\b/.test(q) && ys.length === 1) out.to = ys[0]; else if (ys.length >= 2) { out.from = Math.min(...ys); out.to = Math.max(...ys); } else if (ys.length === 1) out.from = out.to = ys[0];
    const lim = q.match(/\b(?:top|bottom)\s+(\d{1,2})\b|\b(\d{1,2})\s+(?:highest|lowest|largest|smallest|most|least)\b/); if (lim) out.limit = Math.max(1, Math.min(50, +(lim[1] ?? lim[2])));
    let rest = q; const eat = (w: string) => { rest = rest.replace(` ${w} `, '  '); };
    // Indicators first, so "Internet access" is gone before places are matched. Longest phrase wins.
    const phrases = [...this.syn.keys(), ...Object.keys(MULTI)].sort((a, b) => b.length - a.length);
    if (force.indicator && this.ind.has(force.indicator)) out.indicators.push(this.ind.get(force.indicator)!);
    for (const p of phrases) {
      const hit = [p, p + 's', p.replace(/s$/, '')].find(w => rest.includes(` ${w} `)); if (!hit) continue;
      const multi = !this.syn.has(p) || (MULTI[p] && !SYN.some(s => s[0] === p) && norm(this.ind.get(this.syn.get(p)!)?.title ?? '') !== p);
      if (multi) { const ch = MULTI[p].filter(c => this.ind.has(c[0])); eat(hit); if (!out.indicators.length && !out.ambiguousIndicator) out.ambiguousIndicator = ch.map(([id, note]) => ({ id, note, label: this.ind.get(id)!.title })); else if (out.indicators.length && !force.indicator && ch.length) { out.indicators.push(this.ind.get(ch[0][0])!); } continue; }
      const id = this.syn.get(p)!; eat(hit); if (!force.indicator && !out.indicators.some(i => i.id === id)) out.indicators.push(this.ind.get(id)!);
    }
    if (out.ambiguousIndicator && out.indicators.length && !force.indicator) { out.indicators.push(this.ind.get(out.ambiguousIndicator[0].id)!); delete out.ambiguousIndicator; }
    if (force.indicator) delete out.ambiguousIndicator;
    // Places
    const places = [...this.names.keys(), ...Object.keys(UNSURE)].filter(Boolean).sort((a, b) => b.length - a.length), found: { at: number; e: Entity }[] = [];
    for (const n of places) { const at = q.indexOf(` ${n} `); if (at < 0 || !rest.includes(` ${n} `)) continue; const u = UNSURE[n]; eat(n);
      if (u && !this.names.has(n)) { const f = force.entity && u.some(x => x[0] === force.entity) ? this.byCode.get(force.entity) : undefined; if (f) found.push({ at, e: f }); else out.ambiguousEntity ??= { word: n, choices: u.filter(x => this.byCode.has(x[0])).map(([id, note]) => ({ id, note, label: this.byCode.get(id)!.name })) }; }
      else { const e = this.names.get(n)!; if (!found.some(x => x.e.code === e.code)) found.push({ at, e }); } }
    out.entities = found.sort((a, b) => a.at - b.at).map(x => x.e);
    // Task
    const rank = /\b(highest|lowest|most|least|largest|smallest|biggest|top|bottom|fewest|rank|ranking|which countries|what countries|best|worst|richest|poorest)\b/.test(q);
    const group = out.entities.length === 1 && out.entities[0].type === 'aggregate' ? out.entities[0] : undefined;
    if (/\b(download|csv|export|excel)\b/.test(q)) { out.intent = 'download'; out.group = group; }
    else if (out.indicators.length >= 2 && out.entities.length < 2) { out.intent = 'relate'; out.group = group; }
    else if (rank && (out.entities.length === 0 || group)) { out.intent = 'rank'; out.group = group; out.entities = []; }
    else if (out.entities.length >= 2) out.intent = 'compare';
    else if (/\b(trend|trends|over time|history|historical|changed|change|since|evolution|growth of)\b/.test(q) || (out.from !== undefined && out.from !== out.to)) out.intent = 'trend';
    if (!out.indicators.length && !out.ambiguousIndicator) { const ws = rest.split(' ').filter(w => w.length > 3 && !STOP.has(w)); out.suggestions = [...this.ind.values()].map(i => [ws.filter(w => norm(i.title + ' ' + i.unit + ' ' + i.topics.join(' ')).includes(w.replace(/s$/, ''))).length, i] as const).filter(x => x[0] > 0).sort((a, b) => b[0] - a[0]).slice(0, 6).map(x => x[1]); }
    return out;
  }
}
