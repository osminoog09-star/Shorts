/* M1lash хаб студии — только чтение. Данные: hub.json (scripts/build_hub.py). */
(() => {
  'use strict';
  const $app = document.getElementById('app');
  let H = null;
  const st = { rubric: 'all', sort: 'date' };

  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => n == null || isNaN(n) ? '—' : Number(n).toLocaleString('ru-RU', { maximumFractionDigits: 1 });
  const pct = n => n == null || isNaN(n) ? '—' : fmt(n) + ' %';
  const dur = s => { if (s == null) return '—'; s = Math.round(s); const m = Math.floor(s / 60), r = s % 60; return m ? `${m}:${String(r).padStart(2, '0')}` : `0:${String(r).padStart(2, '0')}`; };
  const day = iso => iso ? new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' }) : '—';
  const dtm = iso => iso ? new Date(iso).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Tallinn' }) : '—';
  const thumb = id => `https://i.ytimg.com/vi/${encodeURIComponent(id)}/hqdefault.jpg`;
  const grade = (v, good, mid) => v == null ? '' : v >= good ? 'good' : v >= mid ? 'mid' : 'bad';
  const stayedPill = v => v == null ? '' : `<span class="pill ${grade(v, 60, 40)}" title="Продолжили смотреть">▶ ${fmt(v)}%</span>`;

  function md(src) {
    const lines = String(src || '').replace(/\r/g, '').split('\n');
    let out = '', list = null, para = [], tbl = [];
    const inline = t => esc(t)
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    const flushP = () => { if (para.length) { out += `<p>${inline(para.join(' '))}</p>`; para = []; } };
    const flushL = () => { if (list) { out += `</${list}>`; list = null; } };
    const flushT = () => {
      if (!tbl.length) return;
      const rows = tbl.filter(r => !/^\|?\s*:?-{2,}/.test(r)).map(r => r.replace(/^\||\|$/g, '').split('|').map(c => c.trim()));
      out += '<div class="tablewrap"><table>' + rows.map((r, i) => '<tr>' + r.map(c => i ? `<td>${inline(c)}</td>` : `<th>${inline(c)}</th>`).join('') + '</tr>').join('') + '</table></div>';
      tbl = [];
    };
    for (const raw of lines) {
      const l = raw.trimEnd();
      if (/^\s*\|/.test(l)) { flushP(); flushL(); tbl.push(l.trim()); continue; } else flushT();
      let m;
      if ((m = l.match(/^(#{1,3})\s+(.*)/))) { flushP(); flushL(); out += `<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`; continue; }
      if ((m = l.match(/^\s*[-*]\s+(.*)/))) { flushP(); if (list !== 'ul') { flushL(); out += '<ul>'; list = 'ul'; } out += `<li>${inline(m[1])}</li>`; continue; }
      if ((m = l.match(/^\s*\d+\.\s+(.*)/))) { flushP(); if (list !== 'ol') { flushL(); out += '<ol>'; list = 'ol'; } out += `<li>${inline(m[1])}</li>`; continue; }
      if (!l.trim()) { flushP(); flushL(); continue; }
      para.push(l.trim());
    }
    flushP(); flushL(); flushT();
    return out;
  }

  function barChart(series, h = 180) {
    if (!series.length) return '<div class="empty">Нет данных</div>';
    const W = 900, pad = 28, max = Math.max(...series.map(d => d.v), 1), bw = (W - pad * 2) / series.length;
    const bars = series.map((d, i) => {
      const bh = Math.max(1, (d.v / max) * (h - 40));
      return `<rect x="${pad + i * bw + 1}" y="${h - 20 - bh}" width="${Math.max(1, bw - 2)}" height="${bh}" rx="2" fill="url(#g)"><title>${esc(d.l)}: ${fmt(d.v)}</title></rect>`;
    }).join('');
    const step = Math.ceil(series.length / 8);
    const lbl = series.map((d, i) => i % step ? '' : `<text class="ax" x="${pad + i * bw + bw / 2}" y="${h - 4}" text-anchor="middle">${esc(d.l)}</text>`).join('');
    return `<div class="chart"><svg viewBox="0 0 ${W} ${h}" role="img"><defs><linearGradient id="g" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#4d7cff"/><stop offset="1" stop-color="#ff5fa8"/></linearGradient></defs>
      <text class="ax" x="${pad}" y="12">макс. ${fmt(max)}</text>${bars}${lbl}</svg></div>`;
  }

  const pub = () => H.videos.filter(v => v.privacy === 'public');

  function overview() {
    const c = H.channel, y = H.ypp, dv = H.daily_views || [];
    const last28 = dv.slice(-28).reduce((a, d) => a + (d.views || 0), 0);
    const shorts = pub().filter(v => v.kind === 'short');
    const withStay = shorts.filter(v => v.stayed_pct != null);
    const top = [...shorts].sort((a, b) => b.views - a.views).slice(0, 3);
    const flop = withStay.filter(v => v.views > 300).sort((a, b) => a.stayed_pct - b.stayed_pct).slice(0, 2);
    const subsP = Math.min(100, 100 * c.subscribers / y.need_subs), viewsP = Math.min(100, 100 * (y.shorts_views_90d || 0) / y.need_shorts_views_90d);
    const daysSubs = y.subs_per_day ? Math.round((y.need_subs - c.subscribers) / y.subs_per_day) : null;
    const todo = (H.analysis_md.split(/^## 5\.[^\n]*\n/m)[1] || '').split(/^## /m)[0];
    return `
    <h1>Обзор канала</h1>
    <div class="grid g4">
      <div class="card kpi"><div class="l">Подписчики</div><div class="v">${fmt(c.subscribers)}</div><div class="s">≈ ${fmt(y.subs_per_day)} в день</div></div>
      <div class="card kpi"><div class="l">Просмотры за последние дни</div><div class="v">${fmt(last28)}</div><div class="s">${dv.length ? day(dv[Math.max(0, dv.length - 28)].day) + ' — ' + day(dv[dv.length - 1].day) : ''}</div></div>
      <div class="card kpi"><div class="l">Роликов на канале</div><div class="v">${fmt(c.video_count)}</div><div class="s">просмотров на них: ${fmt(c.views_current_videos)}</div></div>
      <div class="card kpi"><div class="l">За всё время (Studio)</div><div class="v">${fmt(c.views_lifetime_studio)}</div><div class="s">включая убранные ролики</div></div>
    </div>

    <div class="sec"><h2>Монетизация</h2><span class="hint">для Shorts: 1000 подписчиков + 10 млн просмотров Shorts за 90 дней</span></div>
    <div class="grid g2">
      <div class="card"><div class="l">Подписчики: <b>${fmt(c.subscribers)}</b> из 1000</div><div class="bar"><i style="width:${subsP}%"></i></div>
        <div class="s empty">${daysSubs ? `при нынешнем темпе — ещё ~${fmt(daysSubs)} дней` : ''}</div></div>
      <div class="card"><div class="l">Просмотры Shorts за 90 дней: <b>${fmt(y.shorts_views_90d)}</b> из 10 млн</div><div class="bar"><i style="width:${viewsP}%"></i></div>
        <div class="s empty">сейчас ≈ ${fmt(y.shorts_views_per_day)} в день — нужен рост в десятки раз</div></div>
    </div>

    <div class="sec"><h2>Просмотры по дням</h2><span class="hint">YouTube Analytics, все ролики</span></div>
    <div class="card">${barChart(dv.map(d => ({ l: day(d.day), v: d.views })))}</div>

    <div class="sec"><h2>Рубрики</h2><span class="hint">опубликованные ролики; ▶ — продолжили смотреть</span></div>
    <div class="card pad0 tablewrap"><table>
      <tr><th>Рубрика</th><th class="n">Роликов</th><th class="n">Медиана просмотров</th><th class="n">Продолжили смотреть</th><th class="n">Досмотр</th><th class="n">Лайки</th></tr>
      ${H.rubrics.map(r => `<tr><td><b>${esc(r.name)}</b><div class="empty">${esc(r.about || '')}</div></td><td class="n">${r.count}</td><td class="n">${fmt(r.views_median)}</td><td class="n">${pct(r.stayed_median)}</td><td class="n">${pct(r.avg_view_pct_median)}</td><td class="n">${pct(r.like_rate_pct)}</td></tr>`).join('')}
    </table></div>

    <div class="grid g2" style="margin-top:16px">
      <div class="card"><h3>Лучшие ролики</h3>${top.map(v => `<div class="up"><span class="t">${fmt(v.views)} просм.</span><a href="#video/${v.id}">${esc(v.title)}</a></div>`).join('')}</div>
      <div class="card"><h3>Где теряем зрителей</h3>${flop.map(v => `<div class="up"><span class="t">${stayedPill(v.stayed_pct)}</span><a href="#video/${v.id}">${esc(v.title)}</a></div>`).join('') || '<div class="empty">нет данных</div>'}</div>
    </div>

    <div class="sec"><h2>Выходят скоро</h2><span class="hint">1 видео в день, 20:00 (Таллин)</span></div>
    <div class="card">${H.upcoming.length ? H.upcoming.map(u => `<div class="up"><span class="t">${dtm(u.publish_at)}</span><a href="#video/${u.id}">${esc(u.title || u.id)}</a><span class="pill pri" style="margin-left:auto">${esc((u.playlist || '').replace(/\s*\(.*\)/, ''))}</span></div>`).join('') : '<div class="empty">Ничего не запланировано</div>'}</div>

    <div class="sec"><h2>Главное о канале</h2></div>
    <div class="card"><ul class="facts">${(c.facts || []).map(f => `<li>${esc(f)}</li>`).join('')}</ul></div>

    ${todo ? `<div class="sec"><h2>Что делаем дальше</h2><a href="#analysis">полный анализ →</a></div><div class="card md">${md(todo)}</div>` : ''}`;
  }

  function videos() {
    const rubrics = ['all', ...new Set(H.videos.map(v => v.rubric))];
    let list = H.videos.filter(v => st.rubric === 'all' || v.rubric === st.rubric);
    const key = { date: v => -(Date.parse(v.publish_at || v.published_at) || 0), views: v => -v.views, stayed: v => -(v.stayed_pct ?? -1), avg: v => -(v.avg_pct ?? -1) }[st.sort];
    list = [...list].sort((a, b) => key(a) - key(b));
    return `<h1>Ролики</h1>
    <div class="chips">${rubrics.map(r => `<button class="chip ${st.rubric === r ? 'on' : ''}" data-rub="${esc(r)}">${r === 'all' ? 'Все' : esc(r)}</button>`).join('')}
      <select id="sort" aria-label="Сортировка"><option value="date">Сначала новые</option><option value="views">По просмотрам</option><option value="stayed">По «продолжили смотреть»</option><option value="avg">По досмотру</option></select></div>
    <div class="vgrid">${list.map(v => `
      <a class="vcard" href="#video/${v.id}">
        <div class="thumb" style="background-image:url('${thumb(v.id)}')"><span class="d">${dur(v.duration_s)}</span><span class="st">${v.privacy !== 'public' ? `<span class="pill pri">выйдет ${day(v.publish_at)}</span>` : stayedPill(v.stayed_pct)}</span></div>
        <div class="vbody"><div class="vt">${esc(v.title)}</div>
          <div class="vm"><span><b>${fmt(v.views)}</b> просм.</span><span>досмотр <b>${pct(v.avg_pct)}</b></span><span>${day(v.publish_at || v.published_at)}</span></div>
          <div class="empty">${esc(v.rubric)}</div></div>
      </a>`).join('')}</div>`;
  }

  function video(id) {
    const v = H.videos.find(x => x.id === id);
    if (!v) return `<a class="back" href="#videos">← все ролики</a><p>Ролик не найден.</p>`;
    const s = v.studio || {}, p = v.production, a = v.an || {};
    const tr = Object.entries(v.traffic || {}).sort((x, y) => y[1] - x[1]);
    const trTotal = tr.reduce((t, [, n]) => t + n, 0) || 1;
    const trName = { SHORTS: 'Лента Shorts', YT_SEARCH: 'Поиск YouTube', YT_OTHER_PAGE: 'Другие страницы', YT_CHANNEL: 'Страница канала', EXT_URL: 'Внешние сайты', SUBSCRIBER: 'Подписки', NOTIFICATION: 'Уведомления', SHORTS_CONTENT_LINKS: 'Ссылки из Shorts', SOUND_PAGE: 'Страница звука', NO_LINK_OTHER: 'Прямые/другие', RELATED_VIDEO: 'Рекомендации', PLAYLIST: 'Плейлисты' };
    const isPub = v.privacy === 'public';
    const ret = [['3 с', s.ret_3s], ['середина', s.ret_mid], ['конец', s.ret_end]].filter(x => x[1] != null);
    const rmax = Math.max(100, ...ret.map(x => x[1]));
    return `<a class="back" href="#videos">← все ролики</a>
    <h1>${esc(v.title)}</h1>
    <div class="chips" style="margin-top:-6px"><span class="pill pri">${esc(v.rubric)}</span>${isPub ? '<span class="pill good">опубликован</span>' : `<span class="pill mid">выйдет ${dtm(v.publish_at)}</span>`}<span class="pill">${dur(v.duration_s)}</span>
      <a class="pill" href="https://youtu.be/${esc(v.id)}" target="_blank" rel="noopener">открыть на YouTube ↗</a></div>
    ${v.note ? `<div class="note">${esc(v.note)}</div>` : ''}
    <div class="split">
      <div>${isPub ? `<iframe class="player ${v.kind === 'long' ? 'wide' : ''}" src="https://www.youtube-nocookie.com/embed/${esc(v.id)}" loading="lazy" allowfullscreen title="видео"></iframe>` : `<div class="thumb card pad0" style="aspect-ratio:9/16;background-image:url('${thumb(v.id)}')"></div><p class="empty">Ролик ещё не вышел — плеер появится после публикации.</p>`}</div>
      <div class="grid">
        <div class="grid g4">
          <div class="card kpi"><div class="l">Просмотры</div><div class="v">${fmt(v.views)}</div><div class="s">заинтересованные: ${fmt(a.engaged_views)}</div></div>
          <div class="card kpi"><div class="l">Продолжили смотреть</div><div class="v">${pct(s.stayed_pct)}</div><div class="s">${s.stayed_pct == null ? 'нет снимка Studio' : s.stayed_pct >= 60 ? 'хорошо' : s.stayed_pct >= 40 ? 'средне' : 'слабый первый кадр'}</div></div>
          <div class="card kpi"><div class="l">Досмотр</div><div class="v">${pct(v.avg_pct)}</div><div class="s">в среднем ${dur(a.avg_view_s)} из ${dur(v.duration_s)}</div></div>
          <div class="card kpi"><div class="l">Лайки · коммент. · подписки</div><div class="v">${fmt(v.likes)} · ${fmt(v.comments)} · ${fmt(a.subs)}</div><div class="s">репостов: ${fmt(a.shares)}</div></div>
        </div>
        <div class="grid g2">
          <div class="card"><h3>Удержание</h3>${ret.length ? `<div class="ret">${ret.map(([l, val]) => `<div><i style="height:${Math.max(4, 80 * val / rmax)}px"></i>${fmt(val)}%<br>${l}</div>`).join('')}</div><div class="empty">больше 100 % — ролик пересматривают</div>` : '<div class="empty">Кривой пока нет (мало данных или нет снимка Studio).</div>'}
            ${s.impressions != null ? `<p class="empty">Показы значка: ${fmt(s.impressions)} · CTR ${pct(s.ctr_pct)}</p>` : ''}</div>
          <div class="card src"><h3>Откуда пришли</h3>${tr.length ? tr.map(([k, n]) => `<div><span>${esc(trName[k] || k)}</span><div class="bar"><i style="width:${100 * n / trTotal}%"></i></div><span class="n">${fmt(n)}</span></div>`).join('') : '<div class="empty">нет данных</div>'}
            <div class="empty">окно API: ${esc((a.window || []).join(' — '))}</div></div>
        </div>
      </div>
    </div>
    ${p ? production(p) : `<div class="sec"><h2>Как сделан</h2></div><div class="card md">${md(rubricTech(v.rubric))}</div>`}
    ${v.description ? `<div class="sec"><h2>Описание на YouTube</h2></div><div class="card" style="white-space:pre-wrap">${esc(v.description)}</div>` : ''}
    ${v.tags && v.tags.length ? `<div class="sec"><h2>Теги</h2></div><div class="tags">${v.tags.map(t => `<span>${esc(t)}</span>`).join('')}</div>` : ''}`;
  }

  function rubricTech(r) {
    if (/Игр/.test(r)) return 'Запись игры в **OBS** (Денис с друзьями) → поиск смешных и громких моментов (Whisper, OCR ленты убийств) → монтаж **FFmpeg**: вертикаль 9:16, субтитры, музыка NCS с атрибуцией → заливка через GitHub Actions (`youtube-direct.yml`). Подробно — во вкладке «Как делаем».';
    return 'Подробности производства для этого ролика не записаны. Общая схема — во вкладке «Как делаем».';
  }

  function production(p) {
    const kv = [
      ['Проект', `<code>2d-video/projects/${esc(p.project)}</code>`],
      ['Стиль', esc(p.style)],
      ['Длина', p.duration_s ? `${fmt(p.duration_s)} с, ${esc(p.fps || '')} к/с, ${esc(p.aspect || '9:16')}` : '—'],
      ['Кадров (планов)', p.shots ? `${p.shots}, в среднем ${fmt(p.avg_shot_s)} с на план` : '—'],
      ['Локации', esc((p.sets || []).join(', ') || '—')],
      ['Звуковые эффекты', p.sfx_cues != null ? `${p.sfx_cues} шт.` : '—'],
      ['Музыка', p.music ? 'да (своя/лицензия)' : 'нет'],
      ['Голос', esc(p.voice || 'голос Дениса (Qwen3-TTS)')],
      ['Плейлист', esc(p.playlist || '—')],
      ['Обложка', esc(p.thumbnail || '—')],
    ];
    const fs = p.first_shot || {};
    return `<div class="sec"><h2>Как сделан</h2><span class="hint">движок 2d-video, всё нарисовано кодом</span></div>
    <div class="grid g2">
      <div class="card"><dl class="kv">${kv.map(([k, val]) => `<dt>${k}</dt><dd>${val}</dd>`).join('')}</dl></div>
      <div class="card">
        ${p.logline ? `<h3>Идея</h3><p>${esc(p.logline)}</p>` : ''}
        ${p.why ? `<h3>Почему эта тема</h3><p class="empty">${esc(p.why)}</p>` : ''}
        ${fs.scene || fs.line ? `<h3>Первый кадр (0–${fmt(fs.end)} с)</h3><p>${esc(fs.line || '')}${fs.scene ? `<br><span class="empty">${esc(fs.scene)}</span>` : ''}</p>` : ''}
        ${p.hook_rules ? `<h3>Правила хука</h3><p class="empty">${esc(p.hook_rules)}</p>` : ''}
      </div>
    </div>
    ${p.script && p.script.length ? `<div class="sec"><h2>Текст (голос Дениса)</h2></div><div class="card script">${p.script.map(s => `<div><span>${fmt(s.t)} с</span>${esc(s.text)}</div>`).join('')}</div>` : ''}`;
  }

  function analysis() {
    const L = H.learnings || {};
    return `<div class="md">${md(H.analysis_md || '_Анализа пока нет_')}</div>
    <div class="sec"><h2>База знаний: что работает</h2><span class="hint">reports/learnings.md</span></div>
    <div class="card md lessons">${md(L.works)}</div>
    <div class="sec"><h2>Что не работает</h2></div><div class="card md lessons">${md(L.fails)}</div>
    ${L.hypotheses ? `<div class="sec"><h2>Гипотезы на проверку</h2></div><div class="card md lessons">${md(L.hypotheses)}</div>` : ''}`;
  }

  const pageMd = (txt, extra = '') => `<div class="md">${md(txt)}</div>${extra}`;

  function render() {
    if (!H) return;
    const h = location.hash.slice(1) || 'overview';
    const [r, arg] = h.split('/');
    document.querySelectorAll('#nav a').forEach(a => a.classList.toggle('on', a.dataset.r === (r === 'video' ? 'videos' : r)));
    let html;
    switch (r) {
      case 'videos': html = videos(); break;
      case 'video': html = video(decodeURIComponent(arg || '')); break;
      case 'analysis': html = analysis(); break;
      case 'tech': html = pageMd(H.tech_md, `<div class="sec"></div>${pageMd(H.rules_md)}`); break;
      case 'guide': html = pageMd(H.guide_md); break;
      default: html = overview();
    }
    $app.innerHTML = html;
    const sel = document.getElementById('sort');
    if (sel) { sel.value = st.sort; sel.onchange = () => { st.sort = sel.value; render(); }; }
    document.querySelectorAll('[data-rub]').forEach(b => b.onclick = () => { st.rubric = b.dataset.rub; render(); });
    if (r !== 'videos') window.scrollTo(0, 0);
  }

  window.addEventListener('hashchange', render);
  fetch('hub.json?t=' + Date.now()).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => {
    H = d;
    document.getElementById('upd').textContent = `обновлено ${dtm(d.generated_at)} · Studio-снимок ${d.studio_snapshot || '—'}`;
    render();
  }).catch(e => { $app.innerHTML = `<div class="loading">Не удалось загрузить данные (${esc(e.message)}).</div>`; });
})();
