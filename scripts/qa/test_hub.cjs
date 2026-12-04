// Проверка хаба студии: hub.json корректен и каждая страница hub.js рендерится без ошибок.
// Запуск: node scripts/qa/test_hub.cjs (после python3 scripts/build_hub.py)
'use strict';
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const hub = JSON.parse(fs.readFileSync('site/studio/hub.json', 'utf8'));
for (const k of ['generated_at', 'channel', 'videos', 'rubrics', 'upcoming', 'tech_md', 'guide_md'])
  assert.ok(k in hub, 'hub.json: нет поля ' + k);
assert.ok(hub.videos.length > 0, 'hub.json: нет роликов');
for (const v of hub.videos) assert.ok(v.id && v.title, 'ролик без id/title');

const html = fs.readFileSync('site/studio/index.html', 'utf8');
for (const bad of ['agents.js', 'scheduling.js', 'drive_connect.js', 'Заливаем', 'Одобрить'])
  assert.ok(!html.includes(bad), 'index.html содержит управление: ' + bad);

const els = {};
const mkEl = id => (els[id] = els[id] || { id, innerHTML: '', textContent: '', value: '', classList: { toggle() {} }, dataset: {} });
const loc = { hash: '' };
let hashHandler = null, resolveDone;
const done = new Promise(r => (resolveDone = r));
const ctx = {
  console, Date, Math, JSON, Number, String, Object, Array, Set, Promise, encodeURIComponent, decodeURIComponent, isNaN, Error,
  location: loc,
  window: { addEventListener: (e, f) => { if (e === 'hashchange') hashHandler = f; }, scrollTo() {} },
  document: { getElementById: id => mkEl(id), querySelectorAll: () => [] },
  fetch: () => Promise.resolve({ ok: true, json: () => Promise.resolve(hub) }).then(r => { setTimeout(resolveDone, 0); return r; }),
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('site/studio/hub.js', 'utf8'), ctx);

done.then(() => setTimeout(() => {
  const routes = ['overview', 'videos', 'analysis', 'tech', 'guide', ...hub.videos.map(v => 'video/' + v.id)];
  for (const r of routes) {
    loc.hash = '#' + r;
    hashHandler();
    const out = els.app.innerHTML;
    assert.ok(out.length > 200, 'пустая страница: ' + r);
    assert.ok(!/undefined|NaN/.test(out.replace(/<[^>]+>/g, '')), 'undefined/NaN на странице ' + r);
  }
  console.log(`hub OK: ${hub.videos.length} роликов, ${routes.length} страниц отрендерено`);
}, 10));
