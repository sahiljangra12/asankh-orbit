import { existsSync, readFileSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
const P = JSON.parse(readFileSync('src/content/photos.json', 'utf8')) as Record<string, any>, E = Object.values(JSON.parse(readFileSync('snapshot/current/entities.json', 'utf8'))) as any[];
describe('images', () => {
  it('every photograph has files, a caption, a description and a traceable origin', () => { for (const [k, p] of Object.entries(P)) { for (const s of ['', '-m', '-p']) expect(existsSync(`public/images/photos/${k}${s}.webp`), k + s).toBe(true); expect(p.caption.length, k).toBeGreaterThan(8); expect(p.alt.length, k).toBeGreaterThan(20); expect(p.id || (p.file && p.credit && p.license && p.license_url), k).toBeTruthy(); } });
  it('every topic has its own photograph', () => { const t = [...readFileSync('src/server/site.ts', 'utf8').matchAll(/\{ id: '(\w+)', name/g)].map(m => m[1]); expect(t.length).toBe(14); for (const k of t) expect(P[k], k).toBeTruthy(); });
  it('every economy has a wide and a tall view', () => { for (const e of E.filter(e => e.type !== 'aggregate')) for (const s of ['', '-p']) expect(statSync(`public/images/views/${e.code}${s}.webp`).size, e.code + s).toBeGreaterThan(5000); });
});
