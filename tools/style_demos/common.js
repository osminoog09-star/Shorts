// Общие помощники демо-стилей S12–S16 (Claude, 22.12.2026). Детерминированно: только t, без Date/random.
export const W = 1080, H = 1920, T = 9;
export const cl = x => Math.max(0, Math.min(1, x));
export const seg = (t, a, b) => cl((t - a) / (b - a));
export const eo = x => 1 - Math.pow(1 - cl(x), 3);
export const eio = x => { x = cl(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
export const back = x => { x = cl(x); const c = 1.9; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
export const lerp = (a, b, k) => a + (b - a) * k;
export function rnd(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

// Единая история для честного сравнения стилей: «пылесос ворует носки».
// Пол в координатах 0..1. Возвращает состояние на момент t.
export function story(t) {
  const s = {};
  const a = eo(seg(t, 0, 1.1));
  let x = lerp(0.2, 0.47, a), y = 0.6, ang = 0;
  const b = eio(seg(t, 4.4, 6.4));
  x = lerp(x, 0.8, b); y = lerp(y, 0.27, b);
  ang = lerp(0, -0.85, eo(seg(t, 4.3, 4.9)));
  ang = lerp(ang, Math.PI / 2, eio(seg(t, 7.0, 7.6)));
  s.vac = { x, y, ang };
  s.wobble = t > 1.7 && t < 4.3 ? Math.sin(t * 9) * 0.04 * seg(t, 1.7, 2.0) : 0;
  s.suck = seg(t, 0.9, 1.55);            // носок №37 втягивается
  s.sock = { x: 0.57, y: 0.6 };
  s.feet = eo(seg(t, 1.8, 2.5)) * (1 - eo(seg(t, 4.0, 4.6))); // человек в кадре
  s.feetStep = t;
  s.reveal = eo(seg(t, 5.6, 6.6));        // видна гора под диваном
  s.drop = seg(t, 6.6, 7.1);              // пылесос докладывает носок
  s.count = t < 6.9 ? 36 : 37;
  s.led = t > 7.4 ? (Math.floor(t * 4) % 2) : 1;
  s.end = seg(t, 8.5, 9);                 // мягкий луп
  return s;
}

export function rr(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}

// Носок сверху/сбоку: «Г»-образный контур. s — масштаб (≈ длина в px).
export function sockPath(ctx, s) {
  ctx.beginPath();
  ctx.moveTo(-0.18 * s, -0.5 * s); ctx.lineTo(0.18 * s, -0.5 * s); ctx.lineTo(0.18 * s, 0.12 * s);
  ctx.quadraticCurveTo(0.2 * s, 0.22 * s, 0.32 * s, 0.24 * s); ctx.lineTo(0.48 * s, 0.26 * s);
  ctx.quadraticCurveTo(0.6 * s, 0.3 * s, 0.58 * s, 0.42 * s); ctx.quadraticCurveTo(0.56 * s, 0.52 * s, 0.42 * s, 0.52 * s);
  ctx.lineTo(0.0, 0.52 * s); ctx.quadraticCurveTo(-0.18 * s, 0.52 * s, -0.18 * s, 0.3 * s); ctx.closePath();
}
export function drawSock(ctx, x, y, s, rot, fill, stripe, line) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
  sockPath(ctx, s); ctx.fillStyle = fill; ctx.fill();
  if (stripe) { ctx.save(); sockPath(ctx, s); ctx.clip(); ctx.fillStyle = stripe;
    ctx.fillRect(-0.2 * s, -0.5 * s, 0.4 * s, 0.1 * s); ctx.fillRect(-0.2 * s, -0.3 * s, 0.4 * s, 0.06 * s); ctx.restore(); }
  if (line) { sockPath(ctx, s); ctx.strokeStyle = line; ctx.lineWidth = Math.max(2, s * 0.03); ctx.stroke(); }
  ctx.restore();
}

// Пылесос сверху.
export function drawVacTop(ctx, x, y, r, ang, o = {}) {
  const c = Object.assign({ body: '#2b2f36', rim: '#11141a', top: '#3a404a', led: '#39ff88', ledOn: 1, brush: '#888', line: null, t: 0 }, o);
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
  // боковая щётка
  ctx.save(); ctx.translate(r * 0.72, r * 0.62); ctx.rotate(c.t * 14);
  ctx.strokeStyle = c.brush; ctx.lineWidth = r * 0.03;
  for (let i = 0; i < 3; i++) { ctx.rotate(Math.PI * 2 / 3); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(r * 0.38, 0); ctx.stroke(); }
  ctx.restore();
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fillStyle = c.rim; ctx.fill();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.93, 0, Math.PI * 2); ctx.fillStyle = c.body; ctx.fill();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.97, -0.9, 0.9); ctx.lineWidth = r * 0.1; ctx.strokeStyle = c.rim; ctx.stroke(); // бампер спереди (+x)
  ctx.beginPath(); ctx.arc(-r * 0.05, 0, r * 0.5, 0, Math.PI * 2); ctx.fillStyle = c.top; ctx.fill();
  ctx.beginPath(); ctx.arc(r * 0.55, 0, r * 0.12, 0, Math.PI * 2); ctx.fillStyle = c.rim; ctx.fill(); // лидар
  ctx.beginPath(); ctx.arc(-r * 0.05, 0, r * 0.08, 0, Math.PI * 2); ctx.fillStyle = c.ledOn ? c.led : '#222'; ctx.fill();
  if (c.line) { ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.strokeStyle = c.line; ctx.lineWidth = 4; ctx.stroke(); }
  ctx.restore();
}

// Текст с переносом по ширине; возвращает высоту.
export function wrap(ctx, text, x, y, maxW, lh, align = 'left') {
  const words = text.split(' '); const lines = []; let cur = '';
  for (const w of words) { const n = cur ? cur + ' ' + w : w; if (ctx.measureText(n).width > maxW && cur) { lines.push(cur); cur = w; } else cur = n; }
  if (cur) lines.push(cur);
  ctx.textAlign = align;
  lines.forEach((l, i) => ctx.fillText(l, x, y + i * lh));
  return lines.length * lh;
}
// Печатная машинка: сколько символов показать.
export const typed = (s, t, a, cps = 28) => s.slice(0, Math.max(0, Math.floor((t - a) * cps)));
