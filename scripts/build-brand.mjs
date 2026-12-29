// Draws every logo file from one construction, then rasterises icons with Playwright's Chromium when it is available.
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
mkdirSync('public/branding', { recursive: true });
/* Construction, on a 64-unit grid. Two meridians leave one pole and form the A of Asankh. Its crossbar is an orbit,
   tilted 20 degrees, that runs in front of the left meridian and behind the right one. The dot on it is one observation. */
const svg = (w, h, b, bg = '') => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="AsankhOrbit">${bg}${b}</svg>\n`;
const wm = JSON.parse(readFileSync('src/content/wordmark.json', 'utf8'));
const word = (ink, second) => `<path fill="${ink}" d="${wm.bold}"/><path fill="${second}" d="${wm.light}"/>`;
const D = ['#F3F6FC', '#397BFF', '#52D9FF', '#05080F'], L = ['#101827', '#2059D5', '#0A7193', '#FFFFFF'];
// Knock out the gaps with a mask so the mark sits on any background.
const masked = (ink, orbit, dot, id) => `<defs><mask id="${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64"><rect width="64" height="64" fill="#fff"/><path d="M32 7C22.5 19 17 35.5 16.5 57" stroke="#000" stroke-width="10" fill="none" stroke-linecap="round"/></mask><mask id="${id}b" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64"><rect width="64" height="64" fill="#fff"/><path d="M5.7 44.6C8.2 49.8 21 49 36 43.9" stroke="#000" stroke-width="8.4" fill="none"/></mask></defs><g fill="none" stroke-linecap="round"><path d="M32 7C41.5 19 47 35.5 47.5 57" stroke="${ink}" stroke-width="5"/><g mask="url(#${id})"><ellipse cx="32" cy="35" rx="28" ry="9.5" transform="rotate(-20 32 35)" stroke="${orbit}" stroke-width="3.4"/></g><g mask="url(#${id}b)"><path d="M32 7C22.5 19 17 35.5 16.5 57" stroke="${ink}" stroke-width="5"/></g><path d="M5.7 44.6C8.2 49.8 21 49 36 43.9" stroke="${orbit}" stroke-width="3.4"/></g><circle cx="57.6" cy="23.8" r="5.2" fill="${dot}"/>`;
export const symbol = (c, id = 'm') => masked(c[0], c[1], c[2], id);
const out = (n, s) => writeFileSync(`public/branding/${n}.svg`, s);
out('symbol-dark', svg(64, 64, symbol(D))); out('symbol-light', svg(64, 64, symbol(L)));
out('logo-dark', svg(Math.ceil(wm.end) + 2, 64, symbol(D) + word(D[0], '#A6B3C8'))); out('logo-light', svg(Math.ceil(wm.end) + 2, 64, symbol(L) + word(L[0], '#526079')));
out('logo-monochrome-black', svg(Math.ceil(wm.end) + 2, 64, symbol(['#000', '#000', '#000']) + word('#000', '#000'))); out('logo-monochrome-white', svg(Math.ceil(wm.end) + 2, 64, symbol(['#fff', '#fff', '#fff']) + word('#fff', '#fff')));
out('wordmark', svg(Math.ceil(wm.end) - 78, 64, `<g transform="translate(-80 0)">${word(L[0], '#526079')}</g>`));
writeFileSync('public/favicon.svg', svg(64, 64, `<g transform="translate(5 5) scale(.84)">${symbol(D)}</g>`, `<rect width="64" height="64" rx="14" fill="#05080F"/>`));
if (process.argv.includes('--raster')) {
  const { chromium } = await import('@playwright/test'); const b = await chromium.launch();
  const font = readFileSync('node_modules/@fontsource-variable/geist/files/geist-latin-wght-normal.woff2').toString('base64');
  const css = `<style>@font-face{font-family:'Geist Variable';font-weight:100 900;src:url(data:font/woff2;base64,${font})}*{margin:0;box-sizing:border-box}body{font-family:'Geist Variable';background:#05080F;color:#F3F6FC}</style>`;
  const shot = async (w, h, body, f) => { const p = await b.newPage({ viewport: { width: w, height: h } }); await p.setContent(css + body); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: f }); await p.close(); };
  const icon = (n, pad) => `<div style="width:${n}px;height:${n}px;background:#05080F;padding:${pad}px">${svg(64, 64, symbol(D))}</div>`;
  await shot(180, 180, icon(180, 26), 'public/apple-touch-icon.png'); await shot(512, 512, icon(512, 80), 'public/icon-512.png'); await shot(192, 192, icon(192, 28), 'public/icon-192.png'); await shot(1080, 1080, icon(1080, 230), 'public/branding/social-profile.png');
  const { readFileSync: rf } = await import('node:fs'); const { feature } = await import('topojson-client'); const { geoOrthographic, geoPath, geoGraticule10 } = await import('d3-geo');
  const t = JSON.parse(rf('public/geography/world.json', 'utf8')), P = geoOrthographic().rotate([-62, -16]).translate([330, 330]).scale(320).precision(0.3), g = geoPath(P), doc = JSON.parse(rf('public/data/v1/indicators/life-expectancy.json', 'utf8'));
  const { quantile } = await import('d3-array'); const vals = Object.values(doc.data).map(d => d.v[doc.meta.ref_year - d.s]).filter(v => v != null).sort((a, z) => a - z), Q = ['#1B2F63', '#22458F', '#2A5FC4', '#397BFF', '#5FA0FF', '#8CC4FF', '#C4E6FF'], br = [1, 2, 3, 4, 5, 6].map(i => quantile(vals, i / 7));
  const land = feature(t, t.objects.countries).features.map(f => { const d = doc.data[f.id], v = d?.v[doc.meta.ref_year - d.s]; return `<path d="${g(f) ?? ''}" fill="${v == null ? '#1A2232' : Q[br.filter(k => v >= k).length]}" stroke="#05080F" stroke-width=".6"/>`; }).join('');
  await shot(1200, 630, `<div style="position:relative;width:1200px;height:630px;overflow:hidden"><svg style="position:absolute;right:-70px;top:-10px" width="660" height="660"><defs><radialGradient id="a"><stop offset=".94" stop-color="#52D9FF" stop-opacity=".28"/><stop offset="1" stop-color="#52D9FF" stop-opacity="0"/></radialGradient></defs><circle cx="330" cy="330" r="330" fill="url(#a)"/><circle cx="330" cy="330" r="320" fill="#0A1424"/><path d="${g(geoGraticule10())}" fill="none" stroke="#22304A" stroke-width=".7"/>${land}</svg><div style="position:absolute;left:64px;top:60px;width:300px">${svg(Math.ceil(wm.end) + 2, 64, symbol(D) + word(D[0], '#A6B3C8'))}</div><div style="position:absolute;left:64px;bottom:118px;font-size:64px;line-height:1.04;letter-spacing:-2.6px;font-weight:600">One planet.<br>Countless questions.</div><div style="position:absolute;left:66px;bottom:62px;font-size:24px;color:#A6B3C8">Open, sourced data on countries and economies</div></div>`, 'public/branding/open-graph.png');
  await b.close();
}
