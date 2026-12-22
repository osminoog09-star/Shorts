// S16 «Нуар»: силуэты в профиль, свет сквозь жалюзи, дождь за окном, ч/б + единственный красный (носок), закадровый «детектив».
import { W, H, story, seg, eo, eio, lerp, rnd, rr, wrap } from './common.js';

const FL = 1250; // линия пола
const RED = '#e01e37';
const sc = document.createElement('canvas'); sc.width = W; sc.height = H; const s = sc.getContext('2d');

function sockSide(ctx, x, y, k = 1, rot = 0) { // носок лежит на полу в профиль
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(k, k); ctx.fillStyle = RED;
  ctx.beginPath(); ctx.moveTo(-70, 0); ctx.lineTo(40, 0); ctx.quadraticCurveTo(80, 0, 80, -14); ctx.quadraticCurveTo(80, -30, 50, -30);
  ctx.lineTo(-20, -30); ctx.lineTo(-70, -22); ctx.closePath(); ctx.fill(); ctx.strokeStyle = '#2a0006'; ctx.lineWidth = 5; ctx.stroke();
  ctx.fillStyle = '#ff6b7f'; ctx.fillRect(-62, -26, 10, 24); ctx.restore();
}
function vacSide(ctx, x, led, t) {
  ctx.fillStyle = '#050506'; rr(ctx, x - 110, FL - 62, 220, 56, 26); ctx.fill();
  ctx.beginPath(); ctx.ellipse(x - 70, FL - 4, 22, 8, 0, 0, 7); ctx.ellipse(x + 70, FL - 4, 22, 8, 0, 0, 7); ctx.fill();
  ctx.fillRect(x - 20, FL - 76, 50, 16);
  if (led) { ctx.fillStyle = '#7dffb0'; ctx.shadowColor = '#7dffb0'; ctx.shadowBlur = 30; ctx.beginPath(); ctx.arc(x + 80, FL - 40, 7, 0, 7); ctx.fill(); ctx.shadowBlur = 0; }
}

export function frame(ctx, t) {
  const st = story(t);
  // стена
  const wg = s.createLinearGradient(0, 0, 0, FL); wg.addColorStop(0, '#23262d'); wg.addColorStop(1, '#4b505b'); s.fillStyle = wg; s.fillRect(0, 0, W, FL);
  const lg = s.createRadialGradient(860, 700, 40, 860, 700, 620); lg.addColorStop(0, 'rgba(150,130,105,.75)'); lg.addColorStop(1, 'rgba(150,130,105,0)'); s.fillStyle = lg; s.fillRect(0, 0, W, FL); // торшер за диваном
  const lg2 = s.createRadialGradient(300, 600, 40, 300, 600, 520); lg2.addColorStop(0, 'rgba(120,135,160,.55)'); lg2.addColorStop(1, 'rgba(120,135,160,0)'); s.fillStyle = lg2; s.fillRect(0, 0, W, FL); // холодный свет окна
  // окно с дождём
  const wx = 90, wy = 260, ww = 430, wh = 640;
  s.fillStyle = '#5a6577'; s.fillRect(wx, wy, ww, wh);
  const R = rnd(Math.floor(t * 24) + 3); s.strokeStyle = 'rgba(220,230,255,.45)'; s.lineWidth = 2;
  for (let i = 0; i < 60; i++) { const x = wx + R() * ww, y = wy + R() * wh; s.beginPath(); s.moveTo(x, y); s.lineTo(x - 8, y + 40); s.stroke(); }
  s.fillStyle = '#0c0d10'; for (let i = 0; i < 12; i++) s.fillRect(wx, wy + i * 54, ww, 26); s.fillRect(wx + ww / 2 - 6, wy, 12, wh);
  // фары машины проходят мимо (свет сквозь жалюзи ползёт по комнате)
  const sweep = lerp(-0.4, 1.4, eio(seg(t, 5.0, 7.0)));
  // полосы света от жалюзи на стене и полу
  s.save(); s.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 12; i++) { const y0 = wy + i * 54 + 26; const g = s.createLinearGradient(wx, 0, W, 0); g.addColorStop(0, 'rgba(200,210,230,.10)'); g.addColorStop(1, 'rgba(200,210,230,0)');
    s.fillStyle = g; s.beginPath(); s.moveTo(wx + ww, y0); s.lineTo(W + 200, y0 + 360 + i * 20); s.lineTo(W + 200, y0 + 380 + i * 20); s.lineTo(wx + ww, y0 + 28); s.closePath(); s.fill(); }
  if (sweep > -0.3 && sweep < 1.3) { const cx = sweep * W; const g = s.createRadialGradient(cx, FL - 40, 10, cx, FL - 40, 420); g.addColorStop(0, 'rgba(255,245,215,.65)'); g.addColorStop(1, 'rgba(255,245,215,0)'); s.fillStyle = g; s.fillRect(0, 700, W, 800); }
  s.restore();
  // пол
  const fg = s.createLinearGradient(0, FL, 0, H); fg.addColorStop(0, '#22252c'); fg.addColorStop(1, '#08090b'); s.fillStyle = fg; s.fillRect(0, FL, W, H - FL);
  // гора носков под диваном: видна, когда проходит свет (и после)
  const vis = Math.max(st.reveal, sweep > 0.55 ? 1 : 0) ;
  if (vis > 0) { const RR = rnd(12); s.globalAlpha = vis;
    for (let i = 0; i < 36; i++) sockSide(s, 660 + RR() * 400, FL - RR() * 90, 0.6 + RR() * 0.4, (RR() - 0.5) * 1.2); s.globalAlpha = 1; }
  // диван-силуэт
  s.fillStyle = '#030304'; rr(s, 620, 930, 520, 220, 40); s.fill(); rr(s, 640, 760, 480, 220, 50); s.fill(); rr(s, 600, 880, 90, 270, 40); s.fill();
  s.fillRect(650, 1150, 22, 100); s.fillRect(1050, 1150, 22, 100);
  // носок №37
  if (st.suck < 1) { const k = eio(st.suck); sockSide(s, lerp(st.sock.x * W, st.vac.x * W + 80, k), FL - 2, 1 - k * 0.7, k * 2); }
  // человек-силуэт (ноги и полы плаща), длинная тень
  const hk = st.feet; if (hk > 0) { const hx = lerp(-260, 260, hk) + Math.sin(t * 1.8) * 20;
    s.fillStyle = 'rgba(0,0,0,.55)'; s.beginPath(); s.moveTo(hx - 60, FL); s.lineTo(hx + 60, FL); s.lineTo(hx + 520, H); s.lineTo(hx + 300, H); s.closePath(); s.fill();
    s.fillStyle = '#020203'; const sw = Math.sin(t * 6) * 18 * (hk < 0.98 ? 1 : 0.2);
    rr(s, hx - 70 + sw, 640, 60, FL - 640, 24); s.fill(); rr(s, hx + 10 - sw, 640, 60, FL - 640, 24); s.fill();
    s.beginPath(); s.moveTo(hx - 130, 0); s.lineTo(hx + 130, 0); s.lineTo(hx + 150, 820); s.lineTo(hx - 150, 820); s.closePath(); s.fill(); // плащ
    rr(s, hx - 90, FL - 40, 130, 40, 16); s.fill(); rr(s, hx + 0, FL - 40, 130, 40, 16); s.fill();
    // носок в руке — единственный красный в силуэте
    sockSide(s, hx + 200, 760, 1.1, -1.2); s.fillStyle = '#020203'; rr(s, hx + 110, 640, 110, 50, 20); s.fill(); }
  // пылесос
  const vx = st.vac.x * W; vacSide(s, vx, st.led, t);
  if (st.drop > 0 && st.drop < 1) sockSide(s, lerp(vx, 800, st.drop), FL - 60 * Math.sin(st.drop * Math.PI), 0.8, st.drop * 4);
  // камера: медленный наезд + голландский угол
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const z = 1.05 + 0.12 * eio(t / 9) + 0.25 * eio(seg(t, 5.6, 6.6)) * (1 - eio(seg(t, 8.0, 8.8)));
  const fx = lerp(W / 2, 830, eio(seg(t, 5.6, 6.6)) * (1 - eio(seg(t, 8.0, 8.8)))), fy = lerp(H / 2, 1150, eio(seg(t, 5.6, 6.6)) * (1 - eio(seg(t, 8.0, 8.8))));
  ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(-0.045); ctx.scale(z, z); ctx.translate(-fx, -fy);
  ctx.filter = 'contrast(1.2)'; ctx.drawImage(sc, 0, 0); ctx.restore(); ctx.filter = 'none';
  // зерно и виньетка
  const G = rnd(Math.floor(t * 24) + 77); ctx.fillStyle = 'rgba(255,255,255,.05)'; for (let i = 0; i < 1400; i++) ctx.fillRect(G() * W, G() * H, 2, 2);
  const v = ctx.createRadialGradient(W / 2, H * 0.5, H * 0.25, W / 2, H * 0.5, H * 0.65); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.9)'); ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  // закадровый текст
  const say = (txt, y, a, b, size = 78, red) => { const k = eo(seg(t, a, a + 0.35)) * (1 - seg(t, b - 0.3, b)); if (k <= 0) return;
    ctx.globalAlpha = k; ctx.font = `italic 700 ${size}px Bitter`; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(0,0,0,.6)'; wrap(ctx, txt, W / 2 - 50 + 4, y + 4, W - 260, size * 1.15, 'center');
    ctx.fillStyle = red ? RED : '#f2efe6'; wrap(ctx, txt, W / 2 - 50, y, W - 260, size * 1.15, 'center'); ctx.globalAlpha = 1; };
  say('В этом доме пропадали носки.', 240, 0.05, 2.5, 92);
  say('Тридцать седьмой за месяц.', 1400, 1.6, 4.3);
  say('И я знал, кто это делает.', 1400, 4.4, 6.2);
  say('Он не убирал.', 240, 6.4, 8.8, 100);
  say('Он копил.', 370, 6.9, 8.8, 120, true);
  // кинорамка
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, 60); ctx.fillRect(0, H - 60, W, 60);
  const e = seg(t, 8.6, 9); if (e > 0) { ctx.fillStyle = `rgba(0,0,0,${e})`; ctx.fillRect(0, 0, W, H); }
}
