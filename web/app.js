// AMOUR web front end. Plain JavaScript + Chart.js, talking to server.py.
'use strict';
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const host = url => { try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return url; } };
const cssVar = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------- icons (one stroke style everywhere) ----------
const P = {
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  book: '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h11"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/>',
  chart: '<path d="M4 20V4M4 20h16"/><path d="m7 15 4-5 3 3 5-6"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  compass: '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
  bolt: '<path d="M13 3 5 14h6l-1 7 8-11h-6z"/>',
  team: '<circle cx="8" cy="9" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 19a5 5 0 0 1 10 0M14 19a4 4 0 0 1 7 0"/>',
  tool: '<path d="M14.5 6.5a4 4 0 0 0-5 5L4 17l3 3 5.5-5.5a4 4 0 0 0 5-5L15 12l-3-1-1-3z"/>',
  shield: '<path d="M12 3 5 6v6c0 4.5 3 8 7 9 4-1 7-4.5 7-9V6z"/><path d="m9 12 2 2 4-4"/>',
  pen: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  check: '<path d="m5 12 5 5 9-10"/>',
  save: '<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7"/>',
  plan: '<path d="M8 4h8M8 4a2 2 0 0 0-2 2v14h12V6a2 2 0 0 0-2-2"/><path d="M9 11h6M9 15h4"/>',
  critic: '<circle cx="11" cy="11" r="7"/><path d="M8.5 11.5 10.5 13l3-3.5"/><path d="m20 20-4-4"/>',
  star: '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.5 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  share: '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="m8.2 10.8 7.6-4.5M8.2 13.2l7.6 4.5"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
  print: '<path d="M7 9V3h10v6M7 17H4v-7h16v7h-3"/><path d="M7 14h10v7H7z"/>',
  down: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
  trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 0 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 0 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 0 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 0 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  out: '<path d="M9 21H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h4M16 17l5-5-5-5M21 12H9"/>',
  moon: '<path d="M20 14A8 8 0 1 1 10 4a6.5 6.5 0 0 0 10 10z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  back: '<path d="M19 12H5M11 18l-6-6 6-6"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  tag: '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.5"/>',
  urdu: '<path d="M4 6h10M9 4v2M6 6c0 4 3 7 7 8M12 6c-1 4-4 7-8 8"/><path d="M14 20l3.5-8 3.5 8M15.2 17h4.6"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.9-3M4 4v4h4M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
};
const ic = (n, s = 18) => `<svg viewBox="0 0 24 24" width="${s}" height="${s}" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n] || ''}</svg>`;
const starIc = on => `<svg viewBox="0 0 24 24" width="19" height="19" fill="${on ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" aria-hidden="true">${P.star}</svg>`;

// The AMOUR mark: two agent paths climb to the answer; the crossbar is the scan arc.
const mark = (s = 34) => `<svg viewBox="0 0 64 64" width="${s}" height="${s}" aria-hidden="true">
  <path class="leg" d="M13 53 L32 13 L51 53" fill="none" stroke="currentColor" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M21.5 39 Q32 47 42.5 39" fill="none" stroke="#2D4FE0" stroke-width="4.5" stroke-linecap="round"/>
  <circle cx="13" cy="53" r="5" fill="#2D4FE0"/><circle cx="51" cy="53" r="5" fill="#2D4FE0"/>
  <circle class="apex" cx="32" cy="13" r="7.5" fill="#E9A23B" stroke="currentColor" stroke-width="3"/></svg>`;
const logo = (href = '/') => `<a class="logo" href="${href}" aria-label="AMOUR home">${mark()}<b>amour</b></a>`;

// ---------- state ----------
const S = { me: null, ov: null, mode: 'single', lang: 'en', goal: '', plan: null, result: null, charts: [], chat: [], lib: { q: '', filter: 'all', sort: 'new' } };
const MODES = {
  single: { icon: 'bolt', name: 'Quick', long: 'Single agent', text: 'One agent plans a few searches and writes a cited report.', cost: 'About 3 Gemini calls' },
  team: { icon: 'team', name: 'Team', long: 'Agent team', text: 'Specialists research in parallel, then a critic tightens the report.', cost: 'About 5 Gemini calls' },
  tools: { icon: 'tool', name: 'Explorer', long: 'Tool agent', text: 'The agent picks its own tools step by step, and you watch each move.', cost: 'Up to 6 Gemini calls' },
};
const STAGES = [['plan', 'Plan', 'plan'], ['search', 'Search', 'search'], ['check', 'Check', 'shield'], ['write', 'Write', 'pen'], ['critic', 'Review', 'critic'], ['save', 'Save', 'save'], ['factcheck', 'Verify', 'check']];
const FACES = { market: ['MA', '#2D4FE0'], suppliers: ['SS', '#13896F'], pricing: ['PA', '#C9861F'], content: ['CS', '#B0457A'] };

function toast(msg, err = false) {
  const t = $('#toast'); t.textContent = msg; t.className = 'show' + (err ? ' err' : '');
  clearTimeout(t._h); t._h = setTimeout(() => (t.className = ''), 4200);
}
async function api(path, body) {
  const res = await fetch(path, body !== undefined ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.error) { const e = new Error(data.error || 'AMOUR is not responding. If it was asleep, wait a minute and try again.'); e.status = res.status; throw e; }
  return data;
}
function killCharts() { S.charts.forEach(c => c.destroy()); S.charts = []; }
function busy(btn, text) { btn.disabled = true; btn.dataset.html = btn.innerHTML; btn.innerHTML = `<span class="spin"></span> ${esc(text)}`; }
function unbusy(btn) { btn.disabled = false; if (btn.dataset.html) btn.innerHTML = btn.dataset.html; }

// Small Markdown renderer: headings, bold/italic, lists, rules, links and [n] citations.
function md(text, sources = []) {
  const inline = s => esc(s)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g, '$1<em>$2</em>')
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (_, g) => g.split(',').map(n => n.trim()).map(n => {
      const s = sources[n - 1];
      return `<button class="cite" data-n="${n}" title="${s ? esc(s.title + ' (' + host(s.url) + ')') : 'Source ' + n}">${n}</button>`;
    }).join(''))
    .replace(/\[(E\d+)\]/g, '<span class="cite">$1</span>');
  const out = []; let list = null;
  const close = () => { if (list) { out.push(`</${list}>`); list = null; } };
  for (const raw of String(text || '').split('\n')) {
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
const body = r => (r || '').split('Sources:')[0];

// ---------- dialogs ----------
function openAuth(kind = 'signup', reason = '') {
  const d = $('#auth');
  const up = kind === 'signup';
  d.innerHTML = `<div class="dlg">
    <button class="btn quiet icon-btn x" data-close aria-label="Close">${ic('x')}</button>
    ${mark(40)}
    <h2 id="auth-title">${up ? 'Create your AMOUR account' : 'Sign in to AMOUR'}</h2>
    <p class="muted small">${esc(reason) || (up ? 'Free. Keeps your reports, adds the weekly watchlist and raises your daily allowance.' : 'Welcome back. Your library is where you left it.')}</p>
    <form novalidate>
      ${up ? '<div><label class="lbl" for="a-name">Name</label><input class="field" id="a-name" autocomplete="name" required></div>' : ''}
      <div><label class="lbl" for="a-email">Email</label><input class="field" id="a-email" type="email" autocomplete="email" required></div>
      <div><label class="lbl" for="a-pw">Password</label><input class="field" id="a-pw" type="password" autocomplete="${up ? 'new-password' : 'current-password'}" required minlength="8">
        ${up ? '<div class="hint">At least 8 characters.</div>' : ''}</div>
      <div class="form-err" role="alert"></div>
      <button class="btn primary lg" type="submit">${up ? 'Create account' : 'Sign in'}</button>
    </form>
    <p class="switch">${up ? 'Already have an account? <button data-swap="signin">Sign in</button>' : 'New to AMOUR? <button data-swap="signup">Create an account</button>'}</p>
    <p class="switch" style="margin-top:6px">${S.me?.user ? '' : 'Reports you made as a guest move into your account.'}</p>
  </div>`;
  d.querySelector('[data-close]').onclick = () => d.close();
  d.querySelector('[data-swap]').onclick = e => openAuth(e.target.dataset.swap, reason);
  d.querySelector('form').onsubmit = async e => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type=submit]'); const errEl = e.target.querySelector('.form-err');
    errEl.textContent = ''; busy(btn, up ? 'Creating account' : 'Signing in');
    try {
      await api(up ? '/api/signup' : '/api/login', { name: $('#a-name')?.value || '', email: $('#a-email').value, password: $('#a-pw').value });
      d.close(); toast(up ? 'Account created. Welcome to AMOUR.' : 'Signed in.');
      if (location.pathname === '/') location.href = '/app'; else { await refresh(); renderShell(); go(); }
    } catch (err) { errEl.textContent = err.message; unbusy(btn); }
  };
  if (!d.open) d.showModal();
  setTimeout(() => d.querySelector('input')?.focus(), 30);
}
function confirmDlg({ title, text, ok = 'Confirm', danger = false, password = false }) {
  return new Promise(resolve => {
    const d = $('#confirm');
    d.innerHTML = `<div class="dlg"><h2 style="margin-top:0">${esc(title)}</h2><p class="muted">${esc(text)}</p>
      <form>${password ? '<div><label class="lbl" for="c-pw">Your password</label><input class="field" id="c-pw" type="password" autocomplete="current-password" required></div>' : ''}
      <div class="row" style="justify-content:flex-end"><button type="button" class="btn" data-no>Cancel</button><button class="btn ${danger ? 'danger solid' : 'primary'}">${esc(ok)}</button></div></form></div>`;
    d.querySelector('[data-no]').onclick = () => { d.close(); resolve(null); };
    d.querySelector('form').onsubmit = e => { e.preventDefault(); d.close(); resolve(password ? $('#c-pw').value : true); };
    d.onclose = () => resolve(null);
    d.showModal();
  });
}
document.addEventListener('click', e => {
  const t = e.target.closest('[data-auth]'); if (t) { e.preventDefault(); openAuth(t.dataset.auth); }
  if (!e.target.closest('.menu')) $$('.menu.open').forEach(m => m.classList.remove('open'));
});

// ---------- theme ----------
function theme(t) {
  try { localStorage.setItem('amour-theme', t); } catch {}
  const dark = t === 'dark' || (t === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  chartDefaults();
}
const themePref = () => { try { return localStorage.getItem('amour-theme') || 'system'; } catch { return 'system'; } };

// =====================================================================
// LANDING
// =====================================================================
function landing() {
  document.title = 'AMOUR – AI research agents for Pakistani businesses';
  $('#root').innerHTML = `
  <header class="l-nav" id="lnav">${logo('/')}
    <nav aria-label="Sections"><a href="#how">How it works</a><a href="#modes">Research modes</a><a href="#features">Features</a><a href="#plans">Guest or account</a></nav>
    <span class="spacer"></span>
    <button class="btn quiet" data-theme-toggle aria-label="Switch light or dark">${ic(document.documentElement.dataset.theme === 'dark' ? 'sun' : 'moon')}</button>
    ${S.me?.user ? `<a class="btn primary" href="/app">Open workspace</a>` : `<button class="btn quiet" data-auth="signin">Sign in</button><button class="btn ink" data-auth="signup">Create account</button>`}
  </header>
  <main>
    <section class="hero">
      <div>
        <h1>Research any market. Every claim checked.</h1>
        <p class="lead">Ask a business question. AMOUR sends AI agents across the web, keeps only trustworthy sources, writes a report in English or Urdu, and checks each cited sentence against the page it came from.</p>
        <form class="hero-ask" id="hero-ask">
          <label class="sr" for="hq">Your research question</label>
          <input id="hq" placeholder="Where can I buy phone cases wholesale in Lahore?" autocomplete="off">
          <button class="btn primary lg">Start researching</button>
        </form>
        <p class="hero-note">No account needed. Guests get ${S.me?.limits?.guest?.research ?? 2} research runs a day.</p>
      </div>
      <div class="map" aria-label="Illustration: four research agents travel from Hall Road, Saddar, a trade directory and a price list to one answer">${mapSVG()}</div>
    </section>

    <section class="l-section" id="how">
      <h2>What happens after you ask</h2>
      <p class="intro">You stay in control of what gets searched, and nothing reaches your report without a source behind it.</p>
      <ol class="steps">
        <li><span class="n">1</span><b>Plan</b><p>The agent drafts the searches it wants to run.</p></li>
        <li class="you"><span class="n">2</span><b>You approve</b><p>See the plan first. Nothing is searched until you say yes.</p></li>
        <li><span class="n">3</span><b>Search</b><p>Agents search the web, in parallel in team mode.</p></li>
        <li><span class="n">4</span><b>Filter</b><p>Social media and weak sources are dropped.</p></li>
        <li><span class="n">5</span><b>Write and review</b><p>A cited report is written, then a critic tightens it.</p></li>
        <li><span class="n">6</span><b>Verify</b><p>Each cited sentence is matched to its source text.</p></li>
      </ol>
    </section>

    <section class="l-section" id="modes">
      <h2>Three ways to research</h2>
      <p class="intro">Pick the depth that fits the question. You can switch on every run.</p>
      <div style="overflow-x:auto"><table class="modes-table">
        <thead><tr><th></th>${Object.values(MODES).map(m => `<th>${m.name}<small>${m.long}</small></th>`).join('')}</tr></thead>
        <tbody>
          <tr><th>How it works</th>${Object.values(MODES).map(m => `<td>${m.text}</td>`).join('')}</tr>
          <tr><th>Cost per run</th>${Object.values(MODES).map(m => `<td>${m.cost}</td>`).join('')}</tr>
          <tr><th>Best for</th><td>Quick supplier lists and price checks</td><td>Market entry, pricing and content plans</td><td>Questions that need a page read closely or a calculation</td></tr>
        </tbody></table></div>
    </section>

    <section class="l-section" id="features">
      <h2>Built for how small businesses research</h2>
      <div class="feature-list">
        ${[['urdu', 'Reports in Urdu', 'Research runs in English, then the finished report is translated with every citation kept in place.'],
           ['tag', 'Price tracker', 'Every PKR and USD price in your reports is saved, so you can watch lowest, typical and highest prices over time.'],
           ['chat', 'Ask your reports', 'Chat with everything you have researched. Answers quote the exact excerpts they came from.'],
           ['eye', 'Weekly watchlist', 'AMOUR re-runs a topic every 7 days and tells you what changed: new suppliers, prices, trends.'],
           ['down', 'Word, PDF and Markdown', 'Download any report in the format your teacher, partner or supplier expects.'],
           ['link', 'Share links', 'Turn on a read-only link for a report and send it to anyone. Turn it off whenever you like.']]
          .map(([i, t, d]) => `<div class="feature"><div class="ic">${ic(i, 22)}</div><div><b>${t}</b><p>${d}</p></div></div>`).join('')}
      </div>
    </section>

    <section class="l-section" id="plans">
      <h2>Start as a guest. Keep your work with an account.</h2>
      <div class="plans">
        <div class="plan"><h3>Guest</h3><div class="price">Free</div><p class="muted">No sign-up. Reports stay in this browser.</p>
          <ul>${[`${S.me?.limits?.guest?.research ?? 2} research runs a day`, `${S.me?.limits?.guest?.chat ?? 5} questions to your reports a day`, 'All three research modes', 'Exports and share links'].map(x => `<li>${ic('check')}${x}</li>`).join('')}</ul>
          <a class="btn lg" href="/app">Try as a guest</a></div>
        <div class="plan"><h3>Free account</h3><div class="price">Free</div><p class="muted">Your library follows you to any device.</p>
          <ul>${[`${S.me?.limits?.user?.research ?? 10} research runs a day`, `${S.me?.limits?.user?.chat ?? 40} questions a day`, 'Weekly watchlist with change summaries', 'Saved defaults for mode and language', 'Export or delete all your data any time'].map(x => `<li>${ic('check')}${x}</li>`).join('')}</ul>
          ${S.me?.user ? '<a class="btn primary lg" href="/app">Open workspace</a>' : '<button class="btn primary lg" data-auth="signup">Create account</button>'}</div>
      </div>
    </section>
  </main>
  <footer class="l-foot">${logo('/')}<span>Autonomous multi-agent business research, built with LangGraph, Gemini and Tavily.</span><span class="spacer"></span>
    <a href="https://github.com/sayedmansourfakhri/amour" target="_blank" rel="noopener">Source code on GitHub</a></footer>`;
  $('#hero-ask').onsubmit = e => { e.preventDefault(); const q = $('#hq').value.trim(); location.href = '/app' + (q ? '?q=' + encodeURIComponent(q) : ''); };
  $('[data-theme-toggle]').onclick = () => { theme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'); landing(); };
  addEventListener('scroll', () => $('#lnav')?.classList.toggle('scrolled', scrollY > 8), { passive: true });
  animateMap();
}

function mapSVG() {
  // Contour rings around two "market" hills, drawn with a little wobble so they read as terrain.
  const ring = (cx, cy, r, k) => {
    const pts = []; for (let a = 0; a <= 360; a += 10) { const t = a * Math.PI / 180, w = r * (1 + 0.07 * Math.sin(3 * t + k) + 0.04 * Math.cos(5 * t + k * 2));
      pts.push(`${(cx + w * Math.cos(t)).toFixed(1)},${(cy + w * 0.82 * Math.sin(t)).toFixed(1)}`); }
    return `<polyline class="contour" points="${pts.join(' ')}"/>`;
  };
  let contours = '';
  for (let i = 1; i <= 8; i++) contours += ring(330, 290, 26 * i, i * 0.7);
  for (let i = 1; i <= 4; i++) contours += ring(110, 130, 20 * i, i);
  for (let i = 1; i <= 4; i++) contours += ring(520, 470, 18 * i, i * 1.3);
  const A = [330, 290];
  const routes = [
    { from: [70, 92], c: [150, 260], label: 'Hall Road, Lahore', tag: 'wholesale hub', d: '.1s' },
    { from: [548, 78], c: [470, 150], label: 'tradewheel.com', tag: 'B2B directory', d: '.35s' },
    { from: [64, 500], c: [210, 440], label: 'Saddar, Karachi', tag: 'bulk market', d: '.6s' },
    { from: [552, 500], c: [470, 360], label: 'Rs 450 per dozen', tag: 'price found', d: '.85s', price: true },
  ];
  const chip = (r) => {
    const [x, y] = r.from; const w = Math.max(r.label.length, r.tag.length) * 7.4 + 34; const left = x > 300 ? x - w + 10 : x - 10; const top = y > 300 ? y - 70 : y + 18;
    return `<g class="fade-late" style="--d:calc(${r.d} + 1.6s)"><rect class="chip-bg" x="${left}" y="${top}" width="${w}" height="46" rx="10"/>
      <circle class="${r.price ? 'answer' : 'chip-dot'}" cx="${left + 15}" cy="${top + 16}" r="${r.price ? 4 : 4}" ${r.price ? 'stroke-width="0"' : ''}/>
      <text class="chip ${r.price ? 'price' : ''}" x="${left + 26}" y="${top + 20}">${esc(r.label)}</text>
      <text class="chip" x="${left + 26}" y="${top + 37}" style="font-weight:500;fill:var(--muted)">${esc(r.tag)}</text></g>`;
  };
  return `<svg viewBox="0 0 600 560" role="img">
    <g>${contours}</g>
    ${routes.map(r => `<path class="route draw" style="--d:${r.d}" d="M${r.from} Q${r.c} ${A}"/>`).join('')}
    ${routes.map(r => `<circle class="node-ring" cx="${r.from[0]}" cy="${r.from[1]}" r="12"/><circle class="node" cx="${r.from[0]}" cy="${r.from[1]}" r="6"/>`).join('')}
    ${routes.map(chip).join('')}
    <circle class="pulse" cx="${A[0]}" cy="${A[1]}" r="14"/>
    <circle class="answer" cx="${A[0]}" cy="${A[1]}" r="14"/>
    <g class="fade-late" style="--d:2.5s"><rect class="q-bg" x="${A[0] - 150}" y="${A[1] - 82}" width="300" height="44" rx="12"/>
      <path class="q-bg" d="M${A[0] - 8} ${A[1] - 39} L${A[0]} ${A[1] - 28} L${A[0] + 8} ${A[1] - 39}z"/>
      <text class="q" x="${A[0]}" y="${A[1] - 55}" text-anchor="middle">Wholesale phone cases in Pakistan?</text></g>
  </svg>`;
}
function animateMap() {
  $$('.map .route').forEach(p => { const len = p.getTotalLength(); p.style.setProperty('--len', len); if (reduced) p.classList.replace('draw', 'done');
    else p.addEventListener('animationend', () => p.classList.replace('draw', 'done'), { once: true }); });
}

// =====================================================================
// SHARED REPORT (read-only, public)
// =====================================================================
async function sharedView(token) {
  $('#root').innerHTML = `<header class="shared-head">${logo('/')}<span class="tag">Shared report</span><span class="spacer"></span><a class="btn primary" href="/app">Research your own topic</a></header>
    <div class="workspace" id="page"><p class="muted">Loading report…</p></div>`;
  try {
    const r = await api('/api/shared/' + encodeURIComponent(token));
    document.title = r.goal + ' – AMOUR report';
    reportView(r, { shared: true });
  } catch (e) {
    $('#page').innerHTML = `<div class="panel empty">${ic('lock', 48)}<h3>This report isn't available</h3><p>${esc(e.message)}</p><a class="btn primary" href="/">Go to AMOUR</a></div>`;
  }
}

// =====================================================================
// APP SHELL
// =====================================================================
const NAV = [['research', 'Research', 'compass'], ['library', 'Library', 'book'], ['ask', 'Ask', 'chat'], ['prices', 'Prices', 'chart'], ['watch', 'Watchlist', 'eye']];
async function refresh() {
  try { S.ov = await api('/api/overview'); S.me = S.ov; }
  catch (e) { toast(e.message, true); S.ov = S.ov || { research: [], watches: [], changes: [], price_topics: [], demos: [], usage: {}, limits: {} }; }
  if (S.me?.user && !S.modeSet) { S.mode = S.me.user.default_mode || 'single'; S.lang = S.me.user.default_lang || 'en'; S.modeSet = true; }
}
function renderShell() {
  const u = S.me?.user, online = S.me?.online;
  const due = (S.ov?.watches || []).filter(w => w.due).length;
  $('#root').innerHTML = `
  <header class="topbar">${logo('/')}
    <nav class="tabs-nav" aria-label="Workspace">${NAV.map(([k, n, i]) => `<a href="#${k}" data-page="${k}">${ic(i, 17)}<span>${n}</span>${k === 'watch' && due ? `<span class="count">${due}</span>` : ''}</a>`).join('')}</nav>
    <span class="spacer"></span>
    <div class="meter" title="Research runs used today">${meterHTML()}</div>
    <button class="btn quiet icon-btn" id="tt" aria-label="Switch light or dark">${ic(document.documentElement.dataset.theme === 'dark' ? 'sun' : 'moon')}</button>
    ${u ? `<div class="menu" id="acct"><button class="avatar" aria-haspopup="true" aria-label="Account menu">${esc(initials(u.name))}</button>
        <div class="menu-list" role="menu"><div class="who"><b>${esc(u.name)}</b><span>${esc(u.email)}</span></div>
          <a href="#settings" role="menuitem">${ic('gear')}Settings</a><a href="/api/export-all" role="menuitem">${ic('down')}Download my data</a>
          <button role="menuitem" id="signout">${ic('out')}Sign out</button></div></div>`
      : `<button class="btn quiet" data-auth="signin">Sign in</button><button class="btn ink" data-auth="signup">Create account</button>`}
  </header>
  ${!u && online ? `<div class="guest-strip" role="note">${ic('user')}<span><b>You're using AMOUR as a guest.</b> Reports are kept in this browser. A free account keeps them anywhere and gives you ${S.me.limits.user.research} runs a day.</span><span class="spacer"></span><button class="btn sm ink" data-auth="signup">Create free account</button></div>` : ''}
  <main class="workspace" id="page" tabindex="-1"></main>`;
  $('#tt').onclick = () => { theme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'); renderShell(); go(); };
  if (u) { $('#acct .avatar').onclick = e => { e.stopPropagation(); $('#acct').classList.toggle('open'); };
    $('#signout').onclick = async () => { await api('/api/logout', {}); S.modeSet = false; toast('Signed out.'); await refresh(); renderShell(); go(); }; }
}
const initials = n => (n || '?').split(/\s+/).map(w => w[0]).join('').slice(0, 2).toUpperCase();
async function go() {
  const [page, arg] = (location.hash.slice(1) || 'research').split('/');
  $$('.tabs-nav a').forEach(a => a.dataset.page === page ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  killCharts();
  const fn = { research: pResearch, library: pLibrary, report: pReport, ask: pAsk, prices: pPrices, watch: pWatch, settings: pSettings }[page] || pResearch;
  await fn(arg);
  scrollTo(0, 0);
}
function meterHTML() {
  const r = S.me?.usage?.research || {}, pct = r.limit ? Math.min(100, Math.round(100 * r.used / r.limit)) : 0;
  return r.limit ? `<span>${r.used} of ${r.limit} research runs today</span><div class="bar"><i class="${pct >= 100 ? 'full' : ''}" style="width:${pct}%"></i></div>`
    : `<span>${S.me?.online ? 'Unlimited runs' : 'Running on this PC, no limits'}</span>`;
}
async function updateUsage() { try { const m = await api('/api/me'); S.me = { ...S.me, ...m }; S.ov.usage = m.usage; } catch {} const el = $('.meter'); if (el) el.innerHTML = meterHTML(); }

// =====================================================================
// RESEARCH
// =====================================================================
function pResearch() {
  if (S.result) return reportView(S.result, { live: true });
  if (S.plan) return showPlan();
  const o = S.ov;
  document.title = 'Research – AMOUR';
  $('#page').innerHTML = `
  <div class="page-head"><div><h1>What should your agents research?</h1><p>Ask about suppliers, prices, demand or content ideas. You'll approve the plan before any searching starts.</p></div></div>
  <div class="compose">
    <div>
      <div class="panel ask-card">
        <label class="sr" for="goal">Research question</label>
        <textarea id="goal" rows="3" placeholder="e.g. Compare wholesale suppliers of phone cases in Lahore and Karachi">${esc(S.goal)}</textarea>
        <div class="ask-tools">
          <div class="seg" role="group" aria-label="Report language"><button data-l="en" aria-pressed="${S.lang === 'en'}">English</button><button data-l="ur" aria-pressed="${S.lang === 'ur'}" lang="ur">اردو</button></div>
          <span class="spacer"></span>
          <span class="muted tiny" id="kbd">Press Enter to plan</span>
          <button class="btn primary lg" id="plan-btn">${ic('plan')} Make a plan</button>
        </div>
      </div>
      <div class="mode-pick" role="radiogroup" aria-label="Research mode">${Object.entries(MODES).map(([k, m]) => `
        <button class="mode-opt" role="radio" aria-checked="${S.mode === k}" data-mode="${k}"><b>${ic(m.icon)}${m.name}</b><span>${m.text}</span><em>${m.cost}</em></button>`).join('')}</div>
      <div class="suggest" aria-label="Example questions">${(o.demos || []).map(d => `<button data-demo="${esc(d)}">${esc(d)}</button>`).join('')}</div>
    </div>
    <aside class="side-col">
      <div class="panel"><h3>Your recent reports</h3><div class="recent">
        ${o.research.slice(0, 5).map(r => `<a href="#report/${r.id}">${esc(r.goal)}<small>${esc(r.created_at)}</small></a>`).join('') || '<p class="muted small" style="margin:0">Your first report will show up here.</p>'}
      </div></div>
      <div class="panel"><h3>At a glance</h3>
        <div class="stat-line"><span>Reports</span><b>${o.research.length}</b></div>
        <div class="stat-line"><span>Starred</span><b>${o.research.filter(r => r.starred).length}</b></div>
        <div class="stat-line"><span>Watched topics</span><b>${o.watches.length}</b></div>
        <div class="stat-line"><span>Topics with prices</span><b>${o.price_topics.length}</b></div>
      </div>
    </aside>
  </div>`;
  const g = $('#goal');
  g.oninput = () => (S.goal = g.value);
  g.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); makePlan(); } };
  $$('[data-demo]').forEach(b => b.onclick = () => { g.value = S.goal = b.dataset.demo; g.focus(); });
  $$('[data-mode]').forEach(b => b.onclick = () => { S.mode = b.dataset.mode; $$('[data-mode]').forEach(x => x.setAttribute('aria-checked', x === b)); });
  $$('[data-l]').forEach(b => b.onclick = () => { S.lang = b.dataset.l; $$('[data-l]').forEach(x => x.setAttribute('aria-pressed', x === b)); });
  $('#plan-btn').onclick = makePlan;
  g.focus();
}
async function makePlan() {
  const goal = S.goal.trim();
  if (!goal) { toast('Type a question first.', true); $('#goal').focus(); return; }
  const btn = $('#plan-btn'); busy(btn, S.mode === 'team' ? 'Choosing specialists' : 'Planning');
  try { S.plan = await api('/api/plan', { goal, mode: S.mode }); S.plan.goal = goal; updateUsage().then(showPlan); }
  catch (e) { unbusy(btn); toast(e.message, true); if (e.status === 429 && !S.me.user) openAuth('signup', e.message); }
}
function showPlan() {
  const p = S.plan, pend = p.pending, m = MODES[p.mode];
  let inner;
  if (pend.tools) inner = `<h3>The Explorer agent will choose its own steps</h3><p class="muted">Tools it can use, with at most ${pend.max_steps} Gemini calls. Each choice appears live.</p>
      <div class="row" style="margin-top:14px">${pend.tools.map(t => `<span class="tag">${ic('tool', 14)} ${esc(t)}</span>`).join('')}</div>`;
  else if (pend.team) inner = `<h3>The supervisor picked this team</h3><p class="muted">Each specialist searches in parallel. A critic reviews the combined report.</p>
      <div class="team-grid">${pend.team.map(t => { const [i, c] = FACES[t.agent] || ['AG', '#2D4FE0'];
        return `<div class="agent"><div class="face" style="background:${c}">${i}</div><b>${esc(t.name)}</b>${t.queries.map(q => `<p>${esc(q)}</p>`).join('')}</div>`; }).join('')}</div>`;
  else inner = `<h3>Searches AMOUR wants to run</h3><p class="muted">Nothing is searched until you approve.</p><ol class="qlist">${pend.queries.map(q => `<li>${esc(q)}</li>`).join('')}</ol>`;
  $('#page').innerHTML = `<div class="plan-wrap">
    <div class="page-head"><div><span class="tag lapis">${ic(m.icon, 14)} ${m.name} mode</span><h1 style="margin-top:12px">${esc(p.goal)}</h1></div>
      <button class="btn quiet" id="restart">${ic('back')} Change question</button></div>
    <div class="panel pad">
      ${pend.memory_used ? `<div class="note">${ic('book')}<div>This plan builds on what AMOUR learned in your earlier reports.</div></div>` : ''}
      ${p.related.length ? `<div class="note">${ic('search')}<div>You researched something similar before: ${p.related.map(r => `<a href="#report/${r.id}">${esc(r.goal)}</a>`).join(', ')}</div></div>` : ''}
      <div style="margin-top:${pend.memory_used || p.related.length ? 20 : 0}px">${inner}</div>
      <div class="row" style="margin-top:26px"><button class="btn primary lg" id="approve">${ic('check')} Approve and run</button><button class="btn lg" id="cancel">Cancel plan</button></div>
    </div></div>`;
  $('#restart').onclick = () => { cancelPlan(); };
  $('#cancel').onclick = () => { cancelPlan(); toast('Plan cancelled. No searches were used.'); };
  $('#approve').onclick = runPlan;
}
function cancelPlan() {
  if (S.plan) fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ thread: S.plan.thread, answer: 'no' }) });
  S.plan = null; go();
}
async function runPlan() {
  const p = S.plan;
  document.title = 'Researching – AMOUR';
  $('#page').innerHTML = `<div class="plan-wrap">
    <div class="page-head"><div><span class="tag lapis">${ic(MODES[p.mode].icon, 14)} Agents at work</span><h1 style="margin-top:12px">${esc(p.goal)}</h1></div><div class="clock" id="clock" aria-live="off">0.0s</div></div>
    <div class="panel pad">
      <div class="route-track">${STAGES.map(([k, n, i], idx) => `<div class="st ${idx ? '' : 'done'}" data-st="${k}"><div class="dot">${ic(i, 15)}</div>${n}</div>`).join('')}</div>
      <div class="log" id="log" role="log" aria-live="polite"><div><time>0.0s</time><span>Plan approved. Starting the ${MODES[p.mode].long.toLowerCase()}.</span></div></div>
      <p class="muted small" style="margin:14px 0 0">You can leave this tab open. A quick run usually takes one to three minutes${S.me.online ? ', longer if AMOUR was asleep' : ''}.</p>
    </div></div>`;
  const t0 = Date.now(), clock = setInterval(() => { const c = $('#clock'); if (c) c.textContent = ((Date.now() - t0) / 1000).toFixed(1) + 's'; }, 100);
  const order = STAGES.map(s => s[0]);
  const mark = st => { const k = order.indexOf(st); $$('[data-st]').forEach((el, i) => { el.classList.toggle('done', i < k); el.classList.toggle('now', i === k); }); };
  const log = (t, s, cls = '') => { const l = $('#log'); if (!l) return; l.insertAdjacentHTML('beforeend', `<div class="${cls}"><time>${s}s</time><span>${esc(t)}</span></div>`); l.scrollTop = l.scrollHeight; };
  mark('search');
  try {
    const res = await fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ thread: p.thread, answer: 'yes', language: S.lang }) });
    if (!res.ok) { const d = await res.json().catch(() => ({})); throw new Error(d.error || 'The run could not start.'); }
    const reader = res.body.getReader(), dec = new TextDecoder(); let buf = '';
    for (;;) {
      const { value, done } = await reader.read(); if (done) break;
      buf += dec.decode(value, { stream: true }); let nl;
      while ((nl = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, nl).trim(); buf = buf.slice(nl + 1); if (!line) continue;
        const ev = JSON.parse(line);
        if (ev.type === 'step') { mark(ev.stage); log(ev.label, ev.seconds); }
        else if (ev.type === 'error') throw new Error(ev.message);
        else if (ev.type === 'cancelled') { clearInterval(clock); S.plan = null; return go(); }
        else if (ev.type === 'result') {
          $$('[data-st]').forEach(el => { el.classList.add('done'); el.classList.remove('now'); });
          log(`Report ready: ${ev.sources.length} sources, ${ev.factcheck.confidence ?? 'no'}% of checkable claims supported.`, ev.seconds, 'ok');
          clearInterval(clock); ev.goal = p.goal; ev.mode = p.mode; ev.starred = false;
          await new Promise(r => setTimeout(r, 800));
          S.result = ev; S.plan = null; S.goal = ''; await refresh(); renderShell(); return go();
        }
      }
    }
  } catch (e) {
    clearInterval(clock); log('Stopped: ' + e.message, ((Date.now() - t0) / 1000).toFixed(1), 'bad'); toast(e.message, true);
    $('#log').insertAdjacentHTML('afterend', `<div class="row" style="margin-top:16px"><button class="btn" id="again">${ic('back')} Back to research</button></div>`);
    $('#again').onclick = () => { S.plan = null; go(); };
  }
}

// =====================================================================
// REPORT VIEW (live result, saved report, shared link)
// =====================================================================
function reportView(r, { live = false, shared = false } = {}) {
  const sources = r.sources || [], fc = r.factcheck, cited = new Set(r.cited || []);
  const conf = fc ? fc.confidence : r.confidence;
  const col = conf >= 80 ? 'var(--jade)' : conf >= 50 ? 'var(--turmeric)' : 'var(--brick)';
  const m = MODES[r.mode] || null;
  document.title = (r.goal || 'Report') + ' – AMOUR';
  const tabs = [['read', 'Report'], ['sources', `Sources (${sources.length})`]];
  if (fc) tabs.push(['fact', 'Fact-check']);
  tabs.push(['insights', 'Charts']);
  if (r.trace) tabs.push(['process', 'How it was made']);
  const own = !shared && r.id;
  $('#page').innerHTML = `
  <div class="r-head">
    <div><h1>${esc(r.goal || 'Research report')}</h1>
      <div class="r-meta">${m ? `<span class="tag lapis">${ic(m.icon, 14)} ${m.name} mode</span>` : ''}${r.when ? `<span class="tag">${esc(r.when)}</span>` : live ? '<span class="tag jade">Just finished</span>' : ''}${r.urdu ? '<span class="tag turmeric">Urdu</span>' : ''}${shared ? '<span class="tag">Read-only</span>' : ''}</div></div>
    <div class="toolbar no-print">
      ${own ? `<button class="btn sm star-btn" id="t-star" aria-pressed="${!!r.starred}">${starIc(r.starred)}<span>${r.starred ? 'Starred' : 'Star'}</span></button>` : ''}
      ${own ? `<button class="btn sm" id="t-share">${ic('share', 16)} ${r.share_token ? 'Shared' : 'Share'}</button>` : ''}
      <button class="btn sm" id="t-copy">${ic('copy', 16)} Copy</button>
      <button class="btn sm" id="t-print">${ic('print', 16)} Print</button>
      <div class="menu" id="t-exp"><button class="btn sm">${ic('down', 16)} Download</button>
        <div class="menu-list"><button data-exp="docx">${ic('file')}Word document</button><button data-exp="pdf">${ic('file')}PDF${r.urdu ? ' (English)' : ''}</button><button data-exp="md">${ic('file')}Markdown</button></div></div>
      ${!shared ? `<button class="btn sm" id="t-watch">${ic('eye', 16)} Watch weekly</button>` : ''}
      ${own ? `<button class="btn sm danger" id="t-del" aria-label="Delete report">${ic('trash', 16)}</button>` : ''}
      ${live ? `<button class="btn sm ink" id="t-new">${ic('compass', 16)} New research</button>` : ''}
    </div>
  </div>
  <div class="stats">
    <div><span>Sources kept</span><b>${sources.length}</b></div>
    <div><span>Sources cited</span><b>${cited.size}<small> of ${sources.length}</small></b></div>
    <div><span>Claims supported</span><b>${conf != null ? conf + '%' : '–'}${conf != null ? `<span class="ring" style="--p:${conf};--c:${col}"></span>` : ''}</b></div>
    <div><span>Agents</span><b>${r.team?.length || 1}</b></div>
    <div><span>Time</span><b>${r.seconds != null ? r.seconds + 's' : '–'}</b></div>
  </div>
  <div class="r-tabs" role="tablist">${tabs.map(([k, n], i) => `<button role="tab" data-tab="${k}" aria-selected="${!i}">${n}</button>`).join('')}</div>
  <div id="tab"></div>`;

  const open = k => { $$('.r-tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.tab === k)); killCharts(); T[k](); };
  const T = {
    read() {
      $('#tab').innerHTML = `<div class="reading">
        <article class="article${r.urdu ? ' rtl' : ''}" ${r.urdu ? 'lang="ur"' : ''}>${md(body(r.display || r.report), sources)}</article>
        <aside class="rail" aria-label="Sources">
          <h3>Sources</h3>
          ${sources.map((s, i) => `<a class="srcnote${cited.has(i + 1) ? '' : ' uncited'}" data-src="${i + 1}" href="${esc(s.url)}" target="_blank" rel="noopener"><span class="n">${i + 1}</span><span>${esc(s.title)}<small>${esc(host(s.url))}</small></span></a>`).join('') || '<p class="muted small">No sources listed.</p>'}
          ${r.critic_notes?.length ? `<div class="panel side-box" style="margin-top:10px"><h3 style="color:var(--ink)">What the critic changed</h3><ul>${r.critic_notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul></div>` : ''}
        </aside></div>`;
      $$('.cite[data-n]').forEach(c => {
        const n = c.dataset.n;
        c.onmouseenter = () => $(`.srcnote[data-src="${n}"]`)?.classList.add('lit');
        c.onmouseleave = () => $(`.srcnote[data-src="${n}"]`)?.classList.remove('lit');
        c.onclick = () => { open('sources'); const el = $('#src-' + n); if (el) { el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'center' }); el.classList.add('flash'); } };
      });
      $$('.srcnote').forEach(a => { const n = a.dataset.src;
        a.onmouseenter = () => $$(`.cite[data-n="${n}"]`).forEach(c => c.classList.add('lit'));
        a.onmouseleave = () => $$(`.cite[data-n="${n}"]`).forEach(c => c.classList.remove('lit')); });
    },
    sources() {
      $('#tab').innerHTML = sources.length ? `<div class="src-grid">${sources.map((s, i) => `
        <div class="panel src" id="src-${i + 1}">
          <div class="top"><img src="https://www.google.com/s2/favicons?domain=${encodeURIComponent(host(s.url))}&sz=64" alt="" loading="lazy" onerror="this.remove()">${esc(host(s.url))}<span class="spacer"></span><span class="cite">${i + 1}</span></div>
          <b>${esc(s.title)}</b>${s.content ? `<p>${esc(s.content.slice(0, 260))}</p>` : ''}
          <div class="row" style="margin-top:auto">${cited.has(i + 1) ? '<span class="tag jade">Cited in report</span>' : '<span class="tag">Kept, not cited</span>'}<span class="spacer"></span><a href="${esc(s.url)}" target="_blank" rel="noopener">Open page</a></div>
        </div>`).join('')}</div>` : `<div class="panel empty">${ic('globe', 48)}<h3>No source list</h3><p>This report was saved without a list of sources.</p></div>`;
    },
    fact() {
      const ok = fc.claims.filter(c => c.supported).length, weak = fc.claims.filter(c => !c.supported && c.source).length, none = fc.claims.length - ok - weak;
      $('#tab').innerHTML = `<div class="fc">
        <div class="panel pad"><h3>How well the report holds up</h3><div class="chart-box" style="height:200px"><canvas id="fc-donut" aria-label="Claims supported chart"></canvas></div>
          <div class="legend"><div><i style="background:var(--jade)"></i>Supported by its source<b>${ok}</b></div><div><i style="background:var(--turmeric)"></i>Weak match<b>${weak}</b></div><div><i style="background:var(--line)"></i>No source text to check<b>${none}</b></div></div>
          <p class="muted small" style="margin:14px 0 0">Each cited sentence is compared with the text of the page it cites, using a meaning model that runs on the server. Numbers in a claim must also appear in the source.</p></div>
        <div>${fc.claims.map(c => { const k = c.supported ? 'ok' : c.source ? 'weak' : 'none'; const color = c.supported ? 'var(--jade)' : c.source ? 'var(--turmeric)' : 'var(--muted)';
          return `<details class="claim"><summary><span class="mk ${k}">${c.supported ? '✓' : c.source ? '!' : '?'}</span><div>${esc(c.claim)}<div class="bar"><i style="width:${Math.round(c.score * 100)}%;background:${color}"></i></div></div><span class="sc">${c.score.toFixed(2)}</span></summary>
            <div class="ev">${c.source ? `Closest text in source ${c.source} (${esc(host(sources[c.source - 1]?.url || ''))})<blockquote>${esc(c.evidence)}</blockquote>` : 'There was no source text to compare this claim with.'}</div></details>`; }).join('') || `<div class="panel empty"><h3>No cited claims</h3><p>The report has no sentences with citations to check.</p></div>`}</div></div>`;
      donut($('#fc-donut'), fc);
    },
    insights() {
      $('#tab').innerHTML = `<div class="charts">
        <div class="panel pad"><h3>Websites the report relied on</h3><p class="muted small">Citations per website.</p><div class="chart-box"><canvas id="c-sites"></canvas></div></div>
        <div class="panel pad">${r.trace ? '<h3>Where the time went</h3><p class="muted small">Seconds spent on each step.</p>' : '<h3>Citations per source</h3><p class="muted small">How often each numbered source is cited.</p>'}<div class="chart-box"><canvas id="c-two"></canvas></div></div></div>`;
      siteChart(r); r.trace ? timeChart(r.trace) : perSource(r);
    },
    process() {
      $('#tab').innerHTML = `<div class="panel pad" style="max-width:820px"><h3>Every step the agents took</h3><p class="muted small">Time since you approved the plan.</p>
        <ol class="timeline">${r.trace.map(t => `<li class="${t.stage}">${esc(t.label)}<time>${t.seconds}s</time></li>`).join('')}</ol></div>`;
    },
  };
  $$('.r-tabs button').forEach(b => (b.onclick = () => open(b.dataset.tab)));
  open('read');

  // toolbar
  const exp = $('#t-exp');
  exp.querySelector('.btn').onclick = e => { e.stopPropagation(); exp.classList.toggle('open'); };
  $$('[data-exp]').forEach(b => (b.onclick = () => { exp.classList.remove('open'); download(b.dataset.exp, r); }));
  $('#t-copy').onclick = async () => { try { await navigator.clipboard.writeText(body(r.display || r.report).trim()); toast('Report text copied.'); } catch { toast('Copy is blocked in this browser. Use Download instead.', true); } };
  $('#t-print').onclick = () => print();
  if ($('#t-new')) $('#t-new').onclick = () => { S.result = null; go(); };
  if ($('#t-watch')) $('#t-watch').onclick = async () => {
    try { await api('/api/watch', { goal: r.goal }); toast('Added to your watchlist. AMOUR re-checks it every 7 days.'); await refresh(); renderShell(); }
    catch (e) { toast(e.message, true); if (e.status === 401) openAuth('signup', 'Create a free account to watch topics weekly.'); }
  };
  if ($('#t-star')) $('#t-star').onclick = async () => {
    r.starred = !r.starred; await api(`/api/report/${r.id}/star`, { starred: r.starred }).catch(e => toast(e.message, true));
    $('#t-star').setAttribute('aria-pressed', r.starred); $('#t-star').innerHTML = `${starIc(r.starred)}<span>${r.starred ? 'Starred' : 'Star'}</span>`; refresh();
  };
  if ($('#t-share')) $('#t-share').onclick = () => shareDialog(r);
  if ($('#t-del')) $('#t-del').onclick = async () => {
    if (!(await confirmDlg({ title: 'Delete this report?', text: 'It is removed from your library, price history and chat memory. This cannot be undone.', ok: 'Delete report', danger: true }))) return;
    try { await api(`/api/report/${r.id}/delete`, {}); toast('Report deleted.'); if (live) S.result = null; await refresh(); renderShell(); location.hash = 'library'; go(); } catch (e) { toast(e.message, true); }
  };
}
function shareDialog(r) {
  const d = $('#confirm');
  const draw = () => {
    const link = r.share_token ? `${location.origin}/s/${r.share_token}` : '';
    d.innerHTML = `<div class="dlg"><button class="btn quiet icon-btn x" data-x aria-label="Close">${ic('x')}</button><h2 style="margin-top:0">Share this report</h2>
      <p class="muted">${r.share_token ? 'Anyone with this link can read the report. They cannot see the rest of your library.' : 'Turn on a read-only link that anyone can open, no account needed.'}</p>
      ${r.share_token ? `<div class="row" style="margin-top:14px"><input class="field" readonly value="${esc(link)}" id="sh-link" style="flex:1"><button class="btn primary" id="sh-copy">${ic('copy', 16)} Copy link</button></div>` : ''}
      <div class="row" style="justify-content:flex-end;margin-top:20px">${r.share_token ? '<button class="btn danger" id="sh-off">Turn off link</button>' : '<button class="btn primary" id="sh-on">Create link</button>'}</div></div>`;
    d.querySelector('[data-x]').onclick = () => d.close();
    if ($('#sh-copy')) $('#sh-copy').onclick = async () => { try { await navigator.clipboard.writeText(link); toast('Link copied.'); } catch { $('#sh-link').select(); } };
    const set = async on => { try { r.share_token = (await api(`/api/report/${r.id}/share`, { on })).share_token; toast(on ? 'Link created.' : 'Link turned off.'); draw(); const b = $('#t-share'); if (b) b.innerHTML = `${ic('share', 16)} ${r.share_token ? 'Shared' : 'Share'}`; } catch (e) { toast(e.message, true); } };
    if ($('#sh-on')) $('#sh-on').onclick = () => set(true);
    if ($('#sh-off')) $('#sh-off').onclick = () => set(false);
  };
  draw(); d.onclose = null; d.showModal();
}
function download(fmt, r) {
  const text = fmt === 'pdf' ? r.report : (r.display || r.report);
  const name = (r.goal || 'amour report').replace(/[^\w\s-]/g, '').trim().slice(0, 60).replace(/\s+/g, '_') || 'amour_report';
  if (fmt === 'md') return save(new Blob([text], { type: 'text/markdown' }), name + '.md');
  fetch('/api/export/' + fmt, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ goal: r.goal, report: text, sources: r.sources }) })
    .then(res => { if (!res.ok) throw new Error('The file could not be made. Try again.'); return res.blob(); })
    .then(b => { save(b, `${name}.${fmt}`); toast('Download started.'); }).catch(e => toast(e.message, true));
}
function save(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); }

// ---------- charts ----------
function chartDefaults() {
  if (!window.Chart) return;
  Chart.defaults.font.family = "'Bricolage Grotesque', system-ui, sans-serif";
  Chart.defaults.font.size = 13;
  Chart.defaults.color = cssVar('--muted');
  Chart.defaults.borderColor = cssVar('--line-2');
  Object.assign(Chart.defaults.plugins.tooltip, { backgroundColor: '#1B1F4B', padding: 10, cornerRadius: 8, titleFont: { weight: '600' } });
}
function donut(cv, fc) {
  if (!cv || !window.Chart) return;
  const ok = fc.claims.filter(c => c.supported).length, weak = fc.claims.filter(c => !c.supported && c.source).length;
  const center = { id: 'c', afterDraw(ch) { const { ctx, chartArea: a } = ch; const x = (a.left + a.right) / 2, y = (a.top + a.bottom) / 2; ctx.save(); ctx.textAlign = 'center';
    ctx.fillStyle = cssVar('--ink'); ctx.font = "700 30px 'Bricolage Grotesque'"; ctx.fillText(fc.confidence != null ? fc.confidence + '%' : '–', x, y + 6);
    ctx.fillStyle = cssVar('--muted'); ctx.font = "500 12px 'Bricolage Grotesque'"; ctx.fillText('supported', x, y + 26); ctx.restore(); } };
  S.charts.push(new Chart(cv, { type: 'doughnut', plugins: [center],
    data: { labels: ['Supported', 'Weak match', 'No source text'], datasets: [{ data: [ok, weak, fc.claims.length - ok - weak], backgroundColor: [cssVar('--jade'), cssVar('--turmeric'), cssVar('--line')], borderWidth: 0, spacing: 3, borderRadius: 4 }] },
    options: { cutout: '76%', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } } }));
}
const citeCounts = rep => { const c = {}; for (const m of body(rep).matchAll(/\[([\d,\s]+)\]/g)) m[1].split(',').map(n => +n.trim()).filter(Boolean).forEach(n => (c[n] = (c[n] || 0) + 1)); return c; };
function siteChart(r) {
  const per = {}; Object.entries(citeCounts(r.report)).forEach(([n, c]) => { const s = r.sources[n - 1]; if (s) per[host(s.url)] = (per[host(s.url)] || 0) + c; });
  const rows = Object.entries(per).sort((a, b) => b[1] - a[1]).slice(0, 8);
  S.charts.push(new Chart($('#c-sites'), { type: 'bar', data: { labels: rows.map(x => x[0]), datasets: [{ data: rows.map(x => x[1]), backgroundColor: cssVar('--lapis'), borderRadius: 6, barThickness: 20 }] },
    options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { precision: 0 } }, y: { grid: { display: false } } } } }));
}
function perSource(r) {
  const c = citeCounts(r.report), labels = r.sources.map((_, i) => String(i + 1));
  S.charts.push(new Chart($('#c-two'), { type: 'bar', data: { labels, datasets: [{ data: labels.map((_, i) => c[i + 1] || 0), backgroundColor: cssVar('--turmeric'), borderRadius: 6 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { ticks: { precision: 0 } }, x: { grid: { display: false }, title: { display: true, text: 'Source number' } } } } }));
}
function timeChart(trace) {
  const col = { search: cssVar('--lapis'), check: cssVar('--turmeric'), write: cssVar('--jade'), critic: cssVar('--jade'), save: cssVar('--muted'), factcheck: cssVar('--ink-2') };
  const rows = trace.map((t, i) => ({ l: t.label.length > 34 ? t.label.slice(0, 32) + '…' : t.label, s: +(t.seconds - (i ? trace[i - 1].seconds : 0)).toFixed(1), c: col[t.stage] || cssVar('--lapis') }));
  S.charts.push(new Chart($('#c-two'), { type: 'bar', data: { labels: rows.map(r => r.l), datasets: [{ data: rows.map(r => r.s), backgroundColor: rows.map(r => r.c), borderRadius: 6, barThickness: 16 }] },
    options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => c.raw + ' seconds' } } }, scales: { x: { title: { display: true, text: 'seconds' } }, y: { grid: { display: false } } } } }));
}

// =====================================================================
// LIBRARY
// =====================================================================
async function pReport(id) {
  $('#page').innerHTML = '<p class="muted">Opening report…</p>';
  try { const r = await api('/api/report/' + id); reportView(r); }
  catch (e) { toast(e.message, true); location.hash = 'library'; }
}
function pLibrary() {
  document.title = 'Library – AMOUR';
  const all = S.ov.research;
  $('#page').innerHTML = `
  <div class="page-head"><div><h1>Library</h1><p>${S.me.user || !S.me.online ? 'Every report you have made.' : 'Reports you made as a guest in this browser. Create an account to keep them on any device.'}</p></div>
    ${all.length && S.me.user ? `<a class="btn" href="/api/export-all">${ic('down')} Download all as JSON</a>` : ''}</div>
  <div class="lib-tools">
    <label class="sr" for="lq">Search reports</label><input class="field" id="lq" placeholder="Search ${all.length} reports" value="${esc(S.lib.q)}">
    <div class="seg" role="group" aria-label="Filter"><button data-f="all" aria-pressed="${S.lib.filter === 'all'}">All</button><button data-f="star" aria-pressed="${S.lib.filter === 'star'}">Starred</button><button data-f="shared" aria-pressed="${S.lib.filter === 'shared'}">Shared</button></div>
    <label class="sr" for="ls">Sort</label><select class="field select" id="ls" style="width:auto"><option value="new">Newest first</option><option value="old">Oldest first</option><option value="az">A to Z</option></select>
  </div>
  <div id="lib"></div>`;
  $('#ls').value = S.lib.sort;
  const draw = () => {
    let rows = all.filter(r => (r.goal || '').toLowerCase().includes(S.lib.q.toLowerCase()));
    if (S.lib.filter === 'star') rows = rows.filter(r => r.starred);
    if (S.lib.filter === 'shared') rows = rows.filter(r => r.share_token);
    if (S.lib.sort === 'old') rows = [...rows].reverse();
    if (S.lib.sort === 'az') rows = [...rows].sort((a, b) => (a.goal || '').localeCompare(b.goal || ''));
    $('#lib').innerHTML = rows.length ? `<table class="lib"><thead><tr><th style="width:44px"><span class="sr">Star</span></th><th>Question</th><th class="hide-sm">Mode</th><th class="hide-sm">Sources</th><th class="hide-sm">Supported</th><th>Date</th></tr></thead><tbody>
      ${rows.map(r => `<tr data-id="${r.id}"><td><button class="star" data-star="${r.id}" aria-pressed="${!!r.starred}" aria-label="${r.starred ? 'Unstar' : 'Star'} report">${starIc(r.starred)}</button></td>
        <td class="goal">${esc(r.goal || 'Untitled')}${r.share_token ? ` <span class="tag" style="margin-left:6px">${ic('link', 12)} shared</span>` : ''}</td>
        <td class="hide-sm">${r.mode ? MODES[r.mode]?.name : '<span class="muted">–</span>'}</td><td class="hide-sm num">${r.sources ?? '–'}</td>
        <td class="hide-sm num">${r.confidence != null ? r.confidence + '%' : '–'}</td><td class="num">${esc(r.created_at)}</td></tr>`).join('')}</tbody></table>`
      : `<div class="panel empty">${ic('book', 48)}<h3>${all.length ? 'No reports match' : 'Your library is empty'}</h3><p>${all.length ? 'Try another search or filter.' : 'Run your first research and the report will be saved here.'}</p>${all.length ? '' : '<a class="btn primary" href="#research">Start researching</a>'}</div>`;
    $$('#lib tbody tr').forEach(tr => (tr.onclick = e => { if (!e.target.closest('.star')) location.hash = 'report/' + tr.dataset.id; }));
    $$('[data-star]').forEach(b => (b.onclick = async () => { const r = all.find(x => x.id == b.dataset.star); r.starred = !r.starred; draw(); api(`/api/report/${r.id}/star`, { starred: r.starred }).catch(e => toast(e.message, true)); }));
  };
  $('#lq').oninput = e => { S.lib.q = e.target.value; draw(); };
  $$('[data-f]').forEach(b => (b.onclick = () => { S.lib.filter = b.dataset.f; $$('[data-f]').forEach(x => x.setAttribute('aria-pressed', x === b)); draw(); }));
  $('#ls').onchange = e => { S.lib.sort = e.target.value; draw(); };
  draw();
}

// =====================================================================
// ASK
// =====================================================================
function pAsk() {
  document.title = 'Ask – AMOUR';
  const c = S.me.usage?.chat || {};
  $('#page').innerHTML = `
  <div class="page-head"><div><h1>Ask your reports</h1><p>Answers come only from reports in your library, with the excerpts they used.</p></div>
    ${c.limit ? `<span class="tag">${c.used} of ${c.limit} questions today</span>` : ''}</div>
  <div class="chat"><div class="msgs" id="msgs" role="log" aria-live="polite"></div>
    <form class="chat-bar" id="askf"><label class="sr" for="qq">Your question</label><input id="qq" placeholder="Which suppliers are on Hall Road?" autocomplete="off"><button class="btn primary">${ic('chat', 16)} Ask</button></form></div>`;
  const draw = () => {
    $('#msgs').innerHTML = S.chat.length ? S.chat.map(m => m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>`
      : `<div class="msg bot"><div class="by">${mark(20)} AMOUR</div>${m.typing ? '<div class="dots"><span></span><span></span><span></span></div>' : md(m.text)}
         ${m.ex?.length ? `<div class="excerpts">${m.ex.map((e, i) => `<details><summary>E${i + 1}: from “${esc(e.goal)}”</summary><p style="margin:8px 0 0">${esc(e.text)}</p></details>`).join('')}</div>` : ''}</div>`).join('')
      : `<div class="empty">${ic('chat', 48)}<h3>Ask about anything you've researched</h3><p>${S.ov.research.length ? `Your library has ${S.ov.research.length} report${S.ov.research.length > 1 ? 's' : ''} to draw from.` : 'Your library is empty, so run a research first.'}</p>
         <div class="suggest" style="justify-content:center">${['Which suppliers are in Lahore?', 'What prices did you find?', 'Summarise my latest report'].map(s => `<button type="button" data-s="${s}">${s}</button>`).join('')}</div></div>`;
    $$('[data-s]').forEach(b => (b.onclick = () => { $('#qq').value = b.dataset.s; $('#askf').requestSubmit(); }));
    $('#msgs').scrollTop = 1e9;
  };
  draw();
  $('#askf').onsubmit = async e => {
    e.preventDefault(); const q = $('#qq').value.trim(); if (!q) return;
    $('#qq').value = ''; S.chat.push({ role: 'user', text: q }, { role: 'bot', typing: true }); draw();
    try { const r = await api('/api/chat', { question: q }); S.chat[S.chat.length - 1] = { role: 'bot', text: r.answer, ex: r.excerpts }; updateUsage().then(() => {}); }
    catch (err) { S.chat[S.chat.length - 1] = { role: 'bot', text: err.message }; if (err.status === 429 && !S.me.user) openAuth('signup', err.message); }
    if (location.hash.startsWith('#ask')) draw();
  };
  $('#qq').focus();
}

// =====================================================================
// PRICES
// =====================================================================
function pPrices() {
  document.title = 'Prices – AMOUR';
  const topics = S.ov.price_topics;
  if (!topics.length) { $('#page').innerHTML = `<div class="page-head"><div><h1>Price tracker</h1></div></div><div class="panel empty">${ic('tag', 48)}<h3>No prices yet</h3><p>Research something with prices, like phone case wholesale prices in Pakistan. Every PKR and USD price AMOUR finds is saved here.</p><a class="btn primary" href="#research">Start researching</a></div>`; return; }
  S.pt = topics.includes(S.pt) ? S.pt : topics[0]; S.cur = S.cur || 'PKR';
  $('#page').innerHTML = `
  <div class="page-head"><div><h1>Price tracker</h1><p>Prices found in your reports. Watch a topic weekly to build a history.</p></div></div>
  <div class="row" style="margin-bottom:16px"><label class="sr" for="pt">Topic</label><select class="field select" id="pt" style="max-width:560px">${topics.map(t => `<option ${t === S.pt ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select>
    <div class="seg" role="group" aria-label="Currency"><button data-c="PKR">PKR</button><button data-c="USD">USD</button></div></div>
  <div class="two"><div class="panel pad"><h3>Range over time</h3><p class="muted small" id="pn"></p><div class="chart-box" style="height:340px"><canvas id="pc"></canvas></div></div>
    <div class="panel pad"><h3>In the latest report</h3><div style="max-height:400px;overflow:auto"><table class="data" id="ptab"></table></div></div></div>`;
  const fmt = v => Number(v).toLocaleString('en-PK');
  const load = async () => {
    $$('[data-c]').forEach(b => b.setAttribute('aria-pressed', b.dataset.c === S.cur)); killCharts();
    try {
      const d = await api(`/api/prices?goal=${encodeURIComponent(S.pt)}&currency=${S.cur}`), h = d.history;
      $('#pn').textContent = h.length ? `${h.length} research run${h.length > 1 ? 's' : ''}. The line is the typical price; the band runs from lowest to highest.` : `No ${S.cur} prices for this topic.`;
      S.charts.push(new Chart($('#pc'), { type: 'line', data: { labels: h.map(x => x.date), datasets: [
        { label: 'Highest', data: h.map(x => x.highest), borderColor: cssVar('--turmeric'), borderDash: [5, 5], pointRadius: 3, fill: '+2', backgroundColor: 'rgba(45,79,224,.08)', tension: .3 },
        { label: 'Typical', data: h.map(x => x.typical), borderColor: cssVar('--lapis'), borderWidth: 3, pointRadius: 5, pointBackgroundColor: cssVar('--lapis'), tension: .3 },
        { label: 'Lowest', data: h.map(x => x.lowest), borderColor: cssVar('--jade'), borderDash: [5, 5], pointRadius: 3, tension: .3 }] },
        options: { responsive: true, maintainAspectRatio: false, interaction: { mode: 'index', intersect: false },
          plugins: { legend: { position: 'top', align: 'end', labels: { usePointStyle: true, boxWidth: 8 } }, tooltip: { callbacks: { label: c => `${c.dataset.label}: ${fmt(c.raw)} ${S.cur}` } } },
          scales: { y: { beginAtZero: true, ticks: { callback: v => fmt(v) } }, x: { grid: { display: false } } } } }));
      $('#ptab').innerHTML = '<tr><th>Item</th><th style="text-align:right">Price</th><th>Currency</th></tr>' + (d.latest.map(p => `<tr><td>${esc(p.item)}</td><td class="num">${fmt(p.amount)}</td><td>${esc(p.currency)}</td></tr>`).join('') || '<tr><td colspan="3" class="muted">None</td></tr>');
    } catch (e) { toast(e.message, true); }
  };
  $('#pt').onchange = e => { S.pt = e.target.value; load(); };
  $$('[data-c]').forEach(b => (b.onclick = () => { S.cur = b.dataset.c; load(); }));
  load();
}

// =====================================================================
// WATCHLIST
// =====================================================================
function pWatch() {
  document.title = 'Watchlist – AMOUR';
  const o = S.ov, due = o.watches.filter(w => w.due).length;
  if (S.me.online && !S.me.user) {
    $('#page').innerHTML = `<div class="page-head"><div><h1>Watchlist</h1><p>AMOUR can re-run a topic every 7 days and summarise what changed.</p></div></div>
      <div class="panel gate"><div><h3>Weekly watching needs a free account</h3><p class="muted" style="margin:6px 0 0">So AMOUR knows whose topics to re-check. Your guest reports move into the account.</p></div><button class="btn primary lg" data-auth="signup">Create free account</button></div>`;
    return;
  }
  $('#page').innerHTML = `
  <div class="page-head"><div><h1>Watchlist</h1><p>Topics AMOUR re-researches every 7 days. Add one from any report with Watch weekly.</p></div>
    ${due ? `<button class="btn primary" id="runw">${ic('refresh')} Re-check ${due} due topic${due > 1 ? 's' : ''}</button>` : ''}</div>
  <div class="two"><div class="panel pad"><h3>Watched topics</h3>
      ${o.watches.map(w => `<div class="witem"><span class="dotx${w.due ? ' due' : ''}"></span><div>${esc(w.goal)}<small>Last checked ${esc(w.last)}</small></div>${w.due ? '<span class="tag turmeric">Due</span>' : '<span class="tag jade">Up to date</span>'}<button class="btn quiet sm" data-unwatch="${esc(w.goal)}" aria-label="Stop watching">${ic('x', 16)}</button></div>`).join('')
        || '<div class="empty" style="padding:32px 8px"><h3>Nothing watched yet</h3><p>Open a report and choose Watch weekly.</p></div>'}</div>
    <div class="panel pad"><h3>What changed</h3>
      ${o.changes.map(c => `<div class="change"><div class="row"><b>${esc(c.goal)}</b><span class="spacer"></span><span class="muted tiny">${esc(c.when)}</span></div><div class="small" style="margin-top:6px">${md(c.summary)}</div></div>`).join('')
        || '<div class="empty" style="padding:32px 8px"><h3>No changes yet</h3><p>After a weekly check, a summary of what changed appears here.</p></div>'}</div></div>`;
  if ($('#runw')) $('#runw').onclick = async e => { const b = e.currentTarget; busy(b, 'Re-checking');
    try { const r = await api('/api/watch/run', {}); toast(r.note || `Re-checked ${r.checked} topic${r.checked === 1 ? '' : 's'}.`); await refresh(); renderShell(); go(); } catch (err) { toast(err.message, true); unbusy(b); } };
  $$('[data-unwatch]').forEach(b => (b.onclick = async () => { await api('/api/watch', { goal: b.dataset.unwatch, remove: true }).catch(e => toast(e.message, true)); toast('Stopped watching.'); await refresh(); renderShell(); go(); }));
}

// =====================================================================
// SETTINGS
// =====================================================================
function pSettings() {
  document.title = 'Settings – AMOUR';
  const u = S.me.user, tp = themePref();
  const themeSeg = `<div class="seg" role="group" aria-label="Theme">${[['light', 'Light'], ['dark', 'Dark'], ['system', 'Match device']].map(([k, n]) => `<button data-th="${k}" aria-pressed="${tp === k}">${n}</button>`).join('')}</div>`;
  if (!u) {
    $('#page').innerHTML = `<div class="page-head"><div><h1>Settings</h1></div></div>
      <div class="panel pad" style="max-width:720px"><h2 style="font-size:20px">Appearance</h2><div style="margin-top:14px">${themeSeg}</div></div>
      <div class="panel gate" style="max-width:720px;margin-top:16px"><div><h3>Save your preferences with an account</h3><p class="muted" style="margin:6px 0 0">Default mode, default language, password and data controls are available once you sign in.</p></div><button class="btn primary" data-auth="signup">Create free account</button></div>`;
    bindTheme(); return;
  }
  const r = S.me.usage.research, c = S.me.usage.chat;
  $('#page').innerHTML = `<div class="page-head"><div><h1>Settings</h1><p>Signed in as ${esc(u.email)}. Member since ${esc(u.created_at.slice(0, 10))}.</p></div></div>
  <div class="settings">
    <nav aria-label="Settings sections"><a href="#settings" data-jump="s-profile">Profile</a><a href="#settings" data-jump="s-defaults">Research defaults</a><a href="#settings" data-jump="s-look">Appearance</a><a href="#settings" data-jump="s-pw">Password</a><a href="#settings" data-jump="s-data">Your data</a><a href="#settings" data-jump="s-del">Delete account</a></nav>
    <div>
      <section class="panel" id="s-profile"><h2>Profile</h2><p class="muted small">Your name appears in the account menu.</p>
        <form class="form-grid" id="f-prof"><div><label class="lbl" for="p-name">Name</label><input class="field" id="p-name" value="${esc(u.name)}" required></div>
          <div><label class="lbl" for="p-email">Email</label><input class="field" id="p-email" value="${esc(u.email)}" disabled></div>
          <div class="full"><button class="btn primary">Save profile</button></div></form></section>
      <section class="panel" id="s-defaults"><h2>Research defaults</h2><p class="muted small">Used every time you open a new research.</p>
        <div class="form-grid"><div><label class="lbl" for="p-mode">Default mode</label><select class="field select" id="p-mode">${Object.entries(MODES).map(([k, m]) => `<option value="${k}" ${u.default_mode === k ? 'selected' : ''}>${m.name}: ${m.long}</option>`).join('')}</select></div>
          <div><label class="lbl" for="p-lang">Report language</label><select class="field select" id="p-lang"><option value="en" ${u.default_lang === 'en' ? 'selected' : ''}>English</option><option value="ur" ${u.default_lang === 'ur' ? 'selected' : ''}>Urdu</option></select></div>
          <div class="full"><button class="btn primary" id="save-def">Save defaults</button></div></div></section>
      <section class="panel" id="s-look"><h2>Appearance</h2><p class="muted small">Saved on this device.</p><div style="margin-top:14px">${themeSeg}</div></section>
      <section class="panel" id="s-pw"><h2>Password</h2><p class="muted small">Changing it keeps you signed in on this device.</p>
        <form class="form-grid" id="f-pw"><div><label class="lbl" for="pw-old">Current password</label><input class="field" id="pw-old" type="password" autocomplete="current-password" required></div>
          <div><label class="lbl" for="pw-new">New password</label><input class="field" id="pw-new" type="password" autocomplete="new-password" minlength="8" required><div class="hint">At least 8 characters.</div></div>
          <div class="full"><button class="btn primary">Change password</button></div></form></section>
      <section class="panel" id="s-data"><h2>Your data</h2><p class="muted small">Today's usage and a full copy of your reports.</p>
        <div class="form-grid"><div><div class="stat-line"><span>Research runs today</span><b>${r.used}${r.limit ? ' of ' + r.limit : ''}</b></div><div class="stat-line"><span>Questions today</span><b>${c.used}${c.limit ? ' of ' + c.limit : ''}</b></div><div class="stat-line"><span>Reports</span><b>${S.ov.research.length}</b></div></div>
          <div><a class="btn" href="/api/export-all">${ic('down')} Download all reports (JSON)</a></div></div></section>
      <section class="panel danger-zone" id="s-del"><h2>Delete account</h2><p class="muted small">Removes your account, every report, its prices and chat memory, and your watchlist. This cannot be undone.</p>
        <button class="btn danger" id="del-acct" style="margin-top:12px">${ic('trash', 16)} Delete my account</button></section>
    </div></div>`;
  bindTheme();
  $$('[data-jump]').forEach(a => (a.onclick = e => { e.preventDefault(); $('#' + a.dataset.jump).scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' }); }));
  $('#f-prof').onsubmit = async e => { e.preventDefault(); try { await api('/api/profile', { name: $('#p-name').value }); toast('Profile saved.'); await refresh(); renderShell(); go(); } catch (er) { toast(er.message, true); } };
  $('#save-def').onclick = async () => { try { await api('/api/profile', { default_mode: $('#p-mode').value, default_lang: $('#p-lang').value }); S.mode = $('#p-mode').value; S.lang = $('#p-lang').value; toast('Defaults saved.'); await refresh(); } catch (er) { toast(er.message, true); } };
  $('#f-pw').onsubmit = async e => { e.preventDefault(); try { await api('/api/password', { old: $('#pw-old').value, new: $('#pw-new').value }); e.target.reset(); toast('Password changed.'); } catch (er) { toast(er.message, true); } };
  $('#del-acct').onclick = async () => {
    const pw = await confirmDlg({ title: 'Delete your account?', text: 'Every report, price record and watched topic in this account will be removed for good.', ok: 'Delete account', danger: true, password: true });
    if (!pw) return;
    try { await api('/api/account/delete', { password: pw }); toast('Your account was deleted.'); setTimeout(() => (location.href = '/'), 900); } catch (er) { toast(er.message, true); }
  };
}
function bindTheme() { $$('[data-th]').forEach(b => (b.onclick = () => { theme(b.dataset.th); $$('[data-th]').forEach(x => x.setAttribute('aria-pressed', x === b)); renderShell(); go(); })); }

// =====================================================================
// BOOT
// =====================================================================
(async () => {
  chartDefaults();
  const path = location.pathname;
  if (path.startsWith('/s/')) return sharedView(path.slice(3));
  try { S.me = await api('/api/me'); } catch { S.me = { user: null, online: true, usage: {}, limits: {} }; }
  if (path === '/' || path === '') return landing();
  const q = new URLSearchParams(location.search).get('q');
  if (q) { S.goal = q; history.replaceState(null, '', '/app' + location.hash); }
  await refresh();
  renderShell();
  addEventListener('hashchange', go);
  go();
})();
