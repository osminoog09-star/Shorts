---
name: high-ctr-youtube-thumbnail-designer
description: Design and generate compelling YouTube thumbnails from a video topic, title, script, or reference. Optimize for qualified clicks, clarity, curiosity, and viewer satisfaction.
---
# YouTube High-CTR Thumbnail Designer

## Objective
Create a finished thumbnail that earns attention while accurately representing the video. Never guarantee CTR or invent performance data.

## Input
A single video topic is sufficient. Use any supplied title, script, audience, screenshots, brand assets, and constraints. Default to long-form 16:9 (1280x720) unless Shorts is specified. Infer the audience language from the brief; keep thumbnail copy in that language. Ask only when a missing detail prevents truthful execution.

## Workflow
1. **Define the viewer promise:** "The viewer clicks to discover or see ___." Identify the real payoff, stakes, audience familiarity, and likely traffic surface. Do not invent results, revenue, numbers, or claims.
2. Read `references/patterns.md` and `references/emotions.md`. Develop **three psychologically distinct concepts**, not merely palette variations. For each specify hook, focal subject, composition, copy, color, and evidence of the promise.
3. Score each concept 1–5 on promise match, glance clarity, curiosity, mobile readability, visual hierarchy, novelty, audience fit, and trust. Reject misleading concepts regardless of score. Select the strongest overall; scores are design heuristics, not predicted CTR.
4. Build the production brief using `references/prompt-templates.md`. Use a dominant focal mass, clear silhouettes, deliberate negative space, and strong foreground/background separation. Prefer a restrained palette with a purposeful accent. Use text only when it adds meaning beyond the title; usually 0–4 words, not a hard limit. Avoid gratuitous arrows, logos, effects, and shocked faces.
5. Preserve supplied assets, character identity, exact spelling, and requested edit boundaries. Do not replace screenshots with invented analytics or introduce unwanted people. When editing, change only requested regions unless authorized otherwise.
6. Generate the winning thumbnail using the available image tool. Do not stop at a prompt when generation is available and requested. If no image tool is available, provide a production-ready prompt, negative constraints, and exact overlay instructions; explicitly state that no image was rendered.
7. Inspect the result at full size and simulated mobile size (~160–320 px wide). Check spelling, duplicated elements, malformed anatomy, artifacts, cropping, contrast, and legibility. Keep essential content away from the lower-right duration overlay. Revise defects when tools permit; never claim inspection or repair that did not occur.
8. Deliver the image. If the user requests concepts or testing variants, deliver those instead or in addition. Keep commentary concise.

## Testing
Use `references/evidence.md`. Compare genuinely distinct concepts through YouTube testing where available. Evaluate CTR alongside impressions, traffic source, watch time and retention. A design score is not a performance forecast.

## M1lash notes
- Copy in Russian; no country flags (AGENTS §1). Kino-Shorts: never the film title or year on the image (AGENTS §8).
- Cartoons: use frames and characters from the actual video (same hero in the red-orange hoodie), not an invented look.
- Before a long-form cover: look at 5–10 competitor thumbnails, make our own, not a copy (`skills/m1lash-studio/references/longform-growth-rules.md`).
- Free tools first: render a frame from our own scene code; Pillow/ffmpeg only for text overlay and mobile preview. Paid generation only with Denis's OK.
- Mobile check: `ffmpeg -i thumb.png -vf scale=246:-1 thumb_mobile.png`, then actually look at it.
- Note: the original `references/*` files were not supplied with this skill; the ones here were written for M1lash on 01.12.2026.
