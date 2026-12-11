// minimal color helpers used by rig/person.js
const hex = (c) => { c = c.replace('#', ''); if (c.length === 3) c = c.split('').map(x => x + x).join(''); return [0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16)); };
const toHex = (r, g, b) => '#' + [r, g, b].map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
export function alpha(c, a) { const [r, g, b] = hex(c); return `rgba(${r},${g},${b},${a})`; }
export function shade(c, k) { const [r, g, b] = hex(c); return k < 0 ? toHex(r * (1 + k), g * (1 + k), b * (1 + k)) : toHex(r + (255 - r) * k, g + (255 - g) * k, b + (255 - b) * k); }
export function mix(a, b, k) { const A = hex(a), B = hex(b); return toHex(...A.map((v, i) => v + (B[i] - v) * k)); }
