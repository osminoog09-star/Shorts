// S12 «Камера наблюдения»: зелёно-серая CCTV с фишаем, таймкодом, REC, цифровым зумом и журналом событий.
import { W, H, story, seg, eo, eio, lerp, rnd, drawVacTop, drawSock, rr, wrap, typed } from './common.js';

const noiseC = document.createElement('canvas'); noiseC.width = 270; noiseC.height = 480;
const nctx = noiseC.getContext('2d');
const scene = document.createElement('canvas'); scene.width = W; scene.height = H;
const sctx = scene.getContext('2d');

function room(ctx, t, s) {
  // пол-паркет сверху
  ctx.fillStyle = '#6d6a60'; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = 'rgba(0,0,0,.25)'; ctx.lineWidth = 3;
  for (let i = 0; i < 14; i++) { ctx.beginPath(); ctx.moveTo(0, i * 150); ctx.lineTo(W, i * 150); ctx.stroke();
    for (let j = 0; j < 4; j++) { const xx = ((i * 197) % 270) + j * 270; ctx.beginPath(); ctx.moveTo(xx, i * 150); ctx.lineTo(xx, i * 150 + 150); ctx.stroke(); } }
  // ковёр
  ctx.fillStyle = '#56544d'; rr(ctx, 120, 820, 620, 720, 30); ctx.fill();
  ctx.strokeStyle = '#7e7b70'; ctx.lineWidth = 10; rr(ctx, 150, 850, 560, 660, 22); ctx.stroke();
  // гора носков под диваном
  const R = rnd(7);
  const pile = [];
  for (let i = 0; i < 36; i++) pile.push([700 + R() * 300, 330 + R() * 260, R() * 6, 70 + R() * 30, R() > .5]);
  pile.forEach(p => drawSock(ctx, p[0], p[1], p[3], p[2], p[4] ? '#b9b5a6' : '#8f8b7e', '#5e5b52', '#3a3832'));
  // диван (полупрозрачен при «тепловизоре»)
  ctx.globalAlpha = 1 - 0.78 * s.reveal;
  ctx.fillStyle = '#3f3d38'; rr(ctx, 640, 210, 420, 470, 40); ctx.fill();
  ctx.fillStyle = '#4c4a44'; for (let k = 0; k < 2; k++) { rr(ctx, 680, 250 + k * 205, 300, 180, 26); ctx.fill(); }
  ctx.fillStyle = '#34322e'; rr(ctx, 990, 230, 60, 430, 20); ctx.fill();
  ctx.globalAlpha = 1;
  // тумбочка, растение
  ctx.fillStyle = '#4a4740'; rr(ctx, 60, 140, 260, 200, 18); ctx.fill();
  ctx.fillStyle = '#5e6b55'; for (let i = 0; i < 7; i++) { ctx.beginPath(); ctx.ellipse(190 + Math.cos(i) * 40, 240 + Math.sin(i * 1.7) * 40, 50, 22, i, 0, 7); ctx.fill(); }
  // носок №37
  const sx = s.sock.x * W, sy = s.sock.y * H;
  if (s.suck < 1) { const k = 1 - s.suck; const vx = s.vac.x * W + 70, vy = s.vac.y * H;
    drawSock(ctx, lerp(vx, sx, k), lerp(vy, sy, k), 120 * (0.3 + 0.7 * k), 0.4 + s.suck * 3, '#d8d4c4', '#6a675c', '#2c2a26'); }
  // носок, падающий в кучу
  if (s.drop > 0 && s.drop < 1) drawSock(ctx, lerp(s.vac.x * W, 760, s.drop), lerp(s.vac.y * H, 420, s.drop), 90, s.drop * 4, '#d8d4c4', '#6a675c', '#2c2a26');
  // ноги человека сверху
  if (s.feet > 0) {
    const fy = lerp(H + 300, 960, s.feet); const st = Math.sin(t * 7) * 30;
    ctx.fillStyle = '#2a2924';
    for (const [dx, ph] of [[-80, 1], [80, -1]]) { ctx.beginPath(); ctx.ellipse(430 + dx, fy - 60 + st * ph, 55, 110, 0.1 * ph, 0, 7); ctx.fill(); }
    ctx.fillStyle = '#a9a594'; ctx.beginPath(); ctx.ellipse(430, fy + 80, 210, 95, 0, 0, 7); ctx.fill();          // плечи (светлая футболка)
    const arm = Math.sin(t * 3) * 0.3;
    ctx.strokeStyle = '#a9a594'; ctx.lineWidth = 58; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(240, fy + 80); ctx.lineTo(170, fy - 80 + arm * 60); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(620, fy + 80); ctx.lineTo(700, fy - 60 - arm * 60); ctx.stroke();
    drawSock(ctx, 700, fy - 110 - arm * 60, 90, 2.6, '#d8d4c4', '#6a675c', '#2c2a26');                         // второй носок в руке
    ctx.fillStyle = '#1c1b17'; ctx.beginPath(); ctx.arc(430 + Math.sin(t * 2.4) * 25, fy + 70, 78, 0, 7); ctx.fill(); // голова-макушка
  }
  drawVacTop(ctx, s.vac.x * W, s.vac.y * H, 105, s.vac.ang + s.wobble, { body: '#33332f', rim: '#151513', top: '#45443f', led: '#e8ffe8', ledOn: s.led, brush: '#999', t });
}

export function frame(ctx, t) {
  const s = story(t);
  room(sctx, t, s);
  // цифровой зум: 0.9–1.7 на носок, 5.6–7.3 под диван
  let z = 1, cx = W / 2, cy = H / 2;
  const z1 = eio(seg(t, 0.5, 0.9)) * (1 - eio(seg(t, 1.7, 2.0)));
  const z2 = eio(seg(t, 5.4, 5.9)) * (1 - eio(seg(t, 7.6, 8.1)));
  z = 1 + 1.1 * z1 + 0.9 * z2;
  cx = lerp(W / 2, s.sock.x * W - 30, z1); cy = lerp(H / 2, s.sock.y * H, z1);
  cx = lerp(cx, 830, z2); cy = lerp(cy, 470, z2);
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  ctx.save();
  // лёгкий фишай = масштаб + бочка через радиальные кольца
  ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-cx, -cy);
  ctx.filter = 'grayscale(1) contrast(1.25) brightness(1.05) blur(' + (1.2 + z * 0.6).toFixed(1) + 'px)';
  ctx.drawImage(scene, 0, 0);
  ctx.restore(); ctx.filter = 'none';
  // зелёный тон
  ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = '#b8e6c2'; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'source-over';
  // шум
  const id = nctx.createImageData(270, 480); const R = rnd(Math.floor(t * 30) + 11);
  for (let i = 0; i < id.data.length; i += 4) { const v = R() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 34; }
  nctx.putImageData(id, 0, 0); ctx.imageSmoothingEnabled = false; ctx.drawImage(noiseC, 0, 0, W, H); ctx.imageSmoothingEnabled = true;
  // строки развёртки + бегущая полоса
  ctx.fillStyle = 'rgba(0,0,0,.18)'; for (let y = 0; y < H; y += 6) ctx.fillRect(0, y, W, 2);
  const by = ((t * 420) % (H + 300)) - 150; const g = ctx.createLinearGradient(0, by - 90, 0, by + 90);
  g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(.5, 'rgba(220,255,230,.10)'); g.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.fillRect(0, by - 90, W, 180);
  // виньетка
  const v = ctx.createRadialGradient(W / 2, H / 2, H * 0.28, W / 2, H / 2, H * 0.62); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.85)');
  ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  // OSD
  ctx.fillStyle = '#e9ffe9'; ctx.font = '600 46px "DejaVu Sans Mono"'; ctx.textAlign = 'left';
  const sec = 7 + Math.floor(t); ctx.fillText('КАМ 02 · ГОСТИНАЯ', 60, 110);
  ctx.fillText('22.12.2026  03:14:' + String(sec).padStart(2, '0'), 60, 168);
  if (Math.floor(t * 2) % 2 === 0) { ctx.fillStyle = '#ff3b30'; ctx.beginPath(); ctx.arc(W - 250, 96, 18, 0, 7); ctx.fill(); }
  ctx.fillStyle = '#e9ffe9'; ctx.fillText('REC', W - 215, 112);
  if (z > 1.05) { ctx.fillText('ZOOM ' + z.toFixed(1) + 'x', W - 300, 168);
    ctx.strokeStyle = '#e9ffe9'; ctx.lineWidth = 5; const m = 230; const L = 70;
    for (const [x, y, dx, dy] of [[m, 380, 1, 1], [W - m, 380, -1, 1], [m, 1280, 1, -1], [W - m, 1280, -1, -1]]) {
      ctx.beginPath(); ctx.moveTo(x, y + dy * L); ctx.lineTo(x, y); ctx.lineTo(x + dx * L, y); ctx.stroke(); } }
  // хук сверху (0–2.2 с) и панч
  ctx.textAlign = 'center';
  const hook = 1 - seg(t, 2.6, 3.0);
  if (hook > 0) { ctx.globalAlpha = hook; ctx.fillStyle = 'rgba(0,0,0,.72)'; rr(ctx, 60, 230, W - 180, 300, 22); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.font = '800 92px Rubik'; wrap(ctx, 'КАМЕРА ПОКАЗАЛА, КУДА ПРОПАДАЮТ НОСКИ', W / 2 - 60, 345, W - 260, 104, 'center'); ctx.globalAlpha = 1; }
  // журнал событий (внизу, выше зоны кнопок)
  const log = [[0.9, '03:14:08  ОБЪЕКТ «ПЫЛЕСОС» У НОСКА'], [1.6, '03:14:08  НОСОК №37 ИСЧЕЗ'], [2.4, '03:14:10  ЧЕЛОВЕК ИЩЕТ НОСОК'], [3.3, '03:14:11  ПЫЛЕСОС: «Я ВЫКЛЮЧЕН»'], [5.0, '03:14:13  ОБЪЕКТ УХОДИТ ПОД ДИВАН']];
  ctx.textAlign = 'left'; ctx.font = '600 40px "DejaVu Sans Mono"';
  const shown = log.filter(l => t > l[0] && t < 6.0).slice(-3);
  shown.forEach((l, i) => { ctx.fillStyle = 'rgba(0,0,0,.6)'; ctx.fillRect(50, 1250 + i * 62, W - 220, 54); ctx.fillStyle = '#c9ffcf'; ctx.fillText(typed(l[1], t, l[0], 40), 66, 1290 + i * 62); });
  const p = eo(seg(t, 6.2, 6.6)) * (1 - s.end);
  if (p > 0) { ctx.globalAlpha = p; ctx.fillStyle = 'rgba(0,0,0,.78)'; rr(ctx, 60, 1110, W - 180, 330, 24); ctx.fill();
    ctx.fillStyle = '#c9ffcf'; ctx.font = '600 52px "DejaVu Sans Mono"'; ctx.textAlign = 'center'; ctx.fillText('ПОД ДИВАНОМ: ' + s.count + ' НОСКОВ', W / 2 - 60, 1190);
    ctx.fillStyle = '#fff'; ctx.font = '800 96px Rubik'; ctx.fillText('ОН НЕ УБИРАЕТ.', W / 2 - 60, 1310); ctx.fillStyle = '#7dff9a'; ctx.fillText('ОН КОПИТ.', W / 2 - 60, 1410); ctx.globalAlpha = 1; }
  if (s.end > 0) { ctx.fillStyle = `rgba(0,0,0,${s.end})`; ctx.fillRect(0, 0, W, H); }
}
