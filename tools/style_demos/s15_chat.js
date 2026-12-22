// S15 «Переписка»: история целиком в чате с техникой — набор текста, фото-доказательства, системные сообщения.
import { W, H, seg, eo, back, lerp, rnd, drawVacTop, drawSock, rr } from './common.js';

const BG = '#0f1720', ME = '#3a7bfd', THEM = '#222d3a', TXT = '#eef3f8', SUB = '#8fa3b8';
const MSGS = [
  { t: 0.15, me: 1, text: 'Где мой второй носок?!', big: 1 },
  { t: 1.5, me: 0, text: 'Не знаю. Я убирал.' },
  { t: 2.2, me: 1, text: 'Ты единственный, кто ползает по полу' },
  { t: 2.9, me: 0, text: 'Это клевета' },
  { t: 3.6, me: 1, photo: 'caught', text: 'А это что?' },
  { t: 5.5, me: 0, text: 'Это не носок. Это инвестиция.' },
  { t: 6.3, me: 0, photo: 'pile', text: 'Мой фонд. 37 шт.' },
  { t: 7.2, sys: 1, text: 'Пылесос сменил пароль от Wi-Fi' },
];
const TYPING = [[0.8, 1.5], [4.5, 5.5], [5.8, 6.3]];

function lines(ctx, text, maxW) { const ws = text.split(' '); const out = []; let c = ''; for (const w of ws) { const n = c ? c + ' ' + w : w; if (ctx.measureText(n).width > maxW && c) { out.push(c); c = w; } else c = n; } if (c) out.push(c); return out; }

function photo(ctx, kind, x, y, w, h, t) {
  ctx.save(); rr(ctx, x, y, w, h, 26); ctx.clip();
  ctx.fillStyle = '#b58a64'; ctx.fillRect(x, y, w, h);
  ctx.strokeStyle = 'rgba(60,35,15,.3)'; ctx.lineWidth = 3; for (let i = 0; i < 8; i++) { ctx.beginPath(); ctx.moveTo(x, y + i * 60); ctx.lineTo(x + w, y + i * 60); ctx.stroke(); }
  if (kind === 'caught') {
    drawVacTop(ctx, x + w * 0.45, y + h * 0.55, 140, -0.3, { t: 1 });
    drawSock(ctx, x + w * 0.45 + 150, y + h * 0.55 - 40, 120, 1.0, '#ffffff', '#e63946', '#333');
    ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.font = '600 30px "DejaVu Sans Mono"'; ctx.textAlign = 'left'; ctx.fillText('IMG_0314.jpg', x + 20, y + 44);
  } else {
    ctx.fillStyle = '#c4553a'; ctx.fillRect(x, y, w, h * 0.35);           // край дивана сверху
    ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fillRect(x, y + h * 0.35, w, h * 0.65); // тень под диваном
    const R = rnd(4); const cols = ['#ffffff', '#ffd166', '#8ecae6', '#cdb4db'];
    for (let i = 0; i < 30; i++) drawSock(ctx, x + 40 + R() * (w - 80), y + h * 0.42 + R() * h * 0.5, 70 + R() * 30, R() * 6, cols[i % 4], '#e63946', '#222');
    drawVacTop(ctx, x + w * 0.8, y + h * 0.8, 70, -1.2, { t: 2 });
  }
  ctx.restore();
}

export function frame(ctx, t) {
  ctx.fillStyle = BG; ctx.fillRect(0, 0, W, H);
  // фон-обои
  ctx.strokeStyle = 'rgba(255,255,255,.035)'; ctx.lineWidth = 4; const R = rnd(2);
  for (let i = 0; i < 40; i++) { const x = R() * W, y = R() * H; ctx.beginPath(); ctx.arc(x, y, 18 + R() * 20, 0, 7); ctx.stroke(); }
  // сообщения снизу вверх
  const maxW = 700; const items = [];
  for (const m of MSGS) { if (t < m.t) continue;
    ctx.font = m.sys ? '600 40px Rubik' : (m.big ? '800 64px Rubik' : '600 54px Rubik');
    const ls = lines(ctx, m.text, m.sys ? 820 : maxW - 60); const lh = m.big ? 76 : (m.sys ? 52 : 66);
    const ph = m.photo ? 430 : 0; const textW = Math.max(...ls.map(l => ctx.measureText(l).width));
    const w = m.photo ? maxW : (m.sys ? textW + 60 : Math.min(maxW, textW + 64)); const h = ls.length * lh + 44 + ph + (m.photo ? 20 : 0) + (m.sys ? 0 : 34);
    items.push({ m, ls, lh, w, h, ph, font: ctx.font }); }
  const typingNow = TYPING.some(([a, b]) => t >= a && t < b);
  let y = 1450; // низ ленты (выше интерфейса Shorts)
  if (typingNow) y -= 120;
  for (let i = items.length - 1; i >= 0; i--) { const it = items[i]; const k = back(seg(t, it.m.t, it.m.t + 0.35));
    y -= it.h; const x = it.m.sys ? (W - it.w) / 2 - 40 : it.m.me ? W - 130 - it.w : 50;
    ctx.save(); const ox = it.m.sys ? x + it.w / 2 : it.m.me ? x + it.w : x; ctx.translate(ox, y + it.h); ctx.scale(k, k); ctx.translate(-ox, -(y + it.h)); ctx.globalAlpha = Math.min(1, k);
    ctx.fillStyle = it.m.sys ? 'rgba(255,255,255,.12)' : it.m.me ? ME : THEM; rr(ctx, x, y, it.w, it.h, it.m.sys ? 30 : 36); ctx.fill();
    if (it.m.photo) photo(ctx, it.m.photo, x + 10, y + 10, it.w - 20, it.ph, t);
    ctx.fillStyle = it.m.sys ? SUB : TXT; ctx.font = it.font; ctx.textAlign = it.m.sys ? 'center' : 'left';
    it.ls.forEach((l, j) => ctx.fillText(l, it.m.sys ? x + it.w / 2 : x + 32, y + it.ph + (it.m.photo ? 20 : 0) + 22 + it.lh * 0.78 + j * it.lh));
    if (!it.m.sys) { ctx.font = '600 28px Rubik'; ctx.fillStyle = it.m.me ? 'rgba(255,255,255,.75)' : SUB; ctx.textAlign = 'right'; ctx.fillText('03:14' + (it.m.me ? ' ✓✓' : ''), x + it.w - 24, y + it.h - 16); }
    ctx.restore(); y -= 22; }
  if (typingNow) { ctx.fillStyle = THEM; rr(ctx, 50, 1350, 190, 96, 40); ctx.fill();
    for (let d = 0; d < 3; d++) { const a = 0.35 + 0.65 * Math.max(0, Math.sin(t * 9 - d * 0.9)); ctx.fillStyle = `rgba(238,243,248,${a})`; ctx.beginPath(); ctx.arc(100 + d * 45, 1398, 13, 0, 7); ctx.fill(); } }
  // шапка чата
  const shake = t > 7.2 && t < 7.6 ? Math.sin(t * 90) * 10 * (1 - seg(t, 7.2, 7.6)) : 0;
  ctx.save(); ctx.translate(shake, 0);
  ctx.fillStyle = '#16212d'; ctx.fillRect(0, 0, W, 230); ctx.fillStyle = 'rgba(255,255,255,.06)'; ctx.fillRect(0, 228, W, 2);
  ctx.fillStyle = '#9fb3c8'; ctx.font = '600 60px Rubik'; ctx.textAlign = 'left'; ctx.fillText('‹', 40, 150);
  ctx.save(); ctx.beginPath(); ctx.arc(170, 130, 62, 0, 7); ctx.fillStyle = '#3c4d60'; ctx.fill(); ctx.clip(); drawVacTop(ctx, 170, 130, 50, -Math.PI / 2, { t }); ctx.restore();
  ctx.fillStyle = TXT; ctx.font = '800 56px Rubik'; ctx.fillText('Пылесос', 260, 118);
  ctx.font = '600 38px Rubik'; ctx.fillStyle = typingNow ? '#5fb3ff' : SUB; ctx.fillText(typingNow ? 'печатает…' : (t > 7.2 ? 'был(а) только что' : 'в сети'), 260, 172);
  ctx.restore();
  // поле ввода
  ctx.fillStyle = '#16212d'; ctx.fillRect(0, 1700, W, 220); ctx.fillStyle = '#223041'; rr(ctx, 40, 1730, W - 200, 100, 50); ctx.fill();
  ctx.fillStyle = SUB; ctx.font = '600 42px Rubik'; ctx.fillText(t > 7.9 ? 'Отдай носки' + (Math.floor(t * 3) % 2 ? '|' : '') : 'Сообщение', 90, 1795);
  ctx.fillStyle = ME; ctx.beginPath(); ctx.arc(W - 90, 1780, 50, 0, 7); ctx.fill();
  const e = seg(t, 8.6, 9); if (e > 0) { ctx.fillStyle = `rgba(15,23,32,${e})`; ctx.fillRect(0, 0, W, H); }
}
