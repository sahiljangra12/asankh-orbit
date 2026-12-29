export type Theme = 'dark' | 'light';
/** One source for every colour. The layout turns this into CSS variables; exports use the values directly. */
export const TOKENS: Record<Theme, Record<string, string>> = {
  dark: {
    bg: '#000000', surface: '#0A0B0E', raised: '#17191E', line: '#2A2D34', text: '#FFFFFF', muted: '#A9AEB8',
    accent: '#397BFF', 'accent-text': '#7FA9FF', 'on-accent': '#FFFFFF', button: '#2B66E3', cyan: '#52D9FF', violet: '#9475FF', pos: '#43D5A0', warn: '#F2B95E', crit: '#FF7474',
    s1: '#397BFF', s2: '#CC7F28', s3: '#22A98B', s4: '#C065D8', s5: '#A79A2C', s6: '#2BA3C9', s7: '#D95F5F', s8: '#8F7BFF', ctx: '#4C5B75',
    nodata: '#1C1F26', 'nodata-ink': '#3E434E', border: '#000000', ocean: '#07090D',
    q0: '#1B2F63', q1: '#22458F', q2: '#2A5FC4', q3: '#397BFF', q4: '#5FA0FF', q5: '#8CC4FF', q6: '#C4E6FF',
    d0: '#F2A65A', d1: '#C4792E', d2: '#7A5432', d3: '#4A5468', d4: '#2F5AA8', d5: '#397BFF', d6: '#9CC0FF',
  },
  light: {
    bg: '#FFFFFF', surface: '#FFFFFF', raised: '#F0F1F3', line: '#D7DADF', text: '#000000', muted: '#565B66',
    accent: '#2059D5', 'accent-text': '#1B4FC0', 'on-accent': '#FFFFFF', button: '#2059D5', cyan: '#0A7193', violet: '#6141D8', pos: '#0B7A5B', warn: '#8F5A00', crit: '#B82F2F',
    s1: '#2059D5', s2: '#C2660A', s3: '#0E8A6E', s4: '#A23CC0', s5: '#8A7A00', s6: '#0E86AD', s7: '#C43D3D', s8: '#6B4FE0', ctx: '#A7B2C4',
    nodata: '#E6EAF1', 'nodata-ink': '#BAC4D4', border: '#FFFFFF', ocean: '#EAF0F9',
    q0: '#D6E3FF', q1: '#ACC7FB', q2: '#7FA6F2', q3: '#5384E6', q4: '#2F62CE', q5: '#1C459F', q6: '#0F2C6B',
    d0: '#9A4B00', d1: '#D98339', d2: '#F3C79B', d3: '#D9DEE6', d4: '#A9C3F5', d5: '#4C7FE3', d6: '#16419F',
  },
};
export const cssVars = (t: Theme) => Object.entries(TOKENS[t]).map(([k, v]) => `--${k}:${v}`).join(';');
const hex = (h: string) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
/** Replace every var(--x), and every mix of two colours, by its value, so an exported file stands on its own. */
export const resolveVars = (svg: string, t: Theme) => svg.replace(/var\(--([\w-]+)\)/g, (m, k) => TOKENS[t][k] ?? m)
  .replace(/color-mix\(in oklab, (#\w{6}) (\d+)%, (#\w{6})\)/g, (_, a, p, b) => '#' + hex(a).map((v, i) => Math.round((v * +p + hex(b)[i] * (100 - +p)) / 100).toString(16).padStart(2, '0')).join(''));
