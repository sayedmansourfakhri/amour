// AMOUR web front end: plain JavaScript + Chart.js, talking to server.py.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const host = url => { try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return url; } };

const ICONS = {
  spark: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6.3 6.3l2.8 2.8M14.9 14.9l2.8 2.8M6.3 17.7l2.8-2.8M14.9 9.1l2.8-2.8"/>',
  book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5M8 7h7"/>',
  chat: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
  chart: '<path d="M4 19h16M7 15l3-4 3 2 4-6"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  moon: '<path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  team: '<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0M16 4a3 3 0 0 1 0 6M21 20a6 6 0 0 0-4-5.6"/>',
  tool: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.5-.5-.5-2.5z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  shield: '<path d="M12 3 4 6v6c0 5 3.4 8.4 8 9 4.6-.6 8-4 8-9V6z"/>',
  pen: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  check: '<path d="m5 12 5 5 9-10"/>',
  save: '<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v5h7M8 21v-7h8v7"/>',
  plan: '<path d="M9 4h10v16H5V8z"/><path d="M9 4v4H5M9 12h6M9 16h4"/>',
  critic: '<circle cx="12" cy="12" r="9"/><path d="M9 10h.01M15 10h.01M8.5 15a4 4 0 0 0 7 0"/>',
  doc: '<path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6"/>',
  down: '<path d="M12 4v12M6 10l6 6 6-6M5 20h14"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  back: '<path d="M19 12H5M11 18l-6-6 6-6"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
};
const icon = (n, size = 18) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${ICONS[n] || ''}</svg>`;
const paintIcons = (root = document) => $$('i[data-icon]', root).forEach(i => { i.innerHTML = icon(i.dataset.icon); });

const state = { overview: null, mode: 'single', lang: 'en', goal: '', plan: null, result: null, charts: [], chat: [] };
const MODES = [
  { key: 'single', icon: 'bolt', name: 'Single agent', text: 'Plans a few searches and writes a cited report. Fastest.', cost: '≈ 3 Gemini calls' },
  { key: 'team', icon: 'team', name: 'Agent team', text: 'A Supervisor picks specialists who research in parallel; a Critic polishes.', cost: '≈ 5 Gemini calls' },
  { key: 'tools', icon: 'tool', name: 'Tool agent', text: 'The AI chooses its own tools step by step. You watch every move.', cost: '≤ 6 Gemini calls' },
];
const STAGES = [['plan', 'Plan', 'plan'], ['search', 'Search', 'search'], ['check', 'Check', 'shield'], ['write', 'Write', 'pen'], ['critic', 'Critic', 'critic'], ['save', 'Save', 'save'], ['factcheck', 'Fact-check', 'check']];
const AVATAR = { market: ['MA', '#6C4CF1'], suppliers: ['SS', '#12A594'], pricing: ['PA', '#E39A1C'], content: ['CS', '#E0487A'] };

// ---------- helpers ----------
function toast(msg, err = false) {
  const t = $('#toast'); t.textContent = msg; t.className = 'show' + (err ? ' err' : '');
  clearTimeout(t._h); t._h = setTimeout(() => t.className = '', 4200);
}
async function api(path, body) {
  const res = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) { location.href = '/login'; throw new Error('Please sign in again.'); }
  if (!res.ok || data.error) throw new Error(data.error || 'The AMOUR server is not responding. Is run_web.bat still open?');
  return data;
}
const cssVar = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function killCharts() { state.charts.forEach(c => c.destroy()); state.charts = []; }
function setHead(eyebrow, title, right = '') { $('#eyebrow').textContent = eyebrow; $('#title').textContent = title; $('#topbar-right').innerHTML = right; }

// Small Markdown renderer: headings, bold/italic, lists, links and [n] citations.
function md(text, sources = []) {
  const inline = s => esc(s)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g, '$1<em>$2</em>')
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (_, g) => g.split(',').map(n => n.trim()).map(n => {
      const s = sources[n - 1]; return `<a class="cite" data-n="${n}"${s ? ` data-tip="${esc(s.title)} · ${esc(host(s.url))}"` : ''}>${n}</a>`;
    }).join(''))
    .replace(/\[(E\d+)\]/g, '<span class="cite">$1</span>');
  const out = []; let list = null;
  const close = () => { if (list) { out.push(`</${list}>`); list = null; } };
  for (const raw of text.split('\n')) {
    const line = raw.trim();
    if (!line) { close(); continue; }
    if (/^([-*_])\1{2,}$/.test(line)) { close(); out.push('<hr>'); continue; }
    let m;
    if ((m = line.match(/^(#{1,4})\s+(.*)$/))) { close(); const l = Math.min(m[1].length + 1, 4); out.push(`<h${l}>${inline(m[2].replace(/\*\*/g, ''))}</h${l}>`); }
    else if ((m = line.match(/^[*\-•]\s+(.*)$/))) { if (list !== 'ul') { close(); out.push('<ul>'); list = 'ul'; } out.push(`<li>${inline(m[1])}</li>`); }
    else if ((m = line.match(/^\d+[.)]\s+(.*)$/))) { if (list !== 'ol') { close(); out.push('<ol>'); list = 'ol'; } out.push(`<li>${inline(m[1])}</li>`); }
    else { close(); out.push(`<p>${inline(line)}</p>`); }
  }
  close(); return out.join('');
}
const body = report => (report || '').split('Sources:')[0];

// ---------- router ----------
const PAGES = { research: renderResearch, library: renderLibrary, ask: renderAsk, prices: renderPrices, watch: renderWatch };
async function go() {
  const [page, arg] = (location.hash.slice(1) || 'research').split('/');
  $$('#nav a').forEach(a => a.classList.toggle('active', a.dataset.page === page));
  killCharts();
  await (PAGES[page] || renderResearch)(arg);
  paintIcons($('#page'));
  window.scrollTo(0, 0);
}
async function loadOverview() {
  try { state.overview = await api('/api/overview'); } catch (e) { toast(e.message, true); state.overview = { research: [], watches: [], changes: [], price_topics: [], demos: [] }; }
  $('#count-research').textContent = state.overview.research.length || '';
  const due = state.overview.watches.filter(w => w.due).length;
  const c = $('#count-due'); c.textContent = due || ''; c.classList.toggle('hot', due > 0);
}

// ---------- Research ----------
async function renderResearch() {
  if (state.result) return showResult(state.result);
  if (state.plan) return showPlan();
  setHead('Workspace', 'Research');
  const o = state.overview;
  $('#page').innerHTML = `
  <div class="composer-wrap fade">
    <div>
      <div class="composer">
        <span class="badge" style="background:rgba(255,255,255,.14);color:#fff">${icon('spark', 14)} Autonomous multi-agent research</span>
        <h2 style="margin-top:14px">What should your agents investigate?</h2>
        <p class="lead">AMOUR plans the searches, checks every source, writes a cited report, reviews its own work and remembers what it learned.</p>
        <div class="ask-box">
          <textarea id="goal" rows="2" placeholder="e.g. wholesale suppliers for phone cases in Pakistan">${esc(state.goal)}</textarea>
          <button class="btn primary big" id="plan-btn">${icon('arrow')} Make a plan</button>
        </div>
        <div class="demos">${o.demos.map(d => `<button class="chip" data-demo="${esc(d)}">${esc(d.length > 62 ? d.slice(0, 60) + '…' : d)}</button>`).join('')}</div>
      </div>
      <div class="modes">${MODES.map(m => `
        <button class="mode${state.mode === m.key ? ' on' : ''}" data-mode="${m.key}">
          <div class="ic">${icon(m.icon, 20)}</div><b>${m.name}</b><span>${m.text}</span><div class="cost">${m.cost}</div>
        </button>`).join('')}</div>
      <div class="options-row">
        <div class="row"><span class="label" style="margin:0">Report language</span>
          <div class="seg" id="lang"><button data-l="en" class="${state.lang === 'en' ? 'on' : ''}">English</button><button data-l="ur" class="${state.lang === 'ur' ? 'on' : ''}">اردو Urdu</button></div></div>
        <span class="muted small">You approve the plan before any searches run.</span>
      </div>
    </div>
    <div class="side-stats">
      <div class="card stat"><div class="ic">${icon('book', 20)}</div><div><b>${o.research.length}</b><span>reports in memory</span></div></div>
      <div class="card stat"><div class="ic">${icon('eye', 20)}</div><div><b>${o.watches.length}</b><span>topics watched weekly</span></div></div>
      <div class="card stat"><div class="ic">${icon('chart', 20)}</div><div><b>${o.price_topics.length}</b><span>topics with price history</span></div></div>
      <div class="card recent"><p class="label">Recent research</p>
        ${o.research.slice(0, 5).map(r => `<a href="#library/${r.id}">${esc(r.goal)}<small>${esc(r.when)}</small></a>`).join('') || '<p class="muted small">Nothing yet. Your first report will appear here.</p>'}
      </div>
    </div>
  </div>`;
  const goal = $('#goal');
  goal.addEventListener('input', () => state.goal = goal.value);
  goal.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); makePlan(); } });
  $$('[data-demo]').forEach(b => b.onclick = () => { goal.value = state.goal = b.dataset.demo; goal.focus(); });
  $$('[data-mode]').forEach(b => b.onclick = () => { state.mode = b.dataset.mode; $$('[data-mode]').forEach(x => x.classList.toggle('on', x === b)); });
  $$('#lang button').forEach(b => b.onclick = () => { state.lang = b.dataset.l; $$('#lang button').forEach(x => x.classList.toggle('on', x === b)); });
  $('#plan-btn').onclick = makePlan;
}

async function makePlan() {
  const goal = state.goal.trim();
  if (!goal) return toast('Type what you want to research first.', true);
  const btn = $('#plan-btn'); btn.disabled = true;
  btn.innerHTML = `<span class="spin"></span> ${state.mode === 'team' ? 'Supervisor is choosing…' : 'Planning…'}`;
  try {
    state.plan = await api('/api/plan', { goal, mode: state.mode });
    state.plan.goal = goal; showPlan();
  } catch (e) { toast(e.message, true); btn.disabled = false; btn.innerHTML = `${icon('arrow')} Make a plan`; }
}

function showPlan() {
  const p = state.plan, pend = p.pending;
  setHead('Step 2 of 3 · Review', 'Approve the plan', `<button class="btn ghost" id="back">${icon('back')} Start over</button>`);
  let inner;
  if (pend.tools) {
    inner = `<h3>The Tool agent will decide its own steps</h3><p class="muted">It can use these tools, at most ${pend.max_steps} Gemini calls. You'll see every choice live.</p>
      <div class="tools">${pend.tools.map(t => `<span class="tool">${icon('tool', 14)} ${esc(t)}()</span>`).join('')}</div>`;
  } else if (pend.team) {
    inner = `<h3>The Supervisor picked this team</h3><p class="muted">Each specialist researches in parallel, then a Critic reviews the combined report.</p>
      <div class="team">${pend.team.map(m => { const [ini, col] = AVATAR[m.agent] || ['AG', '#6C4CF1'];
        return `<div class="agent-card"><div class="avatar" style="background:${col}">${ini}</div><b>${esc(m.name)}</b>${m.queries.map(q => `<div class="q">${esc(q)}</div>`).join('')}</div>`; }).join('')}</div>`;
  } else {
    inner = `<h3>AMOUR wants to run these searches</h3><p class="muted">Nothing is searched until you approve.</p>
      <div class="query-list">${pend.queries.map(q => `<div class="query">${icon('search', 16)} <span>${esc(q)}</span></div>`).join('')}</div>`;
  }
  $('#page').innerHTML = `<div class="fade" style="max-width:920px">
    <div class="card pad">
      <div class="plan-head"><div><span class="eyebrow">Research goal</span><h2>${esc(p.goal)}</h2></div>
        <span class="badge">${MODES.find(m => m.key === p.mode).name}</span></div>
      ${pend.memory_used ? `<div class="notice">${icon('book', 18)} <div>The plan builds on what AMOUR learned in your past research.</div></div>` : ''}
      ${p.related.length ? `<div class="notice">${icon('spark', 18)} <div>You researched something similar before:<br>${p.related.map(r => `<a class="chip" href="#library/${r.id}">${esc(r.goal)}</a>`).join('')}</div></div>` : ''}
      ${inner}
      <div class="actions"><button class="btn primary big" id="approve">${icon('check')} Approve and run</button><button class="btn big" id="cancel">Cancel</button></div>
    </div></div>`;
  $('#back').onclick = () => { state.plan = null; go(); };
  $('#cancel').onclick = () => { run('no'); };
  $('#approve').onclick = () => run('yes');
}

async function run(answer) {
  const p = state.plan;
  if (answer === 'no') { fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode: p.mode, thread: p.thread, answer: 'no' }) }); state.plan = null; toast('Plan cancelled. No searches were used.'); return go(); }
  setHead('Step 3 of 3 · Working', 'Agents at work');
  $('#page').innerHTML = `<div class="fade" style="max-width:1000px">
    <div class="card pad">
      <div class="plan-head"><div><span class="eyebrow">Researching</span><h2>${esc(p.goal)}</h2></div><div class="timer" id="timer">0.0s</div></div>
      <div class="pipeline">${STAGES.map(([k, n, ic], i) => `<div class="stage${i === 0 ? ' done' : ''}" data-stage="${k}"><div class="dot">${icon(ic, 18)}</div>${n}</div>`).join('')}</div>
      <div class="terminal" id="log"><div class="ln"><time>0.0s</time><span>Plan approved. Starting ${MODES.find(m => m.key === p.mode).name.toLowerCase()}…</span></div><div class="caret"></div></div>
    </div></div>`;
  const t0 = Date.now(); const timer = setInterval(() => { const el = $('#timer'); if (el) el.textContent = ((Date.now() - t0) / 1000).toFixed(1) + 's'; }, 100);
  const order = STAGES.map(s => s[0]);
  const mark = stage => { const idx = order.indexOf(stage); $$('.stage').forEach((el, i) => { el.classList.toggle('done', i < idx); el.classList.toggle('active', i === idx); }); };
  const log = (txt, secs, cls = '') => { const l = $('#log'); if (!l) return; l.querySelector('.caret')?.remove();
    l.insertAdjacentHTML('beforeend', `<div class="ln ${cls}"><time>${secs}s</time><span>${esc(txt)}</span></div><div class="caret"></div>`); l.scrollTop = l.scrollHeight; };
  mark('search');
  try {
    const res = await fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode: p.mode, thread: p.thread, answer, language: state.lang }) });
    const reader = res.body.getReader(); const dec = new TextDecoder(); let buf = '';
    for (;;) {
      const { value, done } = await reader.read(); if (done) break;
      buf += dec.decode(value, { stream: true });
      let nl; while ((nl = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, nl).trim(); buf = buf.slice(nl + 1); if (!line) continue;
        const ev = JSON.parse(line);
        if (ev.type === 'step') { mark(ev.stage); log(ev.label, ev.seconds); }
        else if (ev.type === 'error') throw new Error(ev.message);
        else if (ev.type === 'cancelled') { state.plan = null; toast('Research cancelled.'); clearInterval(timer); return go(); }
        else if (ev.type === 'result') {
          $$('.stage').forEach(el => { el.classList.add('done'); el.classList.remove('active'); });
          log(`Done. ${ev.sources.length} sources, fact-check ${ev.factcheck.confidence ?? 'n/a'}%`, ev.seconds, 'res');
          clearInterval(timer);
          ev.goal = p.goal; ev.mode = p.mode;
          await new Promise(r => setTimeout(r, 900));
          state.result = ev; state.plan = null; loadOverview(); return go();
        }
      }
    }
  } catch (e) { clearInterval(timer); log('Stopped: ' + e.message, ((Date.now() - t0) / 1000).toFixed(1)); toast(e.message, true);
    $('#log').insertAdjacentHTML('afterend', `<div class="actions"><button class="btn" id="again">${icon('back')} Back to research</button></div>`);
    $('#again').onclick = () => { state.plan = null; go(); }; }
}

// ---------- Result view (live results and saved reports share it) ----------
function showResult(r, saved = false) {
  const sources = r.sources || [], fc = r.factcheck, cited = new Set(r.cited || []);
  setHead(saved ? 'Library · saved report' : 'Report ready', saved ? 'Saved report' : 'Research report',
    saved ? `<a class="btn ghost" href="#library">${icon('back')} All reports</a>` : `<button class="btn" id="new">${icon('spark')} New research</button>`);
  const pct = fc?.confidence;
  const tabs = [['report', 'Report'], ['sources', `Sources · ${sources.length}`]];
  if (fc) tabs.push(['fact', 'Fact-check']);
  tabs.push(['insights', 'Insights']);
  if (r.trace) tabs.push(['process', 'How AMOUR worked']);
  $('#page').innerHTML = `<div class="fade">
    <div class="result-head"><div><span class="eyebrow">${esc(saved ? (r.when || 'Saved') : MODES.find(m => m.key === r.mode)?.name || '')}</span><h2>${esc(r.goal || 'Research report')}</h2></div></div>
    <div class="kpis">
      <div class="card kpi"><span>Sources</span><b>${sources.length}</b><small>passed quality checks</small></div>
      <div class="card kpi"><span>Cited</span><b>${cited.size}<small style="font-size:16px">/${sources.length}</small></b><small>sources used in text</small></div>
      <div class="card kpi"><span>Fact-check</span><b>${pct != null ? pct + '%' : '—'}</b><small>${esc(r.confidence_label || (fc ? '' : 'live runs only'))}</small>${fc ? `<div class="ring" style="--p:${pct ?? 0};--c:${pct >= 80 ? 'var(--teal)' : pct >= 50 ? 'var(--amber)' : 'var(--red)'}"></div>` : ''}</div>
      <div class="card kpi"><span>Agents</span><b>${r.team?.length || 1}</b><small>${r.team?.length ? r.team.map(t => esc(t.name)).join(', ') : 'single researcher'}</small></div>
      <div class="card kpi"><span>Time</span><b>${r.seconds != null ? r.seconds + 's' : '—'}</b><small>from approval to report</small></div>
    </div>
    <div class="tabs">${tabs.map(([k, n], i) => `<button data-tab="${k}" class="${i ? '' : 'on'}">${n}</button>`).join('')}</div>
    <div id="tab"></div></div>`;
  if ($('#new')) $('#new').onclick = () => { state.result = null; state.goal = ''; go(); };
  const open = k => { $$('.tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === k)); killChartsExcept(); TAB[k](); paintIcons($('#tab')); };
  const TAB = {
    report: () => {
      $('#tab').innerHTML = `<div class="report-layout">
        <article class="card article${r.urdu ? ' rtl' : ''}">${md(body(r.display || r.report), sources)}</article>
        <div class="side">
          <div class="card"><p class="label">Export</p>
            <button class="btn" data-exp="docx">${icon('doc')} Word document</button>
            <button class="btn" data-exp="pdf">${icon('down')} PDF${r.urdu ? ' (English)' : ''}</button>
            <button class="btn" data-exp="md">${icon('down')} Markdown</button></div>
          <div class="card"><p class="label">Keep it fresh</p><p class="small muted" style="margin:0">AMOUR re-runs this topic every 7 days and tells you what changed.</p>
            <button class="btn primary" id="watch-btn">${icon('eye')} Watch weekly</button></div>
          ${r.critic_notes?.length ? `<div class="card"><p class="label">What the Critic improved</p><ul class="notes">${r.critic_notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul></div>` : ''}
        </div></div>`;
      $$('.cite[data-n]').forEach(c => c.onclick = () => { open('sources'); const el = $(`#src-${c.dataset.n}`); if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('flash'); } });
      $$('[data-exp]').forEach(b => b.onclick = () => exportReport(b.dataset.exp, r));
      $('#watch-btn').onclick = async () => { try { await api('/api/watch', { goal: r.goal }); toast('Added to your watchlist. AMOUR will re-check it every 7 days.'); loadOverview(); } catch (e) { toast(e.message, true); } };
    },
    sources: () => {
      $('#tab').innerHTML = sources.length ? `<div class="sources">${sources.map((s, i) => `
        <div class="card src${cited.has(i + 1) ? '' : ' uncited'}" id="src-${i + 1}">
          <div class="top"><img src="https://www.google.com/s2/favicons?domain=${encodeURIComponent(host(s.url))}&sz=64" alt="" onerror="this.style.visibility='hidden'"><span class="site">${esc(host(s.url))}</span><span class="n">[${i + 1}]</span></div>
          <b>${esc(s.title)}</b>${s.content ? `<p>${esc(s.content.slice(0, 260))}</p>` : ''}
          <div class="row" style="margin-top:auto">${cited.has(i + 1) ? '<span class="badge teal">Cited</span>' : '<span class="badge">Not cited</span>'}<a href="${esc(s.url)}" target="_blank" rel="noopener" style="margin-left:auto">Open ↗</a></div>
        </div>`).join('')}</div>` : '<div class="card empty"><b>No sources listed</b>This saved report has no source list.</div>';
    },
    fact: () => {
      const ok = fc.claims.filter(c => c.supported).length, weak = fc.claims.filter(c => !c.supported && c.source).length, none = fc.claims.length - ok - weak;
      $('#tab').innerHTML = `<div class="fc-layout">
        <div class="card pad"><p class="label">Overall confidence</p><div class="chart-box" style="height:200px"><canvas id="fc-donut"></canvas></div>
          <div class="legend"><div><i style="background:${cssVar('--teal')}"></i>Supported<b>${ok}</b></div><div><i style="background:${cssVar('--amber')}"></i>Weak match<b>${weak}</b></div><div><i style="background:${cssVar('--line')}"></i>No source text<b>${none}</b></div></div>
          <p class="small muted" style="margin-bottom:0">Each cited sentence is compared with its source using a local meaning model. Numbers in a claim must also appear in the source.</p></div>
        <div>${fc.claims.map(c => { const cls = c.supported ? 'ok' : c.source ? 'weak' : 'none'; const col = c.supported ? '--teal' : c.source ? '--amber' : '--muted';
          return `<details class="claim"><summary><span class="st ${cls}">${c.supported ? '✓' : c.source ? '!' : '?'}</span><div class="txt">${esc(c.claim)}<div class="meter"><i style="width:${Math.round(c.score * 100)}%;background:${cssVar(col)}"></i></div></div><span class="score">${c.score.toFixed(2)}</span></summary>
            <div class="ev">${c.source ? `Closest text in source [${c.source}] · ${esc(host(sources[c.source - 1]?.url || ''))}<blockquote>${esc(c.evidence)}</blockquote>` : 'No source text was available to check this claim.'}</div></details>`; }).join('') || '<div class="card empty"><b>No cited claims</b></div>'}</div></div>`;
      donut($('#fc-donut'), fc, false);
    },
    insights: () => {
      $('#tab').innerHTML = `<div class="charts">
        <div class="card pad"><h3>Which websites the report relied on</h3><p class="muted small">Times each site is cited in the text.</p><div class="chart-box"><canvas id="c-sites"></canvas></div></div>
        <div class="card pad">${r.trace ? '<h3>Where the time went</h3><p class="muted small">Seconds spent between each step.</p><div class="chart-box"><canvas id="c-time"></canvas></div>' : '<h3>Citations per source</h3><p class="muted small">How often each numbered source is cited.</p><div class="chart-box"><canvas id="c-time"></canvas></div>'}</div></div>`;
      siteChart(r); r.trace ? timeChart(r.trace) : perSourceChart(r);
    },
    process: () => {
      $('#tab').innerHTML = `<div class="card pad" style="max-width:820px"><h3>Every step the agents took</h3><p class="muted small">Seconds since you clicked Approve.</p>
        <div class="timeline">${r.trace.map(t => `<div class="tl ${t.stage}"><b>${esc(t.label)}</b><time>${t.seconds}s</time></div>`).join('')}</div></div>`;
    },
  };
  $$('.tabs button').forEach(b => b.onclick = () => open(b.dataset.tab));
  open('report');
}
function killChartsExcept() { state.charts = state.charts.filter(c => { if (c.canvas.id === 'k-donut') return true; c.destroy(); return false; }); }

function exportReport(fmt, r) {
  const text = fmt === 'pdf' ? r.report : (r.display || r.report);
  if (fmt === 'md') return download(new Blob([text], { type: 'text/markdown' }), 'amour_report.md');
  fetch('/api/export/' + fmt, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ goal: r.goal, report: text, sources: r.sources }) })
    .then(res => { if (!res.ok) throw new Error('Export failed'); return res.blob(); })
    .then(b => download(b, 'amour_report.' + fmt)).catch(e => toast(e.message, true));
}
function download(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }

// ---------- charts ----------
function chartDefaults() {
  Chart.defaults.font.family = 'Inter, system-ui, sans-serif';
  Chart.defaults.color = cssVar('--muted');
  Chart.defaults.borderColor = cssVar('--line-2');
  Chart.defaults.plugins.tooltip.backgroundColor = '#17142A';
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.cornerRadius = 10;
}
function donut(canvas, fc, mini) {
  if (!canvas || !window.Chart) return;
  const ok = fc.claims.filter(c => c.supported).length, weak = fc.claims.filter(c => !c.supported && c.source).length;
  const center = { id: 'center', afterDraw(ch) { if (mini) return; const { ctx, chartArea: a } = ch; ctx.save(); ctx.textAlign = 'center'; ctx.fillStyle = cssVar('--ink');
    ctx.font = '700 30px Fraunces, Georgia'; ctx.fillText((fc.confidence ?? '—') + (fc.confidence != null ? '%' : ''), (a.left + a.right) / 2, (a.top + a.bottom) / 2 + 6);
    ctx.font = '600 11px Inter'; ctx.fillStyle = cssVar('--muted'); ctx.fillText('CONFIDENCE', (a.left + a.right) / 2, (a.top + a.bottom) / 2 + 26); ctx.restore(); } };
  state.charts.push(new Chart(canvas, { type: 'doughnut', plugins: [center],
    data: { labels: ['Supported', 'Weak match', 'No source text'], datasets: [{ data: [ok, weak, fc.claims.length - ok - weak], backgroundColor: [cssVar('--teal'), cssVar('--amber'), cssVar('--line')], borderWidth: 0, borderRadius: 4, spacing: 2 }] },
    options: { cutout: mini ? '68%' : '74%', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { enabled: !mini } } } }));
}
function citeCounts(report) {
  const counts = {}; for (const m of body(report).matchAll(/\[([\d,\s]+)\]/g)) m[1].split(',').map(n => +n.trim()).filter(Boolean).forEach(n => counts[n] = (counts[n] || 0) + 1);
  return counts;
}
function gradient(ctx, horizontal) {
  const { chartArea: a } = ctx.chart; if (!a) return cssVar('--violet');
  const g = horizontal ? ctx.chart.ctx.createLinearGradient(a.left, 0, a.right, 0) : ctx.chart.ctx.createLinearGradient(0, a.bottom, 0, a.top);
  g.addColorStop(0, '#B6A6FF'); g.addColorStop(1, '#6C4CF1'); return g;
}
function siteChart(r) {
  const per = {}; Object.entries(citeCounts(r.report)).forEach(([n, c]) => { const s = r.sources[n - 1]; if (s) per[host(s.url)] = (per[host(s.url)] || 0) + c; });
  const rows = Object.entries(per).sort((a, b) => b[1] - a[1]).slice(0, 8);
  state.charts.push(new Chart($('#c-sites'), { type: 'bar', data: { labels: rows.map(x => x[0]), datasets: [{ data: rows.map(x => x[1]), backgroundColor: c => gradient(c, true), borderRadius: 8, barThickness: 22 }] },
    options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { precision: 0 }, grid: { color: cssVar('--line-2') } }, y: { grid: { display: false } } } } }));
}
function perSourceChart(r) {
  const counts = citeCounts(r.report); const labels = r.sources.map((_, i) => `[${i + 1}]`);
  state.charts.push(new Chart($('#c-time'), { type: 'bar', data: { labels, datasets: [{ data: labels.map((_, i) => counts[i + 1] || 0), backgroundColor: c => gradient(c, false), borderRadius: 8 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { ticks: { precision: 0 } }, x: { grid: { display: false } } } } }));
}
function timeChart(trace) {
  const colors = { search: '#6C4CF1', check: '#E39A1C', write: '#12A594', critic: '#0E8A7C', save: '#8A869B', factcheck: '#E0487A' };
  const rows = trace.map((t, i) => ({ label: t.label.length > 34 ? t.label.slice(0, 32) + '…' : t.label, secs: +(t.seconds - (i ? trace[i - 1].seconds : 0)).toFixed(1), stage: t.stage }));
  state.charts.push(new Chart($('#c-time'), { type: 'bar', data: { labels: rows.map(r => r.label), datasets: [{ data: rows.map(r => r.secs), backgroundColor: rows.map(r => colors[r.stage] || '#6C4CF1'), borderRadius: 8, barThickness: 18 }] },
    options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => c.raw + 's' } } }, scales: { x: { title: { display: true, text: 'seconds' } }, y: { grid: { display: false } } } } }));
}

// ---------- Library ----------
async function renderLibrary(id) {
  if (id) {
    setHead('Library', 'Loading…');
    try { const r = await api('/api/report/' + id); r.when = state.overview.research.find(x => x.id == id)?.when; showResult(r, true); }
    catch (e) { toast(e.message, true); location.hash = 'library'; }
    return;
  }
  setHead('Memory', 'Library');
  const list = state.overview.research;
  $('#page').innerHTML = `<div class="fade"><div class="lib-tools"><input class="field" id="q" placeholder="Search your ${list.length} reports…" style="max-width:420px"><span class="muted small">Everything AMOUR has researched is saved here and in its smart memory.</span></div>
    <div class="lib-grid" id="lib"></div></div>`;
  const draw = q => { const rows = list.filter(r => r.goal.toLowerCase().includes(q.toLowerCase()));
    $('#lib').innerHTML = rows.map(r => `<div class="card lib-card" data-id="${r.id}"><div class="stripe"></div><b>${esc(r.goal || 'Untitled research')}</b><div class="meta"><span>${esc(r.when)}</span><span>#${r.id} →</span></div></div>`).join('')
      || '<div class="card empty" style="grid-column:1/-1"><b>No reports found</b>Run a research and it will be saved here.</div>';
    $$('.lib-card').forEach(c => c.onclick = () => location.hash = 'library/' + c.dataset.id); };
  draw(''); $('#q').oninput = e => draw(e.target.value);
}

// ---------- Ask (RAG chat) ----------
function renderAsk() {
  setHead('Retrieval-augmented chat', 'Ask your reports', '<span class="badge">1 Gemini call per question</span>');
  $('#page').innerHTML = `<div class="chat fade"><div class="msgs" id="msgs"></div>
    <form class="composer-bar" id="ask"><input id="question" placeholder="e.g. Which suppliers are in Lahore?" autocomplete="off"><button class="btn primary">${icon('arrow')} Ask</button></form></div>`;
  const draw = () => {
    $('#msgs').innerHTML = state.chat.length ? state.chat.map(m => m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>` :
      m.typing ? '<div class="msg bot typing"><span></span><span></span><span></span></div>' :
      `<div class="msg bot">${md(m.text)}${m.excerpts?.length ? `<div class="ex">${m.excerpts.map((e, i) => `<details><summary>[E${i + 1}] from “${esc(e.goal)}”</summary><p>${esc(e.text)}</p></details>`).join('')}</div>` : ''}</div>`).join('')
      : `<div class="empty"><b>Chat with everything AMOUR has learned</b>Answers come only from your saved reports, with excerpts you can check.
         <div class="suggest">${['Which suppliers are in Lahore?', 'What prices did you find for phone cases?', 'Summarise my Amazon research'].map(s => `<button class="chip" type="button" data-s="${esc(s)}">${esc(s)}</button>`).join('')}</div></div>`;
    $$('[data-s]').forEach(b => b.onclick = () => { $('#question').value = b.dataset.s; $('#ask').requestSubmit(); });
    $('#msgs').scrollTop = 1e9;
  };
  draw();
  $('#ask').onsubmit = async e => {
    e.preventDefault(); const q = $('#question').value.trim(); if (!q) return;
    $('#question').value = ''; state.chat.push({ role: 'user', text: q }, { role: 'bot', typing: true }); draw();
    try { const r = await api('/api/chat', { question: q }); state.chat[state.chat.length - 1] = { role: 'bot', text: r.answer, excerpts: r.excerpts }; }
    catch (err) { state.chat[state.chat.length - 1] = { role: 'bot', text: err.message }; }
    draw();
  };
  $('#question').focus();
}

// ---------- Prices ----------
async function renderPrices() {
  setHead('No Gemini calls', 'Price tracker');
  const topics = state.overview.price_topics;
  if (!topics.length) { $('#page').innerHTML = `<div class="card empty fade"><b>No prices yet</b>Research something with prices, e.g. “phone case wholesale prices in Pakistan”.</div>`; return; }
  state.priceTopic ??= topics[0]; state.currency ??= 'PKR';
  $('#page').innerHTML = `<div class="fade"><div class="price-tools"><select class="field" id="topic">${topics.map(t => `<option ${t === state.priceTopic ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select>
      <div class="seg" id="cur"><button data-c="PKR">PKR</button><button data-c="USD">USD</button></div></div>
    <div class="grid" style="grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)">
      <div class="card pad"><h3>Price range over time</h3><p class="muted small" id="pnote"></p><div class="chart-box" style="height:340px"><canvas id="c-price"></canvas></div></div>
      <div class="card pad"><h3>Prices in the latest report</h3><div style="max-height:380px;overflow:auto"><table class="data" id="ptable"></table></div></div></div></div>`;
  const load = async () => {
    $$('#cur button').forEach(b => b.classList.toggle('on', b.dataset.c === state.currency));
    killCharts();
    try {
      const d = await api(`/api/prices?goal=${encodeURIComponent(state.priceTopic)}&currency=${state.currency}`);
      const h = d.history;
      $('#pnote').textContent = h.length ? `${h.length} research run(s). The line is the typical (median) price; the band runs from lowest to highest.` : `No ${state.currency} prices for this topic.`;
      const fmt = v => Number(v).toLocaleString();
      state.charts.push(new Chart($('#c-price'), { type: 'line',
        data: { labels: h.map(x => x.date), datasets: [
          { label: 'Highest', data: h.map(x => x.highest), borderColor: 'rgba(227,154,28,.8)', borderDash: [5, 5], pointRadius: 3, fill: '+2', backgroundColor: 'rgba(108,76,241,.10)', tension: .35 },
          { label: 'Typical', data: h.map(x => x.typical), borderColor: '#6C4CF1', borderWidth: 3, pointRadius: 5, pointBackgroundColor: '#6C4CF1', tension: .35 },
          { label: 'Lowest', data: h.map(x => x.lowest), borderColor: 'rgba(18,165,148,.9)', borderDash: [5, 5], pointRadius: 3, tension: .35 }] },
        options: { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
          plugins: { legend: { position: 'top', align: 'end', labels: { usePointStyle: true, boxWidth: 8 } }, tooltip: { callbacks: { label: c => `${c.dataset.label}: ${fmt(c.raw)} ${state.currency}` } } },
          scales: { y: { beginAtZero: true, ticks: { callback: v => fmt(v) } }, x: { grid: { display: false } } } } }));
      $('#ptable').innerHTML = '<tr><th>Item</th><th style="text-align:right">Price</th><th>Cur.</th></tr>' + d.latest.map(p => `<tr><td>${esc(p.item)}</td><td class="num">${fmt(p.amount)}</td><td>${esc(p.currency)}</td></tr>`).join('');
    } catch (e) { toast(e.message, true); }
  };
  $('#topic').onchange = e => { state.priceTopic = e.target.value; load(); };
  $$('#cur button').forEach(b => b.onclick = () => { state.currency = b.dataset.c; load(); });
  load();
}

// ---------- Watchlist ----------
function renderWatch() {
  const o = state.overview;
  setHead('Weekly re-checks', 'Watchlist', o.watches.some(w => w.due) ? `<button class="btn primary" id="runw">${icon('spark')} Run due checks now</button>` : '');
  $('#page').innerHTML = `<div class="watch-layout fade">
    <div class="card pad"><h3>Watched topics</h3><p class="muted small">AMOUR re-researches each topic every 7 days. Add one from any report with “Watch weekly”.</p>
      ${o.watches.map(w => `<div class="watch-item"><span class="pulse${w.due ? ' due' : ''}"></span><div>${esc(w.goal)}<small>Last checked ${esc(w.last)}</small></div>${w.due ? '<span class="badge amber">Due</span>' : '<span class="badge teal">Up to date</span>'}</div>`).join('') || '<div class="empty"><b>Nothing watched yet</b></div>'}</div>
    <div class="card pad"><h3>What changed</h3><p class="muted small">Summaries from the latest weekly checks.</p>
      ${o.changes.map(c => `<div class="change"><div class="row"><b>${esc(c.goal)}</b><span class="muted small" style="margin-left:auto">${esc(c.when)}</span></div><div class="small">${md(c.summary)}</div></div>`).join('') || '<div class="empty"><b>No changes yet</b>Weekly checks will show what is new here.</div>'}</div></div>`;
  if ($('#runw')) $('#runw').onclick = async e => { const b = e.currentTarget; b.disabled = true; b.innerHTML = '<span class="spin"></span> Re-checking…';
    try { const r = await api('/api/watch/run', {}); toast(`Re-checked ${r.checked} topic(s).`); await loadOverview(); go(); } catch (err) { toast(err.message, true); b.disabled = false; } };
}

// ---------- theme + boot ----------
function setTheme(t) {
  document.documentElement.dataset.theme = t; try { localStorage.setItem('amour-theme', t); } catch {}
  $('#theme').innerHTML = `${icon(t === 'dark' ? 'sun' : 'moon')}<span>${t === 'dark' ? 'Light mode' : 'Dark mode'}</span>`;
  if (window.Chart) { chartDefaults(); }
}
$('#theme').onclick = () => { setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'); go(); };
(async () => {
  let saved = 'light'; try { saved = localStorage.getItem('amour-theme') || 'light'; } catch {}
  setTheme(saved); paintIcons();
  if (window.Chart) chartDefaults();
  await loadOverview();
  window.addEventListener('hashchange', go);
  go();
})();
