// S14 «Диорама»: игрушечная квартира-миниатюра в разрезе, Three.js, тилт-шифт (размытие верха/низа), сочные цвета.
import * as THREE from 'three';
import { RoundedBoxGeometry } from './RoundedBoxGeometry.js';
import { W, H, story, seg, eo, eio, lerp, rnd, rr, wrap } from './common.js';

let renderer, scene, camera, vac, led, sock37, sofa, human, pileGroup, dropSock, glcanvas;
const blurC = document.createElement('canvas'); blurC.width = W; blurC.height = H; const bctx = blurC.getContext('2d');
const P = (x, y) => [(x - 0.5) * 10, (y - 0.5) * 10];

function mat(c, r = 0.6, m = 0) { return new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m }); }
function rbox(w, h, d, r, m) { const g = new RoundedBoxGeometry(w, h, d, 4, r); const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; return o; }

function planks() {
  const c = document.createElement('canvas'); c.width = c.height = 1024; const x = c.getContext('2d'); const R = rnd(5);
  for (let i = 0; i < 16; i++) for (let j = 0; j < 4; j++) { const l = 60 + R() * 25; x.fillStyle = `hsl(28,${45 + R() * 10}%,${l * 0.8}%)`;
    const off = (i % 2) * 128; x.fillRect(j * 256 + off - 256 * (j * 256 + off >= 1024 ? 4 : 0), i * 64, 254, 62); }
  x.globalAlpha = .08; for (let k = 0; k < 400; k++) { x.fillStyle = '#3b2412'; x.fillRect(R() * 1024, R() * 1024, 60 + R() * 120, 2); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(2, 2); return t;
}
function wallpaper() {
  const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d'); x.fillStyle = '#f2b8a0'; x.fillRect(0, 0, 512, 512);
  x.fillStyle = '#eaa58b'; for (let i = 0; i < 16; i++) x.fillRect(i * 32, 0, 12, 512);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(3, 1.5); return t;
}
function makeSock(main = '#ffffff', stripe = '#e63946') {
  const g = new THREE.Group(); const m = mat(main, 0.95), s = mat(stripe, 0.9);
  const leg = rbox(0.28, 0.12, 0.7, 0.05, m); leg.position.z = -0.2; g.add(leg);
  const foot = rbox(0.28, 0.12, 0.45, 0.05, m); foot.position.set(0.12, 0, 0.18); foot.rotation.y = -1.1; g.add(foot);
  const st = rbox(0.3, 0.13, 0.1, 0.03, s); st.position.z = -0.45; g.add(st);
  return g;
}

export async function init() {
  glcanvas = document.createElement('canvas'); glcanvas.width = W; glcanvas.height = H;
  renderer = new THREE.WebGLRenderer({ canvas: glcanvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
  scene = new THREE.Scene(); scene.background = new THREE.Color('#bfe3ff');
  camera = new THREE.PerspectiveCamera(30, W / H, 0.1, 200);
  scene.add(new THREE.HemisphereLight('#fff4e0', '#8aa0c0', 1.3));
  const sun = new THREE.DirectionalLight('#fff1d6', 2.4); sun.position.set(-8, 14, 6); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 }); scene.add(sun);
  // подставка-диорама
  const base = rbox(11, 1.2, 11, 0.25, mat('#2d3142', 0.5)); base.position.y = -0.62; scene.add(base);
  const floor = new THREE.Mesh(new THREE.BoxGeometry(10, 0.1, 10), new THREE.MeshStandardMaterial({ map: planks(), roughness: 0.55 })); floor.receiveShadow = true; scene.add(floor);
  const wm = new THREE.MeshStandardMaterial({ map: wallpaper(), roughness: 0.9 });
  const w1 = new THREE.Mesh(new THREE.BoxGeometry(10, 4, 0.25), wm); w1.position.set(0, 2, -5.1); w1.receiveShadow = true; scene.add(w1);
  const w2 = new THREE.Mesh(new THREE.BoxGeometry(0.25, 4, 10), wm); w2.position.set(-5.1, 2, 0); w2.receiveShadow = true; scene.add(w2);
  for (const [x, z, w, d] of [[0, -4.95, 10, 0.1], [-4.95, 0, 0.1, 10]]) { const b = rbox(w, 0.25, d, 0.03, mat('#ffffff', 0.4)); b.position.set(x, 0.15, z); scene.add(b); }
  // окно
  const win = rbox(2.4, 1.8, 0.1, 0.08, mat('#ffffff', 0.4)); win.position.set(-1.5, 2.4, -4.95); scene.add(win);
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(2.1, 1.5), new THREE.MeshStandardMaterial({ color: '#25407a', emissive: '#1b2f66', emissiveIntensity: 0.6 })); glass.position.set(-1.5, 2.4, -4.88); scene.add(glass);
  // ковёр, растение, лампа
  const rug = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 2.4, 0.04, 48), mat('#7bdff2', 0.95)); rug.position.set(-1, 0.07, 1.2); rug.receiveShadow = true; scene.add(rug);
  const rug2 = new THREE.Mesh(new THREE.CylinderGeometry(1.7, 1.7, 0.05, 48), mat('#b2f7ef', 0.95)); rug2.position.set(-1, 0.08, 1.2); rug2.receiveShadow = true; scene.add(rug2);
  const pot = rbox(0.8, 0.8, 0.8, 0.15, mat('#f7d6e0', 0.5)); pot.position.set(-4.2, 0.45, -4.2); scene.add(pot);
  for (let i = 0; i < 9; i++) { const l = new THREE.Mesh(new THREE.SphereGeometry(0.35, 16, 12), mat('#3a9d5d', 0.7)); l.scale.set(1, 1.8, 0.4);
    l.position.set(-4.2 + Math.cos(i * 0.7) * 0.3, 1.3 + (i % 3) * 0.3, -4.2 + Math.sin(i * 0.7) * 0.3); l.rotation.set(Math.cos(i) * 0.6, i, Math.sin(i) * 0.6); l.castShadow = true; scene.add(l); }
  const lampP = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.6, 12), mat('#222', 0.3, 0.6)); lampP.position.set(4.3, 1.35, 1.6); scene.add(lampP);
  const shade = new THREE.Mesh(new THREE.ConeGeometry(0.55, 0.6, 24, 1, true), new THREE.MeshStandardMaterial({ color: '#ffe8a3', emissive: '#ffcf5c', emissiveIntensity: 0.8, side: THREE.DoubleSide })); shade.position.set(4.3, 2.75, 1.6); scene.add(shade);
  const bulb = new THREE.PointLight('#ffcf7a', 6, 6); bulb.position.set(4.3, 2.5, 1.6); scene.add(bulb);
  // гора носков (под диваном)
  pileGroup = new THREE.Group(); const R = rnd(21); const cols = ['#ffffff', '#ffd166', '#8ecae6', '#ffffff', '#cdb4db'];
  for (let i = 0; i < 36; i++) { const s = makeSock(cols[i % 5], i % 3 ? '#e63946' : '#264653'); const [x, z] = P(0.68 + R() * 0.28, 0.16 + R() * 0.2);
    s.position.set(x, 0.12 + R() * 0.45, z); s.rotation.set(R() * 1.2 - 0.6, R() * 6, R() * 1.2 - 0.6); pileGroup.add(s); }
  scene.add(pileGroup);
  // диван
  sofa = new THREE.Group(); const sm = mat('#e76f51', 0.85), cm = mat('#f4a261', 0.9);
  const seat = rbox(4, 0.7, 2.2, 0.25, sm); seat.position.y = 1.0; sofa.add(seat);
  const backr = rbox(4, 1.4, 0.5, 0.22, sm); backr.position.set(0, 1.7, -0.85); sofa.add(backr);
  for (const sx of [-2.05, 2.05]) { const a = rbox(0.5, 1.0, 2.2, 0.2, sm); a.position.set(sx, 1.3, 0); sofa.add(a); }
  for (const cx of [-0.95, 0.95]) { const c = rbox(1.8, 0.3, 1.8, 0.14, cm); c.position.set(cx, 1.45, 0.1); sofa.add(c); }
  for (const lx of [-1.8, 1.8]) for (const lz of [-0.9, 0.9]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.05, 0.65, 10), mat('#3d2b1f', 0.4)); l.position.set(lx, 0.33, lz); sofa.add(l); }
  const [sx, sz] = P(0.8, 0.26); sofa.position.set(sx, 0, sz); sofa.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); scene.add(sofa);
  // пылесос
  vac = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.64, 0.22, 48), mat('#22252b', 0.35, 0.2)); body.position.y = 0.17; vac.add(body);
  const topd = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.45, 0.03, 48), mat('#3a3f49', 0.2, 0.5)); topd.position.y = 0.295; vac.add(topd);
  const bump = new THREE.Mesh(new THREE.CylinderGeometry(0.66, 0.66, 0.12, 48, 1, true, -0.9, 1.8), mat('#9aa3ad', 0.4, 0.3)); bump.position.y = 0.14; bump.rotation.y = Math.PI / 2; vac.add(bump);
  const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.1, 24), mat('#111', 0.3)); lid.position.set(0.3, 0.33, 0); vac.add(lid);
  led = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), new THREE.MeshStandardMaterial({ color: '#39ff88', emissive: '#39ff88', emissiveIntensity: 2 })); led.position.set(-0.05, 0.32, 0); vac.add(led);
  // глазки-индикаторы (характер)
  for (const ez of [-0.14, 0.14]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 8), new THREE.MeshStandardMaterial({ color: '#7df9ff', emissive: '#7df9ff', emissiveIntensity: 1.5 })); e.position.set(0.5, 0.25, ez); e.scale.set(0.5, 1, 1); vac.add(e); }
  vac.traverse(o => { if (o.isMesh) o.castShadow = true; }); scene.add(vac);
  sock37 = makeSock('#ffffff', '#e63946'); sock37.traverse(o => { if (o.isMesh) o.castShadow = true; }); scene.add(sock37);
  dropSock = makeSock('#ffffff', '#e63946'); scene.add(dropSock);
  // человечек-игрушка
  human = new THREE.Group(); const skin = mat('#f1c27d', 0.6);
  const legsM = mat('#264653', 0.7);
  for (const lz of [-0.18, 0.18]) { const l = rbox(0.26, 0.9, 0.26, 0.1, legsM); l.position.set(0, 0.45, lz); l.name = 'leg'; human.add(l); }
  const torso = rbox(0.5, 0.9, 0.75, 0.2, mat('#f4d35e', 0.7)); torso.position.y = 1.35; human.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.34, 24, 18), skin); head.position.y = 2.1; human.add(head);
  const hair = new THREE.Mesh(new THREE.SphereGeometry(0.36, 24, 18, 0, Math.PI * 2, 0, 1.3), mat('#3d2b1f', 0.8)); hair.position.y = 2.15; human.add(hair);
  const arm = rbox(0.2, 0.75, 0.2, 0.08, mat('#f4d35e', 0.7)); arm.position.set(0.15, 1.55, 0.55); arm.rotation.x = -2.2; human.add(arm);
  const held = makeSock('#ffffff', '#e63946'); held.scale.setScalar(0.8); held.position.set(0.3, 2.1, 0.9); held.rotation.x = 1.4; human.add(held);
  human.traverse(o => { if (o.isMesh) o.castShadow = true; }); scene.add(human);
}

function place(t) {
  const s = story(t);
  const [x, z] = P(s.vac.x, s.vac.y); vac.position.set(x, 0.05, z); vac.rotation.y = -(s.vac.ang + s.wobble);
  led.material.emissiveIntensity = s.led ? 2.2 : 0.1;
  const [sx, sz] = P(s.sock.x, s.sock.y);
  if (s.suck < 1) { const k = eio(s.suck); sock37.visible = true; sock37.position.set(lerp(sx, x + 0.5, k), 0.12, lerp(sz, z, k)); sock37.scale.setScalar(1 - k * 0.9); sock37.rotation.set(0, 0.6 + k * 4, 0); } else sock37.visible = false;
  // диван подпрыгивает — «показать заначку»
  const lift = eo(seg(t, 5.5, 6.1)) * (1 - eio(seg(t, 7.8, 8.4)));
  sofa.position.y = lift * 1.6; sofa.rotation.z = lift * 0.12;
  pileGroup.visible = true;
  if (s.drop > 0 && s.drop < 1) { dropSock.visible = true; const [px, pz] = P(0.78, 0.22); dropSock.position.set(lerp(x, px, s.drop), 0.2 + Math.sin(s.drop * Math.PI) * 1.2, lerp(z, pz, s.drop)); dropSock.rotation.set(s.drop * 5, s.drop * 3, 0); } else dropSock.visible = false;
  human.visible = s.feet > 0.01;
  const hx = lerp(-7, -2.4, s.feet), hz = 2.6; human.position.set(hx, 0.05, hz); human.rotation.y = Math.sin(t * 2.2) * 0.8 + (s.feet < 0.99 ? 0 : 0);
  human.children.forEach((c, i) => { if (c.name === 'leg') c.rotation.z = Math.sin(t * 8 + i * Math.PI) * 0.4 * (s.feet < 0.98 ? 1 : 0.15); });
  return { s, lift };
}

export function frame(ctx, t) {
  const { s, lift } = place(t);
  const ang = lerp(0.62, 0.92, t / 9) ; const zoom = eio(seg(t, 5.0, 6.0)) * (1 - eio(seg(t, 8.0, 8.8)));
  const z1 = eio(seg(t, 0.3, 0.8)) * (1 - eio(seg(t, 1.6, 2.2)));
  const dist = lerp(27, 19, Math.max(zoom, z1 * 0.8));
  const tg = new THREE.Vector3(lerp(lerp(0, 0.4, z1), 2.6, zoom), 0.4, lerp(lerp(0, 1, z1), -2.2, zoom));
  camera.position.set(tg.x + Math.sin(ang) * dist * 0.62, tg.y + dist * 0.72, tg.z + Math.cos(ang) * dist * 0.62);
  camera.lookAt(tg); renderer.render(scene, camera);
  // тилт-шифт: резкая середина, размытые верх/низ
  ctx.filter = 'saturate(1.25) contrast(1.05)'; ctx.drawImage(glcanvas, 0, 0); ctx.filter = 'none';
  bctx.clearRect(0, 0, W, H); bctx.filter = 'blur(16px) saturate(1.25)'; bctx.drawImage(glcanvas, 0, 0); bctx.filter = 'none';
  bctx.globalCompositeOperation = 'destination-in'; const g = bctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(0.3, 'rgba(0,0,0,0)'); g.addColorStop(0.62, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,1)');
  bctx.fillStyle = g; bctx.fillRect(0, 0, W, H); bctx.globalCompositeOperation = 'source-over'; ctx.drawImage(blurC, 0, 0);
  // титры: игрушечные плашки
  const cap = (txt, y, k, size = 100, col = '#1d3557', bg = '#ffffff') => { if (k <= 0) return; ctx.save(); ctx.globalAlpha = k; ctx.font = `800 ${size}px Rubik`; while (ctx.measureText(txt).width > W - 300) { size -= 4; ctx.font = `800 ${size}px Rubik`; }
    const lines = []; ctx.textAlign = 'center'; const tw = Math.min(W - 220, ctx.measureText(txt).width + 70);
    ctx.translate(W / 2 - 50, y); ctx.rotate(-0.025); ctx.scale(0.7 + 0.3 * eo(k), 0.7 + 0.3 * eo(k));
    ctx.fillStyle = 'rgba(0,0,0,.25)'; rr(ctx, -tw / 2 + 10, -size * 0.85 + 12, tw, size * 1.25, 34); ctx.fill();
    ctx.fillStyle = bg; rr(ctx, -tw / 2, -size * 0.85, tw, size * 1.25, 34); ctx.fill(); ctx.fillStyle = col; ctx.fillText(txt, 0, size * 0.1); ctx.restore(); };
  cap('КУДА ПРОПАДАЮТ', 300, seg(t, 0.1, 0.4) * (1 - seg(t, 2.4, 2.7)));
  cap('НОСКИ?', 440, seg(t, 0.3, 0.6) * (1 - seg(t, 2.4, 2.7)), 130, '#ffffff', '#e63946');
  cap('— ГДЕ ВТОРОЙ НОСОК?!', 1360, seg(t, 2.3, 2.6) * (1 - seg(t, 4.0, 4.3)), 80);
  cap('ОН НЕ УБИРАЕТ.', 300, seg(t, 6.3, 6.6) * (1 - seg(t, 8.5, 9)));
  cap('ОН КОПИТ.', 450, seg(t, 6.8, 7.1) * (1 - seg(t, 8.5, 9)), 130, '#ffffff', '#e63946');
  const e = seg(t, 8.6, 9); if (e > 0) { ctx.fillStyle = `rgba(255,255,255,${e})`; ctx.fillRect(0, 0, W, H); }
}
