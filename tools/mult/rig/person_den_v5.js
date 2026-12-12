// rig/person.js — illustrated (non-stickman) character for M1lash cartoons.
// Lanky proportions, small head with hair/nose/ear/brow, tapered limbs with volume, two-tone clothes + rim light,
// mittens and boots. Pose = joint angles in radians (0 = hanging straight down), forward kinematics. Pure function of inputs.
import { alpha, shade, mix } from '/engine/core.js';

export const PP = {   // poses: lean (torso tilt), arms [shoulder, elbow], legs [hip, knee], head tilt
  stand:  { lean: 0, aN: [0.12, 0.15], aF: [-0.1, 0.2], lN: [0.04, 0], lF: [-0.04, 0], head: 0 },
  relax:  { lean: 0.03, aN: [0.18, 0.35], aF: [-0.15, 0.3], lN: [0.08, 0.02], lF: [-0.06, 0.05], head: 0.05 },
  kick:   { hN: 'fist', hF: 'fist', lean: -0.14, aN: [-0.55, 0.5], aF: [0.7, 0.4], lN: [1.15, 0.15], lF: [-0.12, 0.05], head: 0.12 },
  reach:  { hN: 'open', lean: 0.15, aN: [1.5, -0.1], aF: [-0.35, 0.4], lN: [0.25, 0.1], lF: [-0.2, 0.1], head: -0.05 },
  crouch: { hN: 'open', hF: 'open', lean: 0.5, aN: [1.25, 0.55], aF: [0.95, 0.6], lN: [1.4, -1.95], lF: [1.05, -1.75], head: 0.15 },
  fall:   { hN: 'open', hF: 'open', lean: -0.35, aN: [2.5, 0.3], aF: [-2.3, -0.3], lN: [0.7, -0.2], lF: [-0.25, 0.1], head: -0.35 },
  cheer:  { hN: 'fist', hF: 'fist', lean: 0, aN: [2.35, 0.45], aF: [-2.4, -0.4], lN: [0.12, 0], lF: [-0.12, 0], head: -0.15 },
  holdFront: { hN: 'fist', hF: 'fist', lean: 0.05, aN: [0.95, 0.85], aF: [0.75, 0.9], lN: [0.06, 0], lF: [-0.06, 0], head: 0.1 },
  point:  { hN: 'point', lean: 0.05, aN: [1.55, 0.05], aF: [-0.12, 0.3], lN: [0.08, 0], lF: [-0.08, 0], head: 0 },
  handsOnHead: { hN: 'open', hF: 'open', lean: -0.05, aN: [2.9, 1.95], aF: [-2.9, -1.95], lN: [0.1, 0], lF: [-0.1, 0], head: 0.1 },
  sitBack: { lean: -0.35, aN: [-0.7, 0.1], aF: [-0.55, 0.1], lN: [1.5, -0.1], lF: [1.4, 0], head: 0.1 },
  wave:   { hN: 'open', lean: 0, aN: [2.7, -0.7], aF: [-0.12, 0.3], lN: [0.08, 0], lF: [-0.08, 0], head: -0.05 },
  sad:    { lean: 0.12, aN: [0.05, 0.1], aF: [-0.05, 0.1], lN: [0.04, 0], lF: [-0.04, 0], head: 0.35 },
  think:  { hN: 'fist', lean: 0.02, aN: [0.55, 2.55], aF: [-0.05, 1.5], lN: [0.06, 0], lF: [-0.1, 0.12], head: 0.12 },
  shrug:  { hN: 'open', hF: 'open', lean: -0.03, aN: [0.3, -2.05], aF: [-0.3, 2.05], lN: [0.1, 0], lF: [-0.06, 0.08], head: -0.18 },
  thumbsUp: { hN: 'thumb', lean: -0.04, aN: [0.75, 1.35], aF: [-0.12, 0.25], lN: [0.12, 0], lF: [-0.1, 0.06], head: -0.1 },
  facepalm: { hN: 'open', lean: 0.1, aN: [0.9, 2.6], aF: [-0.1, 0.2], lN: [0.05, 0], lF: [-0.05, 0], head: 0.3 },
  phone:  { hN: 'fist', lean: 0.12, aN: [0.35, 2.1], aF: [-0.1, 0.3], lN: [0.05, 0], lF: [-0.05, 0], head: 0.35 },
};
export function walk(phase, base = PP.stand, amp = 1) {
  const s = Math.sin(phase), c = Math.cos(phase);
  return { ...base, lean: (base.lean || 0) + 0.06, aN: [-0.45 * s * amp, -0.35 - 0.2 * Math.max(0, s)], aF: [0.45 * s * amp, -0.35 - 0.2 * Math.max(0, -s)],
    lN: [0.5 * s * amp, 0.15 + 0.55 * Math.max(0, -c) * amp], lF: [-0.5 * s * amp, 0.15 + 0.55 * Math.max(0, c) * amp], head: base.head || 0, bob: Math.abs(c) * 6 };
}
export function blend(a, b, k) {
  const L = (x, y) => x + (y - x) * k, P = (p, q) => [L(p[0], q[0]), L(p[1], q[1])];
  return { lean: L(a.lean, b.lean), aN: P(a.aN, b.aN), aF: P(a.aF, b.aF), lN: P(a.lN, b.lN), lF: P(a.lF, b.lF), head: L(a.head, b.head), hN: k < 0.5 ? a.hN : b.hN, hF: k < 0.5 ? a.hF : b.hF, bob: L(a.bob || 0, b.bob || 0) };
}

const IK = '#1a1218';
const D = { hip: 205, shoulder: 345, neck: 368, headR: 46, thigh: 108, shin: 104, upper: 88, fore: 84 };

function limb(g, x0, y0, a1, l1, a2, l2, w0, w1, w2, color) {
  // two-segment tapered limb; returns end point
  const x1 = x0 + Math.sin(a1) * l1, y1 = y0 + Math.cos(a1) * l1, x2 = x1 + Math.sin(a1 + a2) * l2, y2 = y1 + Math.cos(a1 + a2) * l2;
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = IK;
  g.lineWidth = w0 + 7; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
  g.lineWidth = (w0 + w1) / 2 + 7; g.beginPath(); g.moveTo(x1, y1); g.lineTo((x1 + x2) / 2, (y1 + y2) / 2); g.stroke();
  g.lineWidth = w2 + 7; g.beginPath(); g.moveTo((x1 + x2) / 2, (y1 + y2) / 2); g.lineTo(x2, y2); g.stroke();
  g.strokeStyle = color;
  g.lineWidth = w0; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
  g.lineWidth = (w0 + w1) / 2; g.beginPath(); g.moveTo(x1, y1); g.lineTo((x1 + x2) / 2, (y1 + y2) / 2); g.stroke();
  g.lineWidth = w2; g.beginPath(); g.moveTo((x1 + x2) / 2, (y1 + y2) / 2); g.lineTo(x2, y2); g.stroke();
  // fabric folds at the joint (elbow / knee)
  const bend = Math.abs(a2); if (bend > 0.12) { const nx = Math.cos(a1), ny = -Math.sin(a1); g.strokeStyle = alpha(IK, 0.5); g.lineWidth = 2.4;
    for (const k of [-0.18, 0.2]) { const cx = x1 + Math.sin(a1) * l1 * k * 0.4, cy = y1 + Math.cos(a1) * l1 * k * 0.4; g.beginPath(); g.moveTo(cx - nx * w1 * 0.45 * Math.sign(a2 || 1), cy - ny * w1 * 0.45 * Math.sign(a2 || 1)); g.lineTo(cx - nx * w1 * 0.05, cy - ny * w1 * 0.05 + 3); g.stroke(); } }
  return [x1, y1, x2, y2];
}

function cuff(g, l, c) { const x = l[0] + (l[2] - l[0]) * 0.86, y = l[1] + (l[3] - l[1]) * 0.86; g.strokeStyle = IK; g.lineCap = 'round'; g.lineWidth = 27; g.beginPath(); g.moveTo(x, y); g.lineTo(l[0] + (l[2] - l[0]) * 0.96, l[1] + (l[3] - l[1]) * 0.96); g.stroke(); g.strokeStyle = c; g.lineWidth = 20; g.stroke(); }
function hatch(g, clipPath, x0, y0, x1, y1, step = 11, a = 0.32) { g.save(); clipPath(); g.clip(); g.strokeStyle = alpha(IK, a); g.lineWidth = 2.4; g.beginPath(); for (let x = x0 - (y1 - y0); x < x1; x += step) { g.moveTo(x, y1); g.lineTo(x + (y1 - y0), y0); } g.stroke(); g.restore(); }
// o: { x, y (ground), s, facing, pose, outfit, expr, blink, light:[dx,dy], rimColor }
// outfit: { top:'hoodie'|'coat', color, pants, shoes, skin, hair, hairStyle:'messy'|'ponytail'|'bun', hat:null|{color}, scarf:null|color, mitt }
export function drawPerson(g, o) {
  const p = o.pose || PP.stand, of = o.outfit, s = (o.s || 1) * (of.kid ? 0.72 : 1), f = o.facing || 1;
  const skin = of.skin || '#f0c6a4', hair = of.hair || '#1c1418', rim = o.rimColor || '#ffd6a0';
  const dark = (c, k = -0.28) => shade(c, k);
  // keep the lowest foot on the ground whatever the pose (crouch, sit, kick)
  const footY = (l) => -D.hip + Math.cos(l[0]) * D.thigh + Math.cos(l[0] + l[1]) * D.shin;
  const lift = -Math.max(footY(p.lN), footY(p.lF));
  g.save(); g.translate(o.x, o.y - (p.bob || 0) * s); if (o.rot) g.rotate(o.rot * f); g.scale(s * f, s); g.translate(0, lift);
  // contact shadow
  if (!o.noShadow) { g.fillStyle = 'rgba(20,10,30,.28)'; g.beginPath(); g.ellipse(0, 4 - lift, 70, 12, 0, 0, 7); g.fill(); }
  const lean = p.lean || 0, hipX = 0, hipY = -D.hip;
  const shX = hipX + Math.sin(lean) * (D.shoulder - D.hip), shY = -D.shoulder + (1 - Math.cos(lean)) * 40;
  // ---- far side (darker) ----
  const legW = [37, 30, 26], armW = [29, 23, 19];
  const fl = limb(g, hipX - 6, hipY, p.lF[0], D.thigh, p.lF[1], D.shin, ...legW, dark(of.pants, -0.35));
  boot(g, fl[2], fl[3], dark(of.shoes, -0.3)); pantHem(g, fl, dark(of.pants, -0.35));
  const fa = limb(g, shX - 8, shY + 10, p.aF[0], D.upper, p.aF[1], D.fore, ...armW, dark(of.color, -0.35));
  cuff(g, fa, dark(of.color, -0.5)); hand(g, fa, dark(of.mitt || skin, -0.3), p.hF || 'relaxed', o.handScale || 1);
  // ---- torso / clothes ----
  const hem = of.top === 'coat' ? 150 : 30, flare = of.top === 'coat' ? 30 + Math.abs(p.lN[0] - p.lF[0]) * 30 : 6;
  const torso = () => { g.beginPath(); g.moveTo(shX - 42, shY + 8); g.quadraticCurveTo(shX - 40, shY - 10, shX, shY - 12); g.quadraticCurveTo(shX + 40, shY - 10, shX + 42, shY + 10);
    g.quadraticCurveTo(hipX + 44, hipY - 40, hipX + 38 + flare * 0.5, hipY + hem); g.quadraticCurveTo(hipX, hipY + hem + 10, hipX - 38 - flare, hipY + hem - 4); g.quadraticCurveTo(hipX - 46, hipY - 40, shX - 42, shY + 8); g.closePath(); };
  torso(); g.fillStyle = of.color; g.fill();
  const shade1 = () => { g.beginPath(); g.moveTo(shX - 42, shY + 8); g.lineTo(shX - 6, shY); g.lineTo(hipX - 4, hipY + hem + 6); g.lineTo(hipX - 38 - flare, hipY + hem - 4); g.closePath(); };
  g.save(); torso(); g.clip(); g.fillStyle = dark(of.color, -0.18); shade1(); g.fill();                          // shadow half (light from front-top)
  g.restore(); hatch(g, () => { torso(); g.clip(); shade1(); }, shX - 60, shY - 10, shX + 10, hipY + hem + 10);
  if (of.top === 'hoodie') { g.fillStyle = dark(of.color, -0.1); g.beginPath(); g.moveTo(shX - 40, shY + 10); g.quadraticCurveTo(shX - 62, shY - 34, shX - 26, shY - 46); g.quadraticCurveTo(shX + 2, shY - 40, shX + 8, shY + 2); g.closePath(); g.fill(); g.strokeStyle = IK; g.lineWidth = 3.5; g.stroke();
    g.fillStyle = dark(of.color, -0.4); g.beginPath(); g.moveTo(shX - 30, shY + 2); g.quadraticCurveTo(shX - 44, shY - 26, shX - 22, shY - 34); g.quadraticCurveTo(shX - 6, shY - 26, shX - 4, shY); g.closePath(); g.fill();
    g.strokeStyle = alpha(IK, 0.4); g.lineWidth = 2; g.beginPath(); g.moveTo(shX - 50, shY - 8); g.quadraticCurveTo(shX - 40, shY - 30, shX - 24, shY - 40); g.stroke();
    g.fillStyle = dark(of.color, -0.12); rr2(g, hipX - 20, hipY - 56, 48, 34, 8); g.fill(); g.lineWidth = 3; g.stroke();             // pocket
    g.fillStyle = dark(of.color, -0.3); rr2(g, hipX - 38, hipY + 16, 78, 15, 6); g.fill(); g.strokeStyle = IK; g.lineWidth = 3; g.stroke(); g.strokeStyle = alpha(IK, 0.35); g.lineWidth = 1.8; for (let k = -32; k < 38; k += 6) { g.beginPath(); g.moveTo(hipX + k, hipY + 19); g.lineTo(hipX + k, hipY + 28); g.stroke(); }   // ribbed waistband
    g.strokeStyle = '#f2ece0'; g.lineWidth = 3; g.beginPath(); g.moveTo(shX + 10, shY + 14); g.lineTo(shX + 8, shY + 62); g.moveTo(shX + 20, shY + 14); g.lineTo(shX + 21, shY + 56); g.stroke();
    g.fillStyle = '#c9ccd6'; g.strokeStyle = IK; g.lineWidth = 1.6; for (const [ax, ay] of [[shX + 8, shY + 62], [shX + 21, shY + 56]]) { g.beginPath(); g.rect(ax - 3, ay - 2, 6, 9); g.fill(); g.stroke(); } }
  if (of.top === 'coat') { g.strokeStyle = dark(of.color, -0.35); g.lineWidth = 3; g.beginPath(); g.moveTo(shX + 8, shY + 10); g.lineTo(hipX + 12, hipY + hem); g.stroke(); for (let k = 0; k < 3; k++) { g.fillStyle = dark(of.color, -0.4); g.beginPath(); g.arc(shX + 14 - k * 2, shY + 50 + k * 50, 4, 0, 7); g.fill(); } }
  if (of.top === 'hoodie') { g.strokeStyle = alpha(IK, 0.35); g.lineWidth = 2; g.beginPath(); g.moveTo(shX + 14, shY - 4); g.quadraticCurveTo(shX + 30, shY + 16, shX + 38, shY + 40); g.stroke(); }
  torso(); g.strokeStyle = IK; g.lineWidth = 4.5; g.lineJoin = 'round'; g.stroke();
  // rim light along the front edge
  g.strokeStyle = alpha(rim, 0.75); g.lineWidth = 4; g.beginPath(); g.moveTo(shX + 32, shY + 6); g.lineTo(hipX + 33 + flare * 0.5, hipY + hem - 4); g.stroke();
  // ---- near leg ----
  const nl = limb(g, hipX + 8, hipY + 4, p.lN[0], D.thigh, p.lN[1], D.shin, ...legW, of.pants);
  boot(g, nl[2], nl[3], of.shoes); pantHem(g, nl, of.pants);
  g.strokeStyle = alpha(rim, 0.4); g.lineWidth = 3; g.lineCap = 'round'; { const ang = p.lN[0], ox = Math.cos(ang) * 14, oy = -Math.sin(ang) * 14; g.beginPath(); g.moveTo(hipX + 8 + ox, hipY + 10 + oy); g.lineTo(nl[0] + ox * 0.8, nl[1] + oy * 0.8); g.stroke(); }
  // ---- scarf (wrapped part; the long tail is drawn by the shot when it is used as a rope) ----
  if (of.scarf) { g.fillStyle = dark(of.scarf, -0.2); rr2(g, shX - 20, shY - 2, 16, 50, 4); g.fill(); g.strokeStyle = IK; g.lineWidth = 3; g.stroke(); g.fillStyle = of.scarf; g.beginPath(); g.ellipse(shX + 2, shY - 6, 31, 15, 0.1, 0, 7); g.fill(); g.stroke(); g.strokeStyle = alpha(IK, 0.35); g.lineWidth = 2; for (let k = -2; k <= 2; k++) { g.beginPath(); g.moveTo(shX + k * 10, shY - 18); g.lineTo(shX + k * 10 + 3, shY + 6); g.stroke(); } }
  // ---- head ----
  const nx = shX + 4 + Math.sin(lean) * 20, ny = -D.neck;
  g.lineCap = 'round'; g.strokeStyle = IK; g.lineWidth = 27; g.beginPath(); g.moveTo(shX + 2, shY); g.lineTo(nx + 2, ny + 4); g.stroke(); g.strokeStyle = dark(skin, -0.15); g.lineWidth = 20; g.stroke();
  g.fillStyle = alpha(dark(skin, -0.45), 0.55); g.beginPath(); g.ellipse(nx + 4, ny + 2, 15, 7, 0.2, 0, 7); g.fill();   // shadow under the jaw
  g.save(); g.translate(nx + 4, ny - D.headR + 4); g.rotate(p.head || 0);
  const R = D.headR;
  const headShape = (fn) => { g.beginPath(); g.ellipse(0, 0, R * 0.95, R * 1.12, 0, 0, 7); fn();
    g.beginPath(); g.moveTo(R * 0.2, R * 0.5); g.quadraticCurveTo(R * 0.9, R * 1.15, R * 0.15, R * 1.22); g.lineTo(-R * 0.4, R * 0.8); fn();
    g.beginPath(); g.moveTo(R * 0.85, -R * 0.1); g.quadraticCurveTo(R * 1.35, R * 0.22, R * 0.86, R * 0.38); g.lineTo(R * 0.6, R * 0.3); fn(); };
  g.strokeStyle = IK; g.lineWidth = 8; g.lineJoin = 'round'; headShape(() => g.stroke());
  g.fillStyle = skin; headShape(() => g.fill());
  g.save(); headShape(() => {}); g.beginPath(); g.ellipse(0, 0, R * 0.95, R * 1.12, 0, 0, 7); g.clip(); g.fillStyle = alpha(dark(skin, -0.2), 0.3); g.beginPath(); g.ellipse(-R * 0.3, R * 1.2, R * 0.7, R * 0.25, 0, 0, 7); g.fill(); g.restore();  // shade on the back of the head
  g.strokeStyle = alpha(IK, 0.6); g.lineWidth = 2.5; g.beginPath(); g.moveTo(R * 1.05, R * 0.3); g.quadraticCurveTo(R * 0.9, R * 0.4, R * 0.7, R * 0.32); g.stroke();   // nostril line
  g.fillStyle = dark(skin, -0.12); g.beginPath(); g.ellipse(-R * 0.12, R * 0.16, R * 0.17, R * 0.25, 0.15, 0, 7); g.fill(); g.strokeStyle = IK; g.lineWidth = 2.5; g.stroke(); g.beginPath(); g.arc(-R * 0.12, R * 0.16, R * 0.08, -1, 1.6); g.stroke();       // ear
  const ex = o.expr || 'smile', blink = o.blink;
  const blush = ex === 'happy' || ex === 'smile' ? 0.45 : ex === 'angry' ? 0.3 : 0.22;
  g.fillStyle = `rgba(230,100,95,${blush})`; g.beginPath(); g.ellipse(R * 0.42, R * 0.45, R * 0.22, R * 0.12, 0, 0, 7); g.fill();     // cheek
  g.save(); g.beginPath(); g.ellipse(0, 0, R * 0.95, R * 1.12, 0, 0, 7); g.clip(); g.strokeStyle = alpha(rim, 0.55); g.lineWidth = 5; g.beginPath(); g.ellipse(0, 0, R * 0.95, R * 1.12, 0, -1.25, -0.35); g.stroke(); g.restore();
  g.fillStyle = alpha('#ffffff', 0.25); g.beginPath(); g.ellipse(R * 1.08, R * 0.12, R * 0.1, R * 0.06, -0.4, 0, 7); g.fill();     // nose highlight
  // ---- eyes: near eye full, far eye narrow (3/4 view); lids follow the expression ----
  const LID = { angry: [0.2, 0.55, 0], determined: [0.3, 0.3, 0], worried: [0.4, 0.05, 0], sad: [0.45, 0.12, 0.1], surprised: [-0.05, -0.05, 0], smile: [0.1, 0.1, 0], happy: [0.05, 0.05, 0.42], smirk: [0.28, 0.18, 0.1], scared: [-0.08, -0.08, 0] }[ex] || [0.12, 0.12, 0];
  const eye = (cx, cy, w, h, look) => {
    if (blink) { g.strokeStyle = IK; g.lineWidth = 4.5; g.beginPath(); g.moveTo(cx - w, cy); g.quadraticCurveTo(cx, cy + h * 0.45, cx + w, cy); g.stroke(); return; }
    const W = ex === 'surprised' ? w * 1.12 : w, H = ex === 'surprised' ? h * 1.15 : h;
    const white = () => { g.beginPath(); g.ellipse(cx, cy, W, H, 0, 0, 7); };
    white(); g.fillStyle = '#fbf7f0'; g.fill();
    g.save(); white(); g.clip();
    const ix = cx + W * 0.28 * look, iy = cy + H * 0.08, ir = Math.min(W, H) * 0.62;
    g.fillStyle = '#6b4024'; g.beginPath(); g.ellipse(ix, iy, ir * 0.95, ir * 1.05, 0, 0, 7); g.fill();
    g.fillStyle = '#3a2214'; g.beginPath(); g.ellipse(ix, iy + ir * 0.35, ir * 0.95, ir * 0.6, 0, 0, Math.PI); g.fill();
    g.fillStyle = '#120c12'; g.beginPath(); g.ellipse(ix, iy, ir * 0.48, ir * 0.55, 0, 0, 7); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(ix + ir * 0.3, iy - ir * 0.35, ir * 0.26, 0, 7); g.fill(); g.beginPath(); g.arc(ix - ir * 0.32, iy + ir * 0.38, ir * 0.12, 0, 7); g.fill();
    g.fillStyle = alpha(dark(skin, -0.35), 0.35); g.fillRect(cx - W - 2, cy - H - 2, W * 2 + 4, H * 0.45);           // lid shadow on the white
    const [uo, ui, lo] = LID, yL = cy - H + uo * 2 * H, yR = cy - H + ui * 2 * H;
    g.fillStyle = skin; g.beginPath(); g.moveTo(cx - W - 3, cy - H - 3); g.lineTo(cx + W + 3, cy - H - 3); g.lineTo(cx + W + 3, yR); g.lineTo(cx - W - 3, yL); g.closePath(); g.fill();
    if (lo > 0) { g.beginPath(); g.ellipse(cx, cy + H * (2.1 - lo * 2), W * 1.4, H * 1.1, 0, 0, 7); g.fill(); }
    g.restore();
    g.strokeStyle = IK; g.lineWidth = 2.5; white(); g.stroke();
    g.lineWidth = 5.5; g.lineCap = 'round'; g.beginPath();                                                   // upper lash line follows the lid
    if (uo <= 0.02 && ui <= 0.02) g.ellipse(cx, cy, W, H, 0, Math.PI * 1.08, Math.PI * 1.95); else { g.moveTo(cx - W, Math.max(yL, cy - H * 0.9)); g.lineTo(cx + W, Math.max(yR, cy - H * 0.9)); }
    g.stroke(); g.lineWidth = 3; g.beginPath(); g.moveTo(cx + W * 0.85, cy - H * 0.55); g.lineTo(cx + W * 1.25, cy - H * 0.8); g.stroke();   // lash flick
    if (lo > 0) { const ly = cy + H * (1 - 2 * lo); g.lineWidth = 2.8; g.beginPath(); g.moveTo(cx - W * 0.95, ly + H * 0.3); g.quadraticCurveTo(cx, ly - H * 0.15, cx + W * 0.95, ly + H * 0.3); g.stroke(); }
  };
  eye(R * 0.48, -R * 0.06, R * 0.22, R * 0.28, 0.5);
  // ---- brows: tapered shapes, angle by expression ----
  const bt = { smirk: 0.18, scared: -0.45, angry: 0.42, determined: 0.3, worried: -0.4, sad: -0.4, surprised: -0.2, smile: -0.05, happy: -0.12 }[ex] ?? 0;
  const bLift = ex === 'surprised' || ex === 'scared' ? -R * 0.12 : ex === 'angry' ? R * 0.06 : 0;
  const brow = (x0, x1, y, th) => { g.fillStyle = hair; g.strokeStyle = IK; g.lineWidth = 2;
    const y0 = y + bLift - bt * R * 0.22, y1 = y + bLift + bt * R * 0.22;
    g.beginPath(); g.moveTo(x0, y0 + th * 0.3); g.quadraticCurveTo((x0 + x1) / 2, Math.min(y0, y1) - th * 0.9, x1, y1 - th * 0.2); g.lineTo(x1, y1 + th * 0.35); g.quadraticCurveTo((x0 + x1) / 2, Math.min(y0, y1) + th * 0.2, x0, y0 + th * 1.2); g.closePath(); g.fill(); g.stroke(); };
  brow(R * 0.16, R * 0.62, -R * 0.42, R * 0.13);
  // ---- mouth: a real shape per expression ----
  g.strokeStyle = IK; g.lineWidth = 3.5; g.lineCap = 'round'; g.lineJoin = 'round';
  const DARK = '#4a1820', TONG = '#d9636b';
  const openMouth = (path, teeth, tongue) => { path(); g.fillStyle = DARK; g.fill(); g.save(); path(); g.clip();
    if (teeth) { g.fillStyle = '#fbf7f0'; g.fillRect(-R, -R * 2, R * 3, R * 2 + teeth); }
    if (tongue) { g.fillStyle = TONG; g.beginPath(); g.ellipse(tongue[0], tongue[1], R * 0.2, R * 0.12, 0, 0, 7); g.fill(); }
    g.restore(); path(); g.stroke(); };
  const talk = Math.max(0, Math.min(1, o.talk || 0));
  if (talk > 0.08 && ex !== 'happy' && ex !== 'surprised' && ex !== 'scared') {
    const up = ex === 'angry' || ex === 'sad' || ex === 'worried' ? 0.06 : -0.04;
    openMouth(() => { g.beginPath(); g.moveTo(R * 0.36, R * (0.62 + up)); g.quadraticCurveTo(R * 0.6, R * (0.56 - up), R * 0.84, R * (0.6 + up)); g.quadraticCurveTo(R * 0.62, R * (0.66 + 0.55 * talk), R * 0.36, R * (0.62 + up)); g.closePath(); }, R * 0.66, talk > 0.5 ? [R * 0.6, R * (0.68 + 0.42 * talk)] : null); }
  else if (ex === 'scared') openMouth(() => { g.beginPath(); g.moveTo(R * 0.36, R * 0.62); g.lineTo(R * 0.86, R * 0.58); g.lineTo(R * 0.84, R * 0.86); g.quadraticCurveTo(R * 0.6, R * 0.8, R * 0.38, R * 0.9); g.closePath(); }, R * 0.7, null);
  else if (ex === 'smirk') { g.beginPath(); g.moveTo(R * 0.4, R * 0.7); g.quadraticCurveTo(R * 0.64, R * 0.72, R * 0.86, R * 0.5); g.stroke(); g.beginPath(); g.moveTo(R * 0.83, R * 0.46); g.quadraticCurveTo(R * 0.9, R * 0.5, R * 0.86, R * 0.57); g.stroke(); }
  else if (ex === 'happy') openMouth(() => { g.beginPath(); g.moveTo(R * 0.3, R * 0.5); g.quadraticCurveTo(R * 0.6, R * 1.02, R * 0.9, R * 0.46); g.quadraticCurveTo(R * 0.6, R * 0.58, R * 0.3, R * 0.5); g.closePath(); }, R * 0.6, [R * 0.6, R * 0.86]);
  else if (ex === 'surprised') openMouth(() => { g.beginPath(); g.ellipse(R * 0.6, R * 0.7, R * 0.13, R * 0.19, 0, 0, 7); }, R * 0.55, [R * 0.6, R * 0.86]);
  else if (ex === 'angry') { const m = () => { g.beginPath(); g.moveTo(R * 0.32, R * 0.8); g.quadraticCurveTo(R * 0.6, R * 0.5, R * 0.9, R * 0.66); g.lineTo(R * 0.88, R * 0.86); g.quadraticCurveTo(R * 0.6, R * 0.76, R * 0.34, R * 0.95); g.closePath(); };
    m(); g.fillStyle = '#fbf7f0'; g.fill(); g.save(); m(); g.clip(); g.strokeStyle = alpha(IK, 0.8); g.lineWidth = 2; g.beginPath(); g.moveTo(R * 0.3, R * 0.86); g.quadraticCurveTo(R * 0.6, R * 0.64, R * 0.92, R * 0.76); for (let k = 0; k < 4; k++) { const x = R * (0.44 + k * 0.12); g.moveTo(x, R * 0.5); g.lineTo(x, R * 1); } g.stroke(); g.restore(); g.strokeStyle = IK; g.lineWidth = 3.5; m(); g.stroke(); }
  else { g.beginPath();
    if (ex === 'smile') { g.moveTo(R * 0.34, R * 0.56); g.quadraticCurveTo(R * 0.6, R * 0.82, R * 0.86, R * 0.52); g.stroke(); g.beginPath(); g.moveTo(R * 0.31, R * 0.5); g.lineTo(R * 0.37, R * 0.6); }
    else if (ex === 'worried') { g.moveTo(R * 0.4, R * 0.7); g.bezierCurveTo(R * 0.5, R * 0.6, R * 0.62, R * 0.78, R * 0.78, R * 0.64); }
    else if (ex === 'sad') { g.moveTo(R * 0.4, R * 0.76); g.quadraticCurveTo(R * 0.6, R * 0.58, R * 0.8, R * 0.74); }
    else if (ex === 'determined') { g.moveTo(R * 0.4, R * 0.66); g.lineTo(R * 0.76, R * 0.63); g.lineTo(R * 0.8, R * 0.69); }
    else { g.moveTo(R * 0.42, R * 0.66); g.lineTo(R * 0.72, R * 0.63); }
    g.stroke(); }
  // hair
  g.fillStyle = hair;
  if (of.hairStyle === 'ponytail') { g.beginPath(); g.ellipse(-R * 0.1, -R * 0.55, R * 1.02, R * 0.72, -0.15, Math.PI * 0.95, Math.PI * 2.1); g.fill(); g.beginPath(); g.ellipse(-R * 1.1, -R * 0.1, R * 0.38, R * 0.85, 0.5, 0, 7); g.fill(); }
  else { g.beginPath(); g.moveTo(-R * 0.95, R * 0.25); const spikes = of.hat ? [[-1.02, -0.5], [-0.95, -0.82], [0.85, -0.85], [0.98, -0.55], [0.75, -0.42]] : [[-1.25, -0.6], [-0.9, -0.95], [-1.05, -1.45], [-0.45, -1.2], [-0.35, -1.75], [0.15, -1.3], [0.45, -1.62], [0.75, -1.1], [1.25, -1.05], [0.95, -0.55], [0.75, -0.42]];
    spikes.forEach(([a, b]) => g.lineTo(R * a, R * b)); g.lineTo(R * 0.1, -R * 0.62); g.lineTo(-R * 0.3, -R * 0.25); g.lineTo(-R * 0.62, R * 0.5); g.closePath(); g.fill(); g.strokeStyle = IK; g.lineWidth = 3.5; g.stroke();
    if (!of.hat) { g.strokeStyle = alpha(mix(hair, '#8a90b8', 0.5), 0.75); g.lineWidth = 3; g.lineCap = 'round';
      for (const [a0, b0, a1, b1, a2, b2] of [[-0.75, -0.55, -0.6, -1.0, -0.85, -1.3], [-0.2, -0.7, -0.05, -1.05, -0.25, -1.5], [0.3, -0.75, 0.45, -1.0, 0.4, -1.4]]) { g.beginPath(); g.moveTo(R * a0, R * b0); g.quadraticCurveTo(R * a1, R * b1, R * a2, R * b2); g.stroke(); }
      g.strokeStyle = alpha(rim, 0.7); g.lineWidth = 3.5; g.beginPath(); g.moveTo(R * 0.2, -R * 1.28); g.lineTo(R * 0.45, -R * 1.55); g.moveTo(R * 0.85, -R * 1.07); g.lineTo(R * 1.15, -R * 1.05); g.stroke(); } }
  if (of.hat) { g.strokeStyle = IK; g.lineWidth = 3.5;
    g.fillStyle = '#f2f2f2'; g.beginPath(); g.arc(-R * 0.1, -R * 1.55, R * 0.3, 0, 7); g.fill(); g.stroke();
    g.fillStyle = of.hat.color; g.beginPath(); g.ellipse(-R * 0.05, -R * 0.75, R * 1.05, R * 0.82, -0.1, Math.PI, 0); g.closePath(); g.fill(); g.stroke();
    g.save(); g.clip(); g.strokeStyle = alpha(IK, 0.3); g.lineWidth = 2.2; for (let k = -5; k <= 5; k++) { g.beginPath(); g.moveTo(k * R * 0.2, -R * 0.75); g.lineTo(k * R * 0.14, -R * 1.6); g.stroke(); } g.restore();
    g.fillStyle = dark(of.hat.color, -0.2); rr2(g, -R * 1.12, -R * 0.82, R * 2.14, R * 0.34, 4); g.fill(); g.strokeStyle = IK; g.lineWidth = 3.5; g.stroke(); }
  
  g.restore();
  // ---- near arm (on top) ----
  const na = limb(g, shX + 6, shY + 12, p.aN[0], D.upper, p.aN[1], D.fore, ...armW, of.color); cuff(g, na, dark(of.color, -0.3));
  g.strokeStyle = alpha(rim, 0.6); g.lineWidth = 3; g.beginPath(); g.moveTo(shX + 14, shY + 16); g.lineTo(na[0] + 8, na[1]); g.stroke();
  hand(g, na, of.mitt || skin, p.hN || 'relaxed', o.handScale || 1);
  if (o.prop === 'phone') { g.fillStyle = '#16131c'; g.save(); g.translate(na[2] + 6, na[3] - 14); g.rotate(-0.4); g.fillRect(-9, -18, 18, 34); g.fillStyle = '#8fd6ff'; g.fillRect(-6, -14, 12, 24); g.restore(); }
  g.restore();
  // return the world-space neck point (for the scarf rope)
  return { neck: [o.x + f * (shX + 2) * s, o.y + (shY - 6 + lift) * s], hand: [o.x + f * na[2] * s, o.y + (na[3] + lift) * s] };
}
function boot(g, x, y, c) {   // sneaker: upper, toe cap, laces, white sole
  g.lineJoin = 'round'; g.strokeStyle = IK; g.lineWidth = 3.5;
  g.fillStyle = c; g.beginPath(); g.moveTo(x - 15, y - 14); g.quadraticCurveTo(x - 19, y + 2, x - 15, y + 6); g.lineTo(x + 34, y + 6); g.quadraticCurveTo(x + 38, y - 6, x + 22, y - 10); g.quadraticCurveTo(x + 8, y - 12, x + 6, y - 18); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = alpha('#ffffff', 0.55); g.lineWidth = 2.2; g.beginPath(); g.moveTo(x + 4, y - 12); g.lineTo(x + 10, y - 9); g.moveTo(x + 9, y - 15); g.lineTo(x + 15, y - 11); g.stroke();   // laces
  g.strokeStyle = alpha(IK, 0.5); g.lineWidth = 2; g.beginPath(); g.moveTo(x + 20, y - 9); g.quadraticCurveTo(x + 22, y, x + 30, y + 1); g.stroke();   // toe cap
  g.fillStyle = '#efe8dc'; g.strokeStyle = IK; g.lineWidth = 3; g.beginPath(); g.moveTo(x - 17, y + 3); g.lineTo(x + 37, y + 3); g.quadraticCurveTo(x + 39, y + 11, x + 33, y + 12); g.lineTo(x - 14, y + 12); g.quadraticCurveTo(x - 19, y + 9, x - 17, y + 3); g.closePath(); g.fill(); g.stroke();
}
function pantHem(g, l, c) { const x = l[0] + (l[2] - l[0]) * 0.9, y = l[1] + (l[3] - l[1]) * 0.9; g.fillStyle = c; g.strokeStyle = IK; g.lineWidth = 3; g.beginPath(); g.ellipse(x + 2, y, 18, 8, 0, 0, 7); g.fill(); g.stroke(); }
// hand: palm + four separate fingers + thumb, oriented along the forearm. style: relaxed | open | fist | point
function hand(g, l, c, style = 'relaxed', k = 1) {
  const a = Math.atan2(l[2] - l[0], l[3] - l[1]);
  g.save(); g.translate(l[2], l[3]); g.rotate(-a); g.scale(k * 1.15, k * 1.15); g.lineCap = 'round'; g.lineJoin = 'round';
  const seg = (pts, w) => { g.beginPath(); g.moveTo(pts[0], pts[1]); if (pts.length > 4) g.quadraticCurveTo(pts[2], pts[3], pts[4], pts[5]); else g.lineTo(pts[2], pts[3]); g.strokeStyle = IK; g.lineWidth = w + 5; g.stroke(); g.strokeStyle = c; g.lineWidth = w; g.stroke(); };
  const nub = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = c; g.fill(); g.strokeStyle = IK; g.lineWidth = 2.6; g.stroke(); };
  const palm = (w, h, y) => { g.beginPath(); g.ellipse(0, y, w, h, 0, 0, 7); g.fillStyle = c; g.fill(); g.strokeStyle = IK; g.lineWidth = 3.4; g.beginPath(); g.ellipse(0, y, w, h, 0, Math.PI * 0.82, Math.PI * 2.18); g.stroke(); };
  if (style === 'thumb') { [-8, -3, 2, 7].forEach(x => nub(x, 20, 5.2)); palm(13, 12, 10); g.strokeStyle = IK; g.lineWidth = 2; g.beginPath(); g.moveTo(-10, 17); g.quadraticCurveTo(-2, 14, 5, 16); g.stroke();
    const ux = -Math.sin(-a), uy = -Math.cos(-a);   // world "up" in hand space
    seg([9, 6, 9 + ux * 20, 6 + uy * 20], 7.2); }
  else if (style === 'fist' || style === 'point') {
    const xs = style === 'point' ? [-8, -3, 2] : [-8, -3, 2, 7];
    xs.forEach(x => nub(x, 20, 5.2));                                                                 // curled fingers (knuckles)
    if (style === 'point') seg([6, 14, 8, 42], 6.2);                                                  // index finger out
    palm(13, 12, 10);
    g.strokeStyle = IK; g.lineWidth = 2; g.beginPath(); g.moveTo(-10, 17); g.quadraticCurveTo(-2, 14, 5, 16); g.stroke();
    seg([11, 3, 13, 12, 6, 17], 6.6);                                                                  // thumb wrapped over the fingers
  } else {
    const open = style === 'open';
    const F = open ? [[-8, 13, -12, 31], [-3, 15, -4.5, 35], [2.5, 15, 3.5, 35], [7.5, 13, 11, 31]]
                   : [[-8, 13, -9, 24, -4, 28], [-3, 15, -3, 27, 2, 31], [2.5, 15, 3, 27, 7.5, 30], [7.5, 13, 8.5, 22, 11.5, 25]];
    F.forEach(f => seg(f, 5.6));                                                                      // back to front, each with its own outline
    palm(12.5, 12, 8);
    seg(open ? [9, 3, 21, 13] : [10, 4, 15, 12, 10, 18], 6.6);                                         // thumb on the front side
  }
  g.restore();
}
function mitt(g, x, y, c) { g.strokeStyle = IK; g.lineWidth = 3.5; g.fillStyle = c; g.beginPath(); g.ellipse(x + 10, y - 2, 7, 10, 0.6, 0, 7); g.fill(); g.stroke(); g.beginPath(); g.ellipse(x, y + 4, 15, 18, 0, 0, 7); g.fill(); g.stroke(); }
function rr2(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }

// ink-outlined version: draws the person on a scratch canvas, then stamps a dark silhouette around it (line-art look)
let _scratch = null;
export function drawPersonInk(g, o, ink = '#1a1218', w = 4) {
  const c = g.canvas; if (!_scratch || _scratch.width !== c.width || _scratch.height !== c.height) { _scratch = document.createElement('canvas'); _scratch.width = c.width; _scratch.height = c.height; }
  const sg = _scratch.getContext('2d'); sg.setTransform(1, 0, 0, 1, 0, 0); sg.clearRect(0, 0, c.width, c.height); sg.setTransform(g.getTransform());
  const res = drawPerson(sg, { ...o, noShadow: true });
  g.save(); g.fillStyle = 'rgba(20,10,30,.3)'; g.beginPath(); g.ellipse(o.x, o.y + 4 * (o.s || 1), 70 * (o.s || 1) * (o.outfit?.kid ? 0.72 : 1), 12 * (o.s || 1), 0, 0, 7); g.fill(); g.restore();
  const sil = document.createElement('canvas'); sil.width = c.width; sil.height = c.height; const ig = sil.getContext('2d');
  ig.drawImage(_scratch, 0, 0); ig.globalCompositeOperation = 'source-in'; ig.fillStyle = ink; ig.fillRect(0, 0, c.width, c.height);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); const px = w * (c.width / 1080);
  for (let a = 0; a < 8; a++) g.drawImage(sil, Math.cos(a * Math.PI / 4) * px, Math.sin(a * Math.PI / 4) * px);
  g.drawImage(_scratch, 0, 0); g.restore();
  return res;
}
