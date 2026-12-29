import { existsSync } from 'node:fs';
import P from '@/content/photos.json';
import { entity } from './db';
export interface Shot { slug: string; l: string; p: string; m: string; m2?: string; pos?: string; alt: string; caption: string; credit: string; license: string; license_url: string; source: string }
const NASA = 'https://www.nasa.gov/nasa-brand-center/images-and-media/', BM = 'https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/';
/** Views drawn by scripts/images/render_views.py. Their captions say what is highlighted. */
const VIEWS: Record<string, [string, string]> = {
  'night-africa': ['Africa, Europe and the Middle East at night. Lights as seen by satellite in 2016', 'The Earth at night: bright lights across Europe and the Nile, few across central Africa'],
  'life-80': ['Highlighted: economies where life expectancy was 80 years or more in 2024', 'The Earth centered on Europe with the economies of highest life expectancy highlighted'],
  'no-recent-poverty': ['Highlighted: countries with no extreme-poverty estimate since 2018', 'The Earth centered on Africa with countries that lack recent poverty data highlighted'],
};
const members = new Set(['EAS', 'ECS', 'LCN', 'MEA', 'NAC', 'SAS', 'SSF', 'LIC', 'LMC', 'UMC', 'HIC', 'LMY']);
export const PHOTOS = Object.keys(P);
export function photo(name: string): Shot {
  const q = (P as Record<string, any>)[name];
  if (q) {
    const b = `images/photos/${name}`; if (!existsSync(`public/${b}.webp`)) throw new Error(`photo ${name} has no file`);
    return { slug: name, l: `${b}.webp`, p: `${b}-p.webp`, m: `${b}-m.webp`, m2: `${b}-m.webp`, pos: q.pos, alt: q.alt, caption: q.caption, credit: q.credit ?? (name === 'innovation' ? 'Carbon Mapper/JPL-Caltech' : q.id.startsWith('PIA') ? 'NASA/JPL-Caltech' : 'NASA'), license: q.license ?? 'NASA media guidelines', license_url: q.license_url ?? NASA, source: q.id ? `https://images.nasa.gov/details/${q.id}` : `https://commons.wikimedia.org/wiki/File:${encodeURIComponent(q.file.replace(/ /g, '_'))}` };
  }
  const b = `images/views/${name}`, e = VIEWS[name] ? null : entity(name), v = VIEWS[name] ?? (e!.type === 'aggregate' ? [members.has(name) ? `${e!.name}, highlighted on a satellite mosaic` : 'Earth, from a satellite mosaic', `The Earth from space${members.has(name) ? ` with ${e!.name} highlighted` : ''}`] : [`${e!.name}, outlined on a satellite mosaic`, `${e!.name} seen from orbit, outlined in white`]);
  if (!existsSync(`public/${b}.webp`)) throw new Error(`view ${name} has no file`);
  return { slug: name, l: `${b}.webp`, p: `${b}-p.webp`, m: `${b}.webp`, alt: v[1], caption: v[0], credit: 'NASA Earth Observatory data, drawn by AsankhOrbit', license: 'NASA media guidelines', license_url: NASA, source: name.startsWith('night') ? 'https://science.nasa.gov/earth/earth-observatory/earth-at-night/' : BM };
}
