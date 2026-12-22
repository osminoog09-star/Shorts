# «Мотор изнутри» — Short 9:16, 3D CAD + трассировка пути, голос Дениса

По прямой просьбе Дениса 22.12.2026: ролик про мотор на 3D CAD, его голос (`denis-qwen3tts-reference-v1`), живая подача и реалистичная картинка. YouTube и сетку не трогать без его команды.

- `cad/` — модель двигателя (Partdown, 3D Builds): рядная четвёрка DOHC 16V, 26 деталей. `m.bin.gz` + `m.json` — сетки деталей и разрезов.
- `web/main.js` — анимация (кинематика, камера, надписи). `shot.mjs all N` выгружает точное состояние кадров в `state.json.gz`, `shot.mjs ov A B` — прозрачные надписи.
- `render.py` — Blender Cycles (`bpy`), CPU; чанки `chunks.json` считает `.github/workflows/cycles-render.yml` (общий, с параметрами), немые куски — ветки `render/<job>/<n>`.
- `timeline.py` — раскладка по реальным таймкодам слов из `qa/motor_3d_v3_timing`; `audio.py` — свой звук (мотор, SFX, бит), музыка ≤ 10 % RMS голоса; `post.py` — цвет, свечение, зерно, надписи.
- Сведение голоса: `jobs/mux/motor_3d_v3.json` → «Mux voice» в `denis-voice-tts.yml` → приватный Drive.

`node_modules` не хранятся: three.js взять из npm (`three.module.js`, `three.core.js` в `web/`), шрифт Montserrat — `web/mont.ttf`.
