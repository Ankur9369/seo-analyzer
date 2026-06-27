/* ═══════════════════════════════════════════════════════════
   SEO Analyzer — Frontend App
   ═══════════════════════════════════════════════════════════ */

const API = '';  // same origin

let pollInterval = null;
let pollProgress = 0;

/* ── UI Helpers ──────────────────────────────────────────── */
const $ = id => document.getElementById(id);
const show = id => $(id).classList.remove('hidden');
const hide = id => $(id).classList.add('hidden');
function scoreColor(n) {
  if (n >= 70) return 'score-good';
  if (n >= 45) return 'score-warn';
  return 'score-poor';
}
function statusEmoji(s) {
  if (!s) return '❓';
  s = s.toLowerCase();
  if (s === 'good') return '✅';
  if (s === 'warning' || s === 'too_long' || s === 'too_short') return '⚠️';
  if (s === 'poor' || s === 'missing' || s === 'multiple') return '❌';
  return '❓';
}
function esc(str) {
  if (!str) return '';
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

/* ── Reset ───────────────────────────────────────────────── */
function resetUI() {
  hide('progressSection');
  hide('resultsSection');
  hide('errorSection');
  $('urlInput').value = '';
  hide('inputError');
  $('btnText').textContent = 'Analyze';
  hide('btnSpinner');
  $('analyzeBtn').disabled = false;
  if (pollInterval) clearInterval(pollInterval);
  pollProgress = 0;
  $('progressBar').style.width = '0%';
}

/* ── Start Analysis ──────────────────────────────────────── */
async function startAnalysis() {
  const url = $('urlInput').value.trim();
  if (!url) {
    showInputError('Please enter a website URL.');
    return;
  }

  hide('inputError');
  $('btnText').textContent = 'Analyzing…';
  show('btnSpinner');
  $('analyzeBtn').disabled = true;
  hide('resultsSection');
  hide('errorSection');

  $('progressUrl').textContent = url;
  show('progressSection');
  startProgressAnimation();

  try {
    const res = await fetch(`${API}/api/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || 'Server error.');
    }

    pollForResult(data.job_id);
  } catch (err) {
    showError(err.message);
  }
}

/* ── Poll for Result ─────────────────────────────────────── */
function pollForResult(jobId) {
  let attempts = 0;
  const maxAttempts = 60; // 60s timeout

  pollInterval = setInterval(async () => {
    attempts++;
    if (attempts > maxAttempts) {
      clearInterval(pollInterval);
      showError('Analysis timed out. Please try again.');
      return;
    }

    try {
      const res = await fetch(`${API}/api/results/${jobId}`);
      const data = await res.json();

      if (data.status === 'completed') {
        clearInterval(pollInterval);
        hide('progressSection');
        renderResults(data.result);
      } else if (data.status === 'failed') {
        clearInterval(pollInterval);
        showError(data.error || 'Analysis failed.');
      }
      // else still pending — keep polling
    } catch (err) {
      // network blip — keep trying
    }
  }, 1000);
}

/* ── Progress Animation ──────────────────────────────────── */
function startProgressAnimation() {
  pollProgress = 0;
  const steps = [
    [10, 'Connecting to server…'],
    [25, 'Crawling the page…'],
    [40, 'Running SEO audit…'],
    [55, 'Checking technical SEO…'],
    [70, 'Analyzing content…'],
    [82, 'Calculating performance…'],
    [90, 'Computing scores…'],
    [95, 'Finalizing report…'],
  ];
  let i = 0;
  const bar = $('progressBar');
  const desc = $('progressDesc');

  const tick = setInterval(() => {
    if (i < steps.length) {
      pollProgress = steps[i][0];
      bar.style.width = pollProgress + '%';
      desc.textContent = steps[i][1];
      i++;
    } else {
      clearInterval(tick);
    }
  }, 800);
}

/* ── Show Error ──────────────────────────────────────────── */
function showError(msg) {
  hide('progressSection');
  $('errorMsg').textContent = msg;
  show('errorSection');
  $('btnText').textContent = 'Analyze';
  hide('btnSpinner');
  $('analyzeBtn').disabled = false;
}

function showInputError(msg) {
  $('inputError').textContent = msg;
  show('inputError');
}

/* ── Render Results ──────────────────────────────────────── */
function renderResults(r) {
  $('btnText').textContent = 'Analyze';
  hide('btnSpinner');
  $('analyzeBtn').disabled = false;

  const scores = r.scores || {};
  const domain = r.domain || r.url;

  $('resultDomain').textContent = domain;
  $('resultUrl').textContent = r.final_url || r.url;
  $('analyzedAt').innerHTML = `Analyzed<br>${new Date(r.analyzed_at).toLocaleString()}`;

  // Overall score
  const ov = scores.overall_score ?? 0;
  $('scoreOverallVal').textContent = ov;
  $('scoreOverallVal').className = 'score-value ' + scoreColor(ov);
  $('scoreGrade').textContent = 'Grade: ' + (scores.grade || '—');

  setScore('scoreTechVal', scores.technical_seo_score);
  setScore('scorePerfVal', scores.performance_score);
  setScore('scoreOnPageVal', scores.onpage_seo_score);
  setScore('scoreContentVal', scores.content_quality_score);

  // Priority recommendations
  renderPriorities(r.priority_recommendations || []);

  // Tab content
  renderTechnical(r.technical_seo || {});
  renderOnPage(r.seo_audit || {}, r.technical_seo || {});
  renderPerformance(r.performance || {});
  renderContent(r.content_analysis || {});
  renderSocial(r.social_meta || {});
  renderScoringBreakdown(scores);

  show('resultsSection');
  window.scrollTo({ top: $('resultsSection').offsetTop - 20, behavior: 'smooth' });
}

function setScore(id, val) {
  const el = $(id);
  el.textContent = val ?? '—';
  if (val != null) el.className = 'score-value ' + scoreColor(val);
}

/* ── Priority Recommendations ────────────────────────────── */
function renderPriorities(items) {
  const el = $('priorityList');
  if (!items.length) {
    el.innerHTML = '<p style="color:var(--muted)">No critical issues found 🎉</p>';
    return;
  }
  el.innerHTML = items.map(item => `
    <div class="priority-item ${item.priority}">
      <span class="priority-badge badge-${item.priority}">${item.priority}</span>
      <div class="priority-content">
        <div class="priority-cat">${esc(item.category)}</div>
        <div class="priority-issue">${esc(item.issue)}</div>
        <div class="priority-rec">${esc(item.recommendation)}</div>
      </div>
    </div>
  `).join('');
}

/* ── Check Card Helper ───────────────────────────────────── */
function checkCard(name, status, value, recommendation, detail = '') {
  status = (status || 'unknown').toLowerCase();
  return `
    <div class="check-card status-${status}">
      <div class="check-header">
        <span class="check-name">${statusEmoji(status)} ${esc(name)}</span>
        <span class="check-status-badge">${esc(status)}</span>
      </div>
      ${value ? `<div class="check-value">${esc(value)}</div>` : ''}
      ${recommendation ? `<div class="check-rec">${esc(recommendation)}</div>` : ''}
      ${detail ? `<div class="check-detail">${detail}</div>` : ''}
    </div>
  `;
}

/* ── Technical SEO ───────────────────────────────────────── */
function renderTechnical(t) {
  const grid = $('techChecks');
  const cards = [];

  const https = t.https || {};
  cards.push(checkCard('HTTPS / SSL', https.status,
    `HTTPS: ${https.is_https ? 'Yes' : 'No'} | SSL Valid: ${https.ssl_valid ? 'Yes' : https.ssl_valid === false ? 'No' : 'Unknown'}`,
    https.recommendation));

  const robots = t.robots_txt || {};
  cards.push(checkCard('robots.txt', robots.status,
    robots.url,
    robots.recommendation,
    robots.content_preview ? `<pre style="font-size:0.7rem;overflow:auto;max-height:80px;">${esc(robots.content_preview)}</pre>` : ''));

  const sitemap = t.sitemap || {};
  cards.push(checkCard('sitemap.xml', sitemap.status,
    sitemap.url,
    sitemap.recommendation,
    sitemap.sitemap_in_robots ? `Also declared in robots.txt: ${esc(sitemap.sitemap_in_robots)}` : ''));

  const canonical = t.canonical || {};
  cards.push(checkCard('Canonical Tag', canonical.status,
    canonical.value || 'Not found',
    canonical.recommendation));

  const mobile = t.mobile_friendliness || {};
  cards.push(checkCard('Mobile Friendliness', mobile.status,
    mobile.viewport_content || 'No viewport meta',
    mobile.recommendation));

  const index = t.indexability || {};
  cards.push(checkCard('Indexability', index.status,
    `Indexable: ${index.indexable ? 'Yes' : 'No'} | Noindex: ${index.noindex} | Nofollow: ${index.nofollow}`,
    index.recommendation));

  const redir = t.redirects || {};
  cards.push(checkCard('Redirects', redir.status,
    `${redir.redirect_count} redirect(s) | Final: ${redir.final_url || '—'}`,
    redir.recommendation,
    redir.chain && redir.chain.length ? '<ul>' + redir.chain.map(c => `<li>${c.status} → ${esc(c.url)}</li>`).join('') + '</ul>' : ''));

  const sd = t.structured_data || {};
  cards.push(checkCard('Structured Data', sd.status,
    sd.json_ld_count + ' JSON-LD block(s) | Microdata: ' + (sd.microdata_present ? 'Yes' : 'No'),
    sd.recommendation,
    sd.types_found && sd.types_found.length ? 'Types: ' + esc(sd.types_found.join(', ')) : ''));

  grid.innerHTML = cards.join('');
}

/* ── On-Page SEO ─────────────────────────────────────────── */
function renderOnPage(a) {
  const grid = $('onpageChecks');
  const cards = [];

  const title = a.meta_title || {};
  cards.push(checkCard('Meta Title', title.status,
    `"${esc(title.value || '')}" (${title.length} chars)`,
    title.recommendation));

  const desc = a.meta_description || {};
  cards.push(checkCard('Meta Description', desc.status,
    `"${esc((desc.value || '').substring(0, 80))}${(desc.value || '').length > 80 ? '…' : ''}" (${desc.length} chars)`,
    desc.recommendation));

  const h = a.headings || {};
  const headingsDetail = h.structure
    ? Object.entries(h.structure)
        .filter(([, v]) => v.length)
        .map(([k, v]) => `<b>${k.toUpperCase()}:</b> ${v.length} (${esc(v[0]?.substring(0, 50) || '')})`)
        .join('<br>')
    : '';
  cards.push(checkCard('Heading Structure (H1–H6)', h.status,
    `H1 count: ${h.h1_count}`,
    h.recommendation,
    headingsDetail));

  const imgs = a.images || {};
  cards.push(checkCard('Image Alt Tags', imgs.status,
    `${imgs.missing_alt_count} of ${imgs.total} images missing alt text`,
    imgs.recommendation,
    imgs.missing_alt_examples && imgs.missing_alt_examples.length
      ? 'Missing on: <ul>' + imgs.missing_alt_examples.map(s => `<li>${esc(s)}</li>`).join('') + '</ul>'
      : ''));

  const url = a.url_structure || {};
  cards.push(checkCard('URL Structure', url.status,
    url.path,
    url.recommendation,
    url.issues && url.issues.length ? '<ul>' + url.issues.map(i => `<li>${esc(i)}</li>`).join('') + '</ul>' : ''));

  const intl = a.internal_links || {};
  cards.push(checkCard('Internal Links', intl.status,
    `${intl.count} internal links`,
    intl.recommendation,
    intl.examples && intl.examples.length
      ? '<ul>' + intl.examples.slice(0, 5).map(l => `<li>${esc(l)}</li>`).join('') + '</ul>'
      : ''));

  const extl = a.external_links || {};
  cards.push(checkCard('External Links', extl.status,
    `${extl.count} external (${extl.nofollow_count} nofollow)`,
    extl.recommendation));

  grid.innerHTML = cards.join('');
}

/* ── Performance ─────────────────────────────────────────── */
function renderPerformance(p) {
  const grid = $('perfChecks');
  const cards = [];

  const rt = p.response_time || {};
  cards.push(checkCard('Server Response Time', rt.status,
    rt.value_ms + ' ms',
    rt.recommendation));

  const ps = p.page_size || {};
  cards.push(checkCard('HTML Page Size', ps.status,
    ps.html_size_kb + ' KB',
    ps.recommendation));

  const res = p.resources || {};
  cards.push(checkCard('Script Loading', res.status,
    `${res.total_scripts} scripts | ${res.async_or_defer_scripts} async/defer | ${res.blocking_scripts} blocking`,
    res.recommendation));

  const rh = p.resource_hints || {};
  cards.push(checkCard('Resource Hints', rh.status,
    `Preload: ${rh.preload} | Prefetch: ${rh.prefetch} | Preconnect: ${rh.preconnect}`,
    rh.recommendation));

  const io = p.image_optimization || {};
  cards.push(checkCard('Image Optimization', io.status,
    `${io.lazy_loaded} of ${io.total_images} images use lazy load | ${io.webp_format} WebP`,
    io.recommendation));

  const comp = p.compression || {};
  cards.push(checkCard('Compression', comp.status,
    `Encoding: ${comp.encoding || 'none'}`,
    comp.recommendation));

  grid.innerHTML = cards.join('');
}

/* ── Content Analysis ────────────────────────────────────── */
function renderContent(c) {
  const grid = $('contentChecks');
  const cards = [];

  const cl = c.content_length || {};
  cards.push(checkCard('Content Length', cl.status,
    `${cl.word_count} words / ${cl.character_count} characters`,
    cl.recommendation));

  const rd = c.readability || {};
  cards.push(checkCard('Readability', rd.status,
    `Flesch: ${rd.flesch_reading_ease ?? '—'} | Grade: ${rd.flesch_kincaid_grade ?? '—'} | Fog: ${rd.gunning_fog_index ?? '—'}`,
    rd.recommendation));

  const kw = c.keywords || {};
  const kwDetail = kw.top_keywords && kw.top_keywords.length
    ? '<ul>' + kw.top_keywords.slice(0, 8).map(k =>
        `<li><b>${esc(k.word)}</b> — ${k.count}x (${k.density}%)</li>`
      ).join('') + '</ul>'
    : '';
  cards.push(checkCard('Top Keywords', kw.status,
    `${kw.total_words} total words analyzed`,
    kw.recommendation,
    kwDetail));

  const hh = c.heading_hierarchy || {};
  cards.push(checkCard('Heading Hierarchy', hh.status,
    hh.order && hh.order.length ? hh.order.join(' → ') : 'No headings',
    hh.recommendation,
    hh.issues && hh.issues.length
      ? '<ul>' + hh.issues.map(i => `<li>${esc(i)}</li>`).join('') + '</ul>'
      : ''));

  grid.innerHTML = cards.join('');
}

/* ── Social Meta ─────────────────────────────────────────── */
function renderSocial(s) {
  const grid = $('socialChecks');
  const cards = [];

  const og = s.open_graph || {};
  const ogDetail = og.tags
    ? '<ul>' + Object.entries(og.tags).map(([k, v]) =>
        `<li><b>${esc(k)}</b>: ${esc(v.substring(0, 80))}</li>`
      ).join('') + '</ul>'
    : '';
  cards.push(checkCard('Open Graph Tags', og.status,
    og.missing && og.missing.length ? `Missing: ${og.missing.join(', ')}` : 'All required tags present',
    og.recommendation,
    ogDetail));

  const tw = s.twitter_card || {};
  const twDetail = tw.tags
    ? '<ul>' + Object.entries(tw.tags).map(([k, v]) =>
        `<li><b>${esc(k)}</b>: ${esc(v.substring(0, 80))}</li>`
      ).join('') + '</ul>'
    : '';
  cards.push(checkCard('Twitter Card Tags', tw.status,
    tw.missing && tw.missing.length ? `Missing: ${tw.missing.join(', ')}` : 'All required tags present',
    tw.recommendation,
    twDetail));

  const fav = s.favicon || {};
  cards.push(checkCard('Favicon', fav.status,
    fav.href || 'Not found',
    fav.recommendation));

  const lang = s.language || {};
  cards.push(checkCard('Language Attribute', lang.status,
    lang.lang_attribute || 'Not set',
    lang.recommendation));

  grid.innerHTML = cards.join('');
}

/* ── Scoring Breakdown ───────────────────────────────────── */
function renderScoringBreakdown(scores) {
  const el = $('scoringBreakdown');
  const bd = scores.breakdown || {};

  const sections = [
    ['🔧 Technical SEO (30% weight)', bd.technical_checks],
    ['📄 On-Page SEO (30% weight)', bd.onpage_checks],
    ['⚡ Performance (20% weight)', bd.performance_checks],
    ['✍️ Content Quality (20% weight)', bd.content_checks],
  ];

  el.innerHTML = sections.map(([title, checks]) => {
    if (!checks) return '';
    return `
      <div class="breakdown-section">
        <h4>${title}</h4>
        ${checks.map(c => `
          <div class="check-row">
            <span class="check-pass ${c.passed ? 'pass' : 'fail'}">${c.passed ? '✅' : '❌'}</span>
            <span class="check-row-label">${esc(c.check)}</span>
            ${!c.passed ? `<span class="check-row-deduction">-${c.deduction} pts</span>` : ''}
          </div>
        `).join('')}
      </div>
    `;
  }).join('');
}

/* ── Tabs ────────────────────────────────────────────────── */
function showTab(name) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  event.target.classList.add('active');
  $('tab-' + name).classList.add('active');
}

/* ── Enter key support ───────────────────────────────────── */
$('urlInput').addEventListener('keydown', e => {
  if (e.key === 'Enter') startAnalysis();
});
