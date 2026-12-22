// node render.mjs <style> <out.mp4> [stillsDir] — покадровый рендер 30 fps через Playwright + ffmpeg.
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { spawn } from 'child_process';
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const dir = path.dirname(fileURLToPath(import.meta.url));
const [style, out, stills] = process.argv.slice(2);
const FPS = 30, T = 9;
const browser = await chromium.launch({ args: ['--allow-file-access-from-files', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', e => console.error('PAGEERR', e.message)); page.on('console', m => { if (m.type() === 'error') console.error('CONSOLE', m.text()); });
await page.goto('file://' + dir + '/index.html?s=' + style);
await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
if (stills) { fs.mkdirSync(stills, { recursive: true });
  for (const t of [0.4, 1.3, 2.8, 4.0, 5.2, 6.4, 7.0, 8.0]) { const d = await page.evaluate(t => window.renderFrame(t), t);
    fs.writeFileSync(path.join(stills, `${style}_${t.toFixed(1)}.jpg`), Buffer.from(d.split(',')[1], 'base64')); }
  await browser.close(); process.exit(0); }
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
for (let i = 0; i < FPS * T; i++) { const d = await page.evaluate(t => window.renderFrame(t), i / FPS);
  if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r)); }
ff.stdin.end(); await new Promise(r => ff.on('close', r)); await browser.close(); console.log('ok', out);
