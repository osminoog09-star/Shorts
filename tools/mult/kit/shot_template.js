// shots/01___SLUG__.js — «__TITLE__» (Мультики M1lash). HYBRID: SDXL plates + code-drawn heroes (rig v5) on the shared kit.
// Rules that make a good one (Shorts and longer): first frame = the event, hook bar 0–2.3 s, one change of picture every 2–5 s,
// hands with palm and ≥4 fingers touching what they hold, props out of the caption band (0.74–0.84 H), question card on the last 2.7 s.
import { E, registerShot, ease, prog, clamp, lerp, rr, text, FONTS } from '/engine/core.js';
import { PP, DEN, actor, keys, plates, plate, camera, vignette, bubble, sign, hud, groundY } from '../lib/mult.js';

const P = await plates(['main', 'close']);
// second hero: own outfit + own voice (speaker id from its voice job)
const TWO = { top: 'coat', color: '#3f8f86', pants: '#2b3140', shoes: '#1a1418', skin: '#f4d2b4', hair: '#5a2e1e', hairStyle: 'ponytail' };
const den = (g, info, o) => actor(g, info, { outfit: DEN, spk: 'voice_fn', ...o });
const two = (g, info, o) => actor(g, info, { outfit: TWO, spk: 'voice_ff', facing: -1, ...o });
window.HUD = hud;   // hook + question come from story/plan.json

// s01 d1 — the event itself, from frame 0
registerShot('s01', { draw(g, t, info) {
  camera(g, info);
  plate(g, P.main, t, info.dur, { push: 0.05 });
  den(g, info, { x: E.W * 0.42, s: 2.9, pose: keys(t, [[0, PP.relax], [0.6, PP.point]]), expr: 'determined' });
  vignette(g); g.restore();
} });
// s02 silent — the gag beat (an "impact" sfx in plan.json shakes the camera on its frame)
registerShot('s02', { draw(g, t, info) {
  camera(g, info);
  plate(g, P.close, t, info.dur, { push: 0.08, z0: 1.15 });
  two(g, info, { x: E.W * 0.6, s: 3.2, pose: PP.shrug, expr: 'smirk', idle: 0 });
  sign(g, t, 0.4, E.W * 0.72, E.H * 0.3, '−40 ₽');
  vignette(g); g.restore();
} });
