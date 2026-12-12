// scenes/lib/mult.js — shared kit for M1lash cartoons on 2d-video (copied into each project by tools/mult/new.py).
// Before 12.12 every film re-wrote the same 60 lines (plates, hero wrapper, pose keys, bubbles, hook/question bar)
// and moved mouths with a 9 Hz on/off flicker. The kit gives:
//   • mouth(T, spk)   — real lip-sync: mouth opening 0..1 from the voice loudness (timeline/mouth.json, written by layout.py)
//   • actor(...)      — hero/second hero with lip-sync, idle breathing, own blink rhythm, look-at, outline (rig v5)
//   • keys(t, [...])  — pose keyframes with 0.3 s blends
//   • plate(...)      — SDXL plate fill with slow push, handheld drift and optional tint
//   • hit(T)          — camera kick on the shot's impact/hit/stinger sfx (call camera() before drawing the shot)
//   • bubble / sign / coin / vignette / dim — common props
//   • hud(g, T)       — hook bar (0–2.3 s) and the closing question (last 2.7 s), text from story/plan.json "hook"/"question"
import { E, ease, prog, clamp, lerp, rr, alpha, text, FONTS, noise, registerShot, getShot } from '/engine/core.js';
import { drawPersonInk, PP, blend } from '/project/scenes/rig/person.js';

export { PP, blend };
export const INK = '#1a1218', RED = '#c8352a', CREAM = '#fbf7ee', GOLD = '#e8b52a';
export const DEN = { top: 'hoodie', color: '#d64a33', pants: '#2a2e45', shoes: '#1a1418', skin: '#f0c6a4', hair: '#15101a', hairStyle: 'messy' };

const getJSON = async (u, d) => { try { const r = await fetch(u); return r.ok ? await r.json() : d; } catch { return d; } };
const MOUTH = await getJSON('/project/timeline/mouth.json', null);
const PLAN = await getJSON('/project/story/plan.json', {});
const SHOTS = (await getJSON('/project/story/shots.json', { shots: [] })).shots;

// ---------- split shots (layout.py "split") ----------
// a long line is cut into <id>b, <id>c … that keep drawing the parent shot (same animation clock) with a punch-in,
// so the picture changes every ≤2.2 s without writing new shots. Parent may set "focus": [fx, fy] (0..1) in plan.json.
const PUNCH = [1, 1.24, 1.1, 1.32];
for (const sh of SHOTS) if (sh.of) registerShot(sh.id, { draw(g, t, info) {
  const par = SHOTS.find(x => x.id === sh.of), def = getShot(sh.of); if (!par || !def) return;
  const last = SHOTS.filter(x => x.of === sh.of || x.id === sh.of).reduce((a, x) => Math.max(a, x.end), 0);
  const [fx, fy] = par.focus || [0.5, 0.4], z = PUNCH[sh.punch % PUNCH.length];
  g.save(); g.translate(fx * E.W, fy * E.H); g.scale(z, z); g.translate(-fx * E.W, -fy * E.H);
  def.draw(g, t + sh.offset, { ...info, shot: par, dur: last - par.start, p: clamp((t + sh.offset) / (last - par.start)), line: par.line });
  g.restore();
} });

export const img = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
export async function plates(names) { const P = {}; for (const n of names) P[n] = await img(`/project/assets/plate_${n}.png`); return P; }
export const groundY = (k = 0.9) => E.H * k;

// ---------- lip-sync ----------
// mouth opening for speaker spk at global time T. Falls back to word timings when mouth.json is missing (old projects).
export function mouth(T, spk) {
  if (MOUTH && MOUTH.tracks && MOUTH.tracks[spk]) {
    const tr = MOUTH.tracks[spk], f = T * MOUTH.fps, i = Math.floor(f);
    if (i < 0 || i >= tr.length - 1) return 0;
    return lerp(tr[i], tr[i + 1], f - i);
  }
  const w = E.words.find(w => w.speaker === spk && T > w.start - 0.03 && T < w.end + 0.03);
  return w ? 0.35 + 0.45 * Math.abs(Math.sin(T * 15)) : 0;
}
export const speaking = (T, spk) => mouth(T, spk) > 0.12;

// ---------- pose keys ----------
// keys(t, [[0, PP.relax], [1.2, PP.point], [2.4, PP.shrug]]) → pose, each change blended over ≤0.3 s (anticipation-friendly)
export function keys(t, ks, blendDur = 0.3) {
  let i = 0; while (i < ks.length - 1 && t >= ks[i + 1][0]) i++;
  if (i === 0 && t < ks[0][0]) return ks[0][1];
  const prev = i > 0 ? ks[i - 1][1] : ks[i][1];
  return blend(prev, ks[i][1], ease.inOut(clamp((t - ks[i][0]) / blendDur)));
}

// ---------- actors ----------
// actor(g, info, { outfit, spk, x, y, s, facing, pose, expr, talkExpr, rot, prop, idle, seed, rim })
// idle: breathing amount (default 1; 0 for frozen gag beats). seed: per-character offsets so two heroes never blink together.
export function actor(g, info, o = {}) {
  const T = info.globalT, spk = o.spk || 'voice_fn', seed = o.seed ?? (spk.charCodeAt(spk.length - 1) % 7);
  const m = o.mute ? 0 : mouth(T, spk), idle = o.idle ?? 1;
  let pose = o.pose || PP.relax;
  if (idle > 0) {                                        // breathing + weight shift, small enough not to break contacts
    const b = Math.sin((T + seed) * 2.1) * 0.012 * idle, h = noise((T + seed * 3) * 0.6, seed) * 0.035 * idle;
    pose = { ...pose, lean: (pose.lean || 0) + b, head: (pose.head || 0) + h + (m > 0.12 ? Math.sin(T * 7 + seed) * 0.025 : 0) };
  }
  // the rig opens the talking mouth only for expressions without their own open mouth: map happy/surprised/scared while speaking
  const ex = o.expr || 'smile', OWN = { happy: 'smile', surprised: 'worried', scared: 'worried' };
  let expr = m > 0.12 ? (o.talkExpr || ex) : ex; if (m > 0.12 && OWN[expr]) expr = OWN[expr];
  const blinkP = 3.1 + seed * 0.37, blink = !o.noBlink && ((T + seed * 0.9) % blinkP) > blinkP - 0.13;
  return drawPersonInk(g, { x: o.x ?? E.W * 0.4, y: o.y ?? groundY(), s: o.s ?? 2.8, facing: o.facing ?? 1, pose, outfit: o.outfit || DEN,
    rot: o.rot, expr, talk: m > 0.12 ? 0.4 + 0.6 * m : 0, rimColor: o.rim || '#ffd9a0', blink, prop: o.prop });
}
// head centre of an actor drawn at (x, y) with scale s (for props on the head, scarves, moustaches)
export const headAt = (x, y, s, facing = 1) => [x + facing * s * 6, y - s * 414];

// ---------- camera ----------
const HITS = ['impact', 'hit', 'stinger', 'boom', 'thud'];
let _hits = null;
function hitTimes() {
  if (_hits) return _hits;
  _hits = []; for (const s of (E.shots.length ? E.shots : SHOTS)) for (const x of s.sfx || []) if (HITS.includes(x.name)) _hits.push((s.start || 0) + (x.at || 0));
  return _hits;
}
// camera kick (pixels) for global time T: sharp on the hit frame, decays in 0.35 s
export function hit(T, amp = 18) {
  let k = 0; for (const h of hitTimes()) if (T >= h && T < h + 0.35) k = Math.max(k, 1 - (T - h) / 0.35);
  return k > 0 ? [noise(T * 40, 1) * amp * k, noise(T * 40, 7) * amp * k] : [0, 0];
}
// call at the start of a shot's draw: applies the kick + optional slow handheld drift; restore with g.restore()
export function camera(g, info, o = {}) {
  const T = info.globalT, [kx, ky] = hit(T, o.kick ?? 18), d = o.drift ?? 1;
  g.save(); g.translate(kx + noise(T * 0.35, 4) * 6 * d, ky + noise(T * 0.35, 11) * 5 * d);
}

// ---------- backgrounds ----------
export function plate(g, im, t, dur, o = {}) {
  const { push = 0.05, z0 = 1.02, fx = 0.5, tint = null, bump = 0 } = o;
  const zMin = E.H / (E.W * im.height / im.width);
  const z = Math.max(z0, zMin) + push * ease.inOut(clamp(t / dur)), w = E.W * z, h = w * im.height / im.width;
  g.drawImage(im, (E.W - w) * fx, E.H - h + 30 + Math.sin(t * 9) * bump, w, h);
  g.fillStyle = 'rgba(246,238,222,.08)'; g.fillRect(0, 0, E.W, E.H); if (tint) { g.fillStyle = tint; g.fillRect(0, 0, E.W, E.H); }
}
export const vignette = (g, c = 'rgba(10,8,20,.38)') => { const v = g.createRadialGradient(E.W / 2, E.H * 0.5, E.H * 0.3, E.W / 2, E.H * 0.5, E.H * 0.78); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, c); g.fillStyle = v; g.fillRect(0, 0, E.W, E.H); };
export const dim = (g, a = 0.3) => { g.fillStyle = `rgba(20,14,24,${a})`; g.fillRect(0, 0, E.W, E.H); };

// ---------- props ----------
export function bubble(g, t, t0, x, y, s, o = {}) {
  const k = ease.outBack(prog(t, t0, t0 + 0.22)); if (k <= 0) return;
  g.save(); g.translate(x, y); g.rotate(o.rot || 0); g.scale(k, k); const w = o.w || 420;
  rr(g, -w / 2, -70, w, 140, 44); g.fillStyle = CREAM; g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke();
  text(g, s, 0, 6, { size: o.size || 56, font: FONTS.ui, weight: 900, color: o.color || INK }); g.restore();
}
export function sign(g, t, t0, x, y, s, o = {}) {           // tilted plaque that pops in (numbers, labels)
  const k = ease.outBack(prog(t, t0, t0 + 0.25)); if (k <= 0) return;
  g.save(); g.translate(x, y); g.rotate(o.rot ?? -0.05); g.scale(k * (o.scale || 1), k * (o.scale || 1)); const w = o.w || 300;
  rr(g, -w / 2, -60, w, 120, 18); g.fillStyle = o.bg || CREAM; g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke();
  text(g, s, 0, 8, { size: o.size || 64, font: FONTS.ui, weight: 900, color: o.color || RED }); g.restore();
}
export function coin(g, x, y, r) { g.fillStyle = GOLD; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.strokeStyle = INK; g.lineWidth = 4; g.stroke(); g.beginPath(); g.arc(x, y, r * 0.65, 0, 7); g.lineWidth = 2; g.stroke(); }

// ---------- hook bar + closing question ----------
// plan.json: "hook": ["КОГДА МАМА", "ЗВОНИТ ПО ВИДЕО"], "question": ["Сколько длится", "ваше «пока-пока»?"]
export function hud(g, T, o = {}) {
  const HOOK = o.hook || PLAN.hook, Q = o.question || PLAN.question;
  if (HOOK) { const out = prog(T, 2.0, 2.3), y = 60 - 300 * ease.in(out), h = 210;
    if (out < 1) { g.save(); g.translate(E.W / 2, y + h / 2); g.rotate(-0.012);
      rr(g, -500, -h / 2, 1000, h, 26); g.fillStyle = CREAM; g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke();
      g.fillStyle = alpha(RED, 0.9); g.fillRect(-470, -h / 2 - 16, 120, 32);
      HOOK.forEach((s, i) => text(g, s, 0, -34 + i * 76, { size: 66, font: FONTS.ui, weight: 900, color: i ? RED : '#16131c' })); g.restore(); } }
  if (Q) { const end = E.shots[E.shots.length - 1].end, q = prog(T, end - 2.7, end - 2.4);
    if (q > 0) { const a = ease.outBack(q); g.save(); g.translate(E.W / 2, E.H * (o.questionY ?? PLAN.question_y ?? 0.12)); g.scale(a, a);
      rr(g, -470, -130, 940, 260, 36); g.fillStyle = CREAM; g.fill(); g.strokeStyle = INK; g.lineWidth = 7; g.stroke();
      Q.forEach((s, i) => text(g, s, 0, -38 + i * 84, { size: 68, font: FONTS.ui, weight: 900, color: i ? RED : '#16131c' })); g.restore(); } }
}
// captions sit at ~0.79H: keep props out of this band (QA helper — draws the band in --sheet when window.SAFE_DEBUG is set)
export const CAPTION_BAND = () => [E.H * 0.74, E.H * 0.84];
