// Usage: node render.mjs <url> <outDir> [stills t1,t2,...] | frames
// Frames: steps the page clock at 30 fps and saves JPEGs (canvas.toDataURL).
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const [url, out, mode = 'frames', list = ''] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const p = await b.newPage({ viewport: { width: 540, height: 960 } });
p.on('console', (m) => { if (m.type() === 'error') console.error('PAGE', m.text()); });
p.on('pageerror', (e) => console.error('PAGEERR', e.message));
await p.goto(url); await p.waitForFunction(() => window.READY === true, null, { timeout: 20000 });
const save = async (t, name) => { const d = await p.evaluate((t) => window.grab(t, 0.92), t); fs.writeFileSync(`${out}/${name}.jpg`, Buffer.from(d.split(',')[1], 'base64')); };
if (mode === 'stills') { for (const t of list.split(',').map(Number)) await save(t, `t_${t.toFixed(2)}`); }
else { const dur = await p.evaluate(() => window.DUR); const n = Math.round(dur * 30); for (let i = 0; i < n; i++) await save(i / 30, String(i).padStart(5, '0')); console.log('frames', n); }
await b.close();
