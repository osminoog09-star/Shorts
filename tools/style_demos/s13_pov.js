// S13 «Глазами машины»: POV техники — низкая широкая камера, лидар-точки, рамки распознавания, меню решений.
import { W, H, seg, eo, eio, lerp, rnd, drawSock, rr, wrap, typed } from './common.js';

const HZ = 760; // горизонт
const sc = document.createElement('canvas'); sc.width = W; sc.height = H; const s = sc.getContext('2d');
const CY = '#3ff6ff', RED = '#ff4d5e', GR = '#5dff9b';

function box(ctx, x, y, w, h, col, label, k = 1) {
  ctx.save(); ctx.globalAlpha = k; ctx.strokeStyle = col; ctx.lineWidth = 6; const L = Math.min(w, h) * 0.25;
  for (const [px, py, dx, dy] of [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]]) {
    ctx.beginPath(); ctx.moveTo(px, py + dy * L); ctx.lineTo(px, py); ctx.lineTo(px + dx * L, py); ctx.stroke(); }
  if (label) { ctx.font = '600 44px "DejaVu Sans Mono"'; const tw = ctx.measureText(label).width + 28;
    ctx.fillStyle = col; ctx.fillRect(x, y - 62, tw, 56); ctx.fillStyle = '#001014'; ctx.textAlign = 'left'; ctx.fillText(label, x + 14, y - 20); }
  ctx.restore();
}

function world(t, pan, under) {
  // стена и плинтус
  const g = s.createLinearGradient(0, 0, 0, HZ); g.addColorStop(0, '#5b4a3c'); g.addColorStop(1, '#8a7260');
  s.fillStyle = g; s.fillRect(0, 0, W, HZ);
  s.fillStyle = '#d9cbb8'; s.fillRect(0, HZ - 40, W, 40);
  // окно с ночью
  const wx = 120 - pan * 900; s.fillStyle = '#1a2233'; s.fillRect(wx, 120, 360, 420); s.fillStyle = '#2b3550'; s.fillRect(wx + 20, 140, 150, 380); s.fillRect(wx + 190, 140, 150, 380);
  // пол в перспективе
  const fg = s.createLinearGradient(0, HZ, 0, H); fg.addColorStop(0, '#6a5242'); fg.addColorStop(1, '#a57d5d'); s.fillStyle = fg; s.fillRect(0, HZ, W, H - HZ);
  s.strokeStyle = 'rgba(40,25,15,.35)'; s.lineWidth = 3;
  for (let i = -12; i <= 12; i++) { const x0 = W / 2 + i * 60 - pan * 600; s.beginPath(); s.moveTo(x0, HZ); s.lineTo(W / 2 + (i * 60 - pan * 600) * 9, H); s.stroke(); }
  // диван впереди (фаза под диваном)
  if (pan > 0.3) {
    const k = eio(seg(t, 4.9, 6.2)); const sx = lerp(W + 200, 80, eo(seg(t, 4.5, 5.2)));
    const top = lerp(HZ - 340, -400, k), bottom = lerp(HZ + 90, 1700, k), gap = lerp(70, 900, k);
    s.fillStyle = '#3c2f4a'; rr(s, sx, top, 1100, bottom - top, 40); s.fill(); // корпус
    s.fillStyle = '#0b0a0f'; s.fillRect(sx, bottom - gap, 1100, gap);          // тёмная щель снизу
    s.fillStyle = '#2a2135'; for (let i = 0; i < 4; i++) s.fillRect(sx + 40 + i * 280, bottom - gap - 40, 40, 40 + gap * 0.15); // ножки
    under.y0 = bottom - gap; under.y1 = bottom; under.k = k;
  }
}

export function frame(ctx, t) {
  const pan = eio(seg(t, 4.3, 5.0));
  const under = { k: 0 };
  world(t, pan, under);
  const R = rnd(3);
  // носок №37: подъезжаем
  const a = eo(seg(t, 0, 1.3));
  let sockBox = null;
  if (t < 1.6) {
    const y = lerp(1000, 1560, a) + seg(t, 1.3, 1.6) * 500, sz = lerp(170, 520, a);
    drawSock(s, W / 2 + 40, y, sz, -0.3, '#e9e4d6', '#c0392b', '#5a5246');
    sockBox = [W / 2 + 40 - sz * 0.35, y - sz * 0.6, sz * 1.05, sz * 1.2];
  }
  // гора носков под диваном
  if (under.k > 0.4) {
    const RR = rnd(9); const scan = seg(t, 5.9, 7.0);
    for (let i = 0; i < 36; i++) { const x = 80 + RR() * 920, y = lerp(under.y0, under.y1, 0.35 + RR() * 0.55), z = 110 + RR() * 120, rot = RR() * 6;
      if (x / W < scan + 0.15) drawSock(s, x, y, z, rot, RR() > .5 ? '#e9e4d6' : '#9fb1c9', '#c0392b', '#2a2633'); }
  }
  // ноги человека
  let legs = null;
  const lk = eo(seg(t, 1.8, 2.5)) * (1 - eo(seg(t, 3.9, 4.4)));
  if (lk > 0) {
    const bx = lerp(W + 300, 560, lk) + Math.sin(t * 2.2) * 40;
    for (const [dx, ph] of [[-120, 0], [120, 1.6]]) {
      const lift = Math.max(0, Math.sin(t * 6 + ph)) * 30;
      const x = bx + dx; s.fillStyle = '#2f4a78'; rr(s, x - 85, -40, 170, 1180 - lift, 30); s.fill();   // джинсы
      s.fillStyle = '#263c63'; s.fillRect(x - 85, 900 - lift, 170, 14);
      s.fillStyle = '#ece8e0'; rr(s, x - 100, 1110 - lift, 230, 120, 50); s.fill();                      // носок на ноге (один!)
      if (dx > 0) { s.fillStyle = '#d7a98c'; rr(s, x - 100, 1110 - lift, 230, 120, 50); s.fill(); }       // вторая нога босая
    }
    legs = [bx - 220, 220, 440, 1020];
  }
  // машинный вид: холодный тон, шум, лидар
  ctx.drawImage(sc, 0, 0);
  ctx.globalCompositeOperation = 'color'; ctx.fillStyle = 'rgba(30,120,140,.45)'; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over';
  const dim = eo(seg(t, 3.4, 3.6)) * (1 - eo(seg(t, 4.1, 4.3)));
  if (dim > 0) { ctx.fillStyle = `rgba(0,0,0,${0.62 * dim})`; ctx.fillRect(0, 0, W, H); }
  // лидар-точки по полу
  ctx.fillStyle = CY; const sweep = (t * 1.3) % 1;
  for (let i = 0; i < 260; i++) { const u = R(), v = R(); const y = HZ + Math.pow(v, 1.6) * (H - HZ); const x = u * W;
    const d = Math.abs(u - sweep); if (d < 0.25) { ctx.globalAlpha = 0.9 * (1 - d / 0.25); ctx.fillRect(x, y, 5 + v * 6, 5 + v * 6); } }
  ctx.globalAlpha = 1;
  // сетка экрана
  ctx.strokeStyle = 'rgba(63,246,255,.08)'; ctx.lineWidth = 2; for (let x = 0; x < W; x += 90) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  // рамки
  if (sockBox && t > 0.15) box(ctx, ...sockBox, t < 1.3 ? CY : GR, t < 1.3 ? 'НОСОК · 98%' : 'ВСОСАНО ✓');
  if (legs) box(ctx, ...legs, RED, 'ЧЕЛОВЕК · ИЩЕТ НОСОК', lk);
  if (under.k > 0.5) { const scan = seg(t, 5.9, 7.0); ctx.strokeStyle = GR; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(scan * W, under.y0); ctx.lineTo(scan * W, under.y1); ctx.stroke();
    box(ctx, 60, under.y0 + 60, W - 240, under.y1 - under.y0 - 120, GR, 'КОЛЛЕКЦИЯ: ' + (t < 6.9 ? 36 : 37) + ' / ∞'); }
  // HUD рамка и статус
  ctx.fillStyle = 'rgba(0,16,20,.55)'; ctx.fillRect(0, 0, W, 90);
  ctx.font = '600 40px "DejaVu Sans Mono"'; ctx.fillStyle = CY; ctx.textAlign = 'left';
  ctx.fillText('RV-9000  ·  ЗАРЯД 84%  ·  ' + (dim > 0.5 ? 'РЕЖИМ: СПЛЮ (НЕПРАВДА)' : 'РЕЖИМ: УБОРКА'), 40, 60);
  // хук
  const hk = 1 - seg(t, 2.4, 2.8);
  if (hk > 0) { ctx.globalAlpha = hk; ctx.fillStyle = 'rgba(0,16,20,.8)'; rr(ctx, 60, 150, W - 180, 250, 20); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.font = '800 96px Rubik'; ctx.textAlign = 'center'; wrap(ctx, 'ВОТ ЧТО ВИДИТ ТВОЙ ПЫЛЕСОС', W / 2 - 60, 260, W - 240, 108, 'center'); ctx.globalAlpha = 1; }
  // меню решений
  const mk = eo(seg(t, 2.6, 2.9)) * (1 - eo(seg(t, 3.7, 3.9)));
  if (mk > 0) { ctx.globalAlpha = mk; const y0 = 1240; ctx.fillStyle = 'rgba(0,16,20,.85)'; rr(ctx, 60, y0, W - 180, 300, 18); ctx.fill();
    ctx.strokeStyle = CY; ctx.lineWidth = 4; rr(ctx, 60, y0, W - 180, 300, 18); ctx.stroke();
    ctx.font = '600 46px "DejaVu Sans Mono"'; ctx.textAlign = 'left'; ctx.fillStyle = CY; ctx.fillText('> ВЫБЕРИТЕ ДЕЙСТВИЕ', 100, y0 + 70);
    const sel = t > 3.05 ? 1 : 0;
    ['ВЕРНУТЬ НОСОК', 'ПРИКИНУТЬСЯ ВЫКЛЮЧЕННЫМ'].forEach((o, i) => { const y = y0 + 150 + i * 90;
      if (i === sel) { ctx.fillStyle = CY; ctx.fillRect(90, y - 54, W - 260, 74); ctx.fillStyle = '#001014'; } else ctx.fillStyle = i === 0 ? 'rgba(63,246,255,.35)' : CY;
      ctx.fillText((i === sel ? '▶ ' : '  ') + o + (i === 0 && t > 3.05 ? '  (НЕТ)' : ''), 110, y); });
    ctx.globalAlpha = 1; }
  // панч
  const pk = eo(seg(t, 7.2, 7.6)) * (1 - seg(t, 8.5, 9));
  if (pk > 0) { ctx.globalAlpha = pk; ctx.fillStyle = 'rgba(0,16,20,.85)'; rr(ctx, 60, 1180, W - 180, 260, 20); ctx.fill();
    ctx.font = '600 50px "DejaVu Sans Mono"'; ctx.fillStyle = GR; ctx.textAlign = 'center'; ctx.fillText(typed('СЛЕДУЮЩАЯ ЦЕЛЬ:', t, 7.2, 40), W / 2 - 60, 1260);
    ctx.font = '800 112px Rubik'; ctx.fillStyle = '#fff'; ctx.fillText('ТВОЙ НОСОК', W / 2 - 60, 1390); ctx.globalAlpha = 1; }
  // виньетка-объектив
  const v = ctx.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.66); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,8,12,.8)'); ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  const e = seg(t, 8.5, 9); if (e > 0) { ctx.fillStyle = `rgba(0,0,0,${e})`; ctx.fillRect(0, 0, W, H); }
}
