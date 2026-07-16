import json
import requests as http_requests
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt


def tip_api_proxy(request, path):
    """Server-side proxy to the TIP API. Keeps the API key secret."""
    url = f"{settings.TIP_API_URL}/{path}"
    if request.META.get('QUERY_STRING'):
        url += f"?{request.META['QUERY_STRING']}"
    headers = {
        'x-api-key': settings.TIP_API_TOKEN,
    }
    body = request.body if request.body else None
    try:
        resp = http_requests.request(
            method=request.method,
            url=url,
            headers=headers,
            data=body,
            timeout=30,
        )
        return JsonResponse(
            resp.json(),
            status=resp.status_code,
            json_dumps_params={'ensure_ascii': False},
        )
    except Exception as e:
        return JsonResponse(
            {'status': False, 'message': str(e)},
            status=502,
        )


def index(request):
    """TriangleIP Analytics Portal — single-page app with three tabs."""
    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TriangleIP Analytics Portal</title>
<link rel='stylesheet' href='/static/tip_design.css'>
<style>
  body { margin:0; background:var(--tip-bg, #f5f7fa); font-family:'Be Vietnam Pro',sans-serif; }
  .tip-page { max-width:1100px; margin:0 auto; padding:24px 20px 60px; }
  .tip-page-title { margin-bottom:20px; }

  /* Tab bar */
  .tip-tab-bar { display:flex; gap:0; border-bottom:2px solid var(--tip-border, #e0e4ea); margin-bottom:24px; }
  .tip-tab {
    padding:12px 28px; cursor:pointer; font-weight:600; font-size:15px;
    color:var(--tip-text-secondary, #6b7280); border-bottom:3px solid transparent;
    margin-bottom:-2px; transition:all .15s; user-select:none;
  }
  .tip-tab:hover { color:var(--tip-primary, #4f46e5); }
  .tip-tab.active { color:var(--tip-primary, #4f46e5); border-bottom-color:var(--tip-primary, #4f46e5); }

  /* Tab panels */
  .tip-tab-panel { display:none; }
  .tip-tab-panel.active { display:block; }

  /* Search row */
  .tip-search-row { display:flex; gap:12px; align-items:flex-start; margin-bottom:20px; }
  .tip-search-row input, .tip-search-row textarea {
    flex:1; padding:10px 14px; border:1px solid var(--tip-border, #e0e4ea);
    border-radius:8px; font-size:14px; font-family:inherit; outline:none;
    transition:border-color .15s;
  }
  .tip-search-row input:focus, .tip-search-row textarea:focus {
    border-color:var(--tip-primary, #4f46e5);
  }
  .tip-search-row textarea { min-height:120px; resize:vertical; }

  /* Autocomplete dropdown */
  .tip-autocomplete-wrap { position:relative; flex:1; }
  .tip-autocomplete-list {
    position:absolute; top:100%; left:0; right:0; z-index:100;
    background:#fff; border:1px solid var(--tip-border, #e0e4ea);
    border-radius:8px; max-height:220px; overflow-y:auto; box-shadow:0 4px 12px rgba(0,0,0,.1);
  }
  .tip-autocomplete-item {
    padding:10px 14px; cursor:pointer; font-size:14px;
    border-bottom:1px solid #f0f0f0;
  }
  .tip-autocomplete-item:last-child { border-bottom:none; }
  .tip-autocomplete-item:hover { background:var(--tip-primary, #4f46e5); color:#fff; }
  .tip-autocomplete-item small { display:block; color:var(--tip-text-secondary, #6b7280); font-size:12px; }
  .tip-autocomplete-item:hover small { color:rgba(255,255,255,.8); }

  /* Stats row */
  .tip-stats-row { display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:16px; margin-bottom:20px; }
  .tip-card-value { font-size:28px; font-weight:700; color:var(--tip-primary, #4f46e5); }
  .tip-card-label { font-size:13px; color:var(--tip-text-secondary, #6b7280); margin-top:4px; }

  /* Result card */
  .tip-result-card { margin-bottom:16px; }
  .tip-result-card h3 { margin:0 0 12px; font-size:16px; color:var(--tip-text, #111827); }

  /* GAU list */
  .tip-gau-item {
    display:flex; align-items:center; justify-content:space-between;
    padding:12px 16px; border-bottom:1px solid var(--tip-border, #e0e4ea);
  }
  .tip-gau-item:last-child { border-bottom:none; }
  .tip-gau-units { font-weight:600; font-size:14px; }
  .tip-gau-rating { font-size:13px; }

  /* Error card */
  .tip-error-card { border-left:4px solid #ef4444; }
  .tip-error-card .tip-card-value { color:#ef4444; font-size:16px; }

  /* Diagnostics */
  .tip-diagnostics details summary { cursor:pointer; font-weight:600; font-size:14px; color:var(--tip-text-secondary, #6b7280); }
  .tip-diagnostics table { font-size:13px; }
  .tip-diagnostics td { padding:4px 10px 4px 0; vertical-align:top; }
  .tip-diagnostics td:first-child { font-weight:600; white-space:nowrap; color:var(--tip-text-secondary, #6b7280); }

  /* Loading spinner */
  .tip-loading { display:inline-block; width:18px; height:18px; border:2px solid var(--tip-border, #e0e4ea);
    border-top-color:var(--tip-primary, #4f46e5); border-radius:50%; animation:tip-spin .6s linear infinite; margin-right:8px; vertical-align:middle; }
  @keyframes tip-spin { to { transform:rotate(360deg); } }

  /* Patent result detail */
  .tip-detail-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px 24px; }
  .tip-detail-item label { display:block; font-size:12px; color:var(--tip-text-secondary, #6b7280); margin-bottom:2px; text-transform:uppercase; letter-spacing:.5px; }
  .tip-detail-item span { font-size:15px; font-weight:500; color:var(--tip-text, #111827); }
</style>
</head>
<body>

<div class="tip-page">
  <h1 class="tip-page-title">TriangleIP Analytics Portal</h1>

  <!-- Tab Bar -->
  <div class="tip-tab-bar">
    <div class="tip-tab active" data-tab="patent" onclick="switchTab('patent')">Patent Lookup</div>
    <div class="tip-tab" data-tab="examiner" onclick="switchTab('examiner')">Examiner Analysis</div>
    <div class="tip-tab" data-tab="predictor" onclick="switchTab('predictor')">Art Unit Predictor</div>
  </div>

  <!-- ==================== PATENT LOOKUP TAB ==================== -->
  <div id="panel-patent" class="tip-tab-panel active">
    <div class="tip-search-row">
      <input type="text" id="patent-input" placeholder="Enter patent or application number (e.g. 16/687,273, US8623891, EP1514569A1)" autocomplete="off">
      <button class="tip-btn tip-btn-primary" onclick="searchPatent()">Search</button>
    </div>
    <div id="patent-suggestions" class="tip-autocomplete-wrap" style="display:none;position:absolute;"></div>
    <div id="patent-results"></div>
  </div>

  <!-- ==================== EXAMINER ANALYSIS TAB ==================== -->
  <div id="panel-examiner" class="tip-tab-panel">
    <div class="tip-search-row">
      <div class="tip-autocomplete-wrap">
        <input type="text" id="examiner-input" placeholder="Type examiner name (min 2 characters)" autocomplete="off" oninput="onExaminerInput(this.value)">
        <div id="examiner-dropdown" class="tip-autocomplete-list" style="display:none;"></div>
      </div>
      <button class="tip-btn tip-btn-primary" onclick="searchExaminer()">Analyze</button>
    </div>
    <div id="examiner-results"></div>
  </div>

  <!-- ==================== ART UNIT PREDICTOR TAB ==================== -->
  <div id="panel-predictor" class="tip-tab-panel">
    <div class="tip-search-row" style="flex-direction:column;">
      <textarea id="predictor-textarea" placeholder="Describe the invention in at least 50 words..."></textarea>
      <div style="display:flex;gap:12px;align-items:center;">
        <button class="tip-btn tip-btn-primary" onclick="predictGAU()">Predict Art Units</button>
        <span id="predictor-char-count" style="font-size:13px;color:var(--tip-text-secondary, #6b7280);">0 words</span>
      </div>
    </div>
    <div id="predictor-results"></div>
  </div>

  <!-- ==================== DIAGNOSTICS ==================== -->
  <div class="tip-card tip-diagnostics" style="margin-top:32px;">
    <details>
      <summary>Diagnostics</summary>
      <div style="margin-top:12px;">
        <table class="tip-table" style="width:100%;">
          <thead>
            <tr><th style="text-align:left;">Item</th><th style="text-align:left;">Value</th></tr>
          </thead>
          <tbody id="diag-body">
            <tr><td>Request</td><td>TriangleIP Analytics Portal — three-tab SPA for Patent Lookup, Examiner Analysis, and Art Unit Predictor</td></tr>
            <tr><td>Active Tab</td><td id="diag-tab">patent</td></tr>
            <tr><td>API Calls</td><td id="diag-calls">None yet</td></tr>
            <tr><td>Input Parameters</td><td id="diag-input">—</td></tr>
            <tr><td>Output Parameters</td><td id="diag-output">—</td></tr>
            <tr><td>Field Mapping</td><td id="diag-mapping">—</td></tr>
          </tbody>
        </table>
      </div>
    </details>
  </div>
</div>

<script>
// ===================== STATE =====================
let activeTab = 'patent';
let debounceTimer = null;

// ===================== TAB SWITCHING =====================
function switchTab(tab) {
  activeTab = tab;
  document.querySelectorAll('.tip-tab').forEach(t => t.classList.toggle('active', t.dataset.tab === tab));
  document.querySelectorAll('.tip-tab-panel').forEach(p => p.classList.toggle('active', p.id === 'panel-' + tab));
  document.getElementById('diag-tab').textContent = tab;
}

// ===================== DIAGNOSTICS =====================
function updateDiagnostics(calls, inputParams, outputParams, fieldMapping) {
  document.getElementById('diag-calls').textContent = calls || 'None yet';
  document.getElementById('diag-input').textContent = inputParams || '—';
  document.getElementById('diag-output').textContent = outputParams || '—';
  document.getElementById('diag-mapping').textContent = fieldMapping || '—';
}

// ===================== PATENT LOOKUP =====================
const patentInput = document.getElementById('patent-input');
let patentSuggestTimer = null;

patentInput.addEventListener('keydown', function(e) {
  if (e.key === 'Enter') { e.preventDefault(); searchPatent(); }
});

patentInput.addEventListener('input', function() {
  const q = this.value.trim();
  const wrap = document.getElementById('patent-suggestions');
  if (q.length < 5) { wrap.style.display = 'none'; wrap.innerHTML = ''; return; }
  clearTimeout(patentSuggestTimer);
  patentSuggestTimer = setTimeout(() => fetchPatentSuggestions(q), 300);
});

patentInput.addEventListener('blur', function() {
  setTimeout(() => { document.getElementById('patent-suggestions').style.display = 'none'; }, 200);
});

async function fetchPatentSuggestions(q) {
  const wrap = document.getElementById('patent-suggestions');
  try {
    const resp = await fetch('/tip-api/v1/patent-lookup/suggest?q=' + encodeURIComponent(q));
    const json = await resp.json();
    if (!json.status || !json.data || !json.data.results || json.data.results.length === 0) {
      wrap.style.display = 'none'; return;
    }
    wrap.innerHTML = '';
    wrap.style.display = 'block';
    wrap.style.position = 'relative';
    json.data.results.forEach(r => {
      const div = document.createElement('div');
      div.className = 'tip-autocomplete-item';
      div.innerHTML = '<strong>' + escHtml(r.display) + '</strong><small>' + escHtml(r.title || '') + '</small>';
      div.addEventListener('mousedown', function(e) {
        e.preventDefault();
        patentInput.value = r.display;
        wrap.style.display = 'none';
        searchPatent();
      });
      wrap.appendChild(div);
    });
  } catch(e) {
    wrap.style.display = 'none';
  }
}

async function searchPatent() {
  const query = patentInput.value.trim();
  if (!query) return;
  const container = document.getElementById('patent-results');
  container.innerHTML = '<div class="tip-card"><span class="tip-loading"></span> Searching...</div>';
  document.getElementById('patent-suggestions').style.display = 'none';

  try {
    const resp = await fetch('/tip-api/v1/patent-lookup/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: query })
    });
    const json = await resp.json();
    if (!json.status) {
      container.innerHTML = '<div class="tip-card tip-error-card"><div class="tip-card-value">Error</div><p>' + escHtml(json.message || 'Unknown error') + '</p></div>';
      updateDiagnostics('POST /tip-api/v1/patent-lookup/search', 'query: ' + query, 'status: false, message: ' + (json.message || ''), '—');
      return;
    }
    const s = json.data.result.summary;
    container.innerHTML = `
      <div class="tip-card tip-result-card">
        <h3>${escHtml(s.title || 'Untitled')}</h3>
        <div class="tip-detail-grid">
          <div class="tip-detail-item"><label>Application Number</label><span>${escHtml(s.application_number || '—')}</span></div>
          <div class="tip-detail-item"><label>Patent Number</label><span>${escHtml(s.patent_number || '—')}</span></div>
          <div class="tip-detail-item"><label>Status</label><span>${statusTag(s.status)}</span></div>
          <div class="tip-detail-item"><label>Filing Date</label><span>${escHtml(s.filing_date || '—')}</span></div>
          <div class="tip-detail-item"><label>Grant Date</label><span>${escHtml(s.grant_date || '—')}</span></div>
          <div class="tip-detail-item"><label>Examiner</label><span>${escHtml(s.examiner_name || '—')}</span></div>
          <div class="tip-detail-item"><label>Applicant</label><span>${escHtml(s.first_applicant_name || '—')}</span></div>
          <div class="tip-detail-item"><label>Inventor</label><span>${escHtml(s.first_inventor_name || '—')}</span></div>
          <div class="tip-detail-item"><label>GAU</label><span>${escHtml(s.group_art_unit || '—')}</span></div>
          <div class="tip-detail-item"><label>Class / Subclass</label><span>${escHtml(s.class_subclass || '—')}</span></div>
          <div class="tip-detail-item"><label>Application Type</label><span>${escHtml(s.application_type || '—')}</span></div>
          <div class="tip-detail-item"><label>Entity Status</label><span>${escHtml(s.entity_status || '—')}</span></div>
        </div>
      </div>`;

    const outputStr = 'data.result.summary.title=' + (s.title||'') +
      ', status=' + (s.status||'') + ', filing_date=' + (s.filing_date||'') +
      ', examiner_name=' + (s.examiner_name||'') + ', patent_number=' + (s.patent_number||'');
    updateDiagnostics(
      'POST /tip-api/v1/patent-lookup/search',
      'query: ' + query,
      outputStr,
      'data.result.summary.title → Title card; .status → Status tag; .filing_date → Filing Date; .examiner_name → Examiner; .patent_number → Patent Number; .first_applicant_name → Applicant; .first_inventor_name → Inventor; .group_art_unit → GAU; .class_subclass → Class/Subclass; .application_type → App Type; .entity_status → Entity Status'
    );
  } catch(e) {
    container.innerHTML = '<div class="tip-card tip-error-card"><div class="tip-card-value">Network Error</div><p>' + escHtml(e.message) + '</p></div>';
    updateDiagnostics('POST /tip-api/v1/patent-lookup/search', 'query: ' + query, 'Error: ' + e.message, '—');
  }
}

// ===================== EXAMINER ANALYSIS =====================
const examinerInput = document.getElementById('examiner-input');
const examinerDropdown = document.getElementById('examiner-dropdown');

examinerInput.addEventListener('keydown', function(e) {
  if (e.key === 'Enter') { e.preventDefault(); searchExaminer(); }
});

function onExaminerInput(val) {
  clearTimeout(debounceTimer);
  if (val.trim().length < 2) { examinerDropdown.style.display = 'none'; return; }
  debounceTimer = setTimeout(() => fetchExaminerSuggestions(val.trim()), 300);
}

examinerInput.addEventListener('blur', function() {
  setTimeout(() => { examinerDropdown.style.display = 'none'; }, 200);
});

async function fetchExaminerSuggestions(q) {
  try {
    const resp = await fetch('/tip-api/v1/examiner/suggest?q=' + encodeURIComponent(q));
    const json = await resp.json();
    if (!json.status || !json.data || json.data.length === 0) {
      examinerDropdown.style.display = 'none'; return;
    }
    examinerDropdown.innerHTML = '';
    json.data.forEach(item => {
      const div = document.createElement('div');
      div.className = 'tip-autocomplete-item';
      div.textContent = item.text;
      div.addEventListener('mousedown', function(e) {
        e.preventDefault();
        examinerInput.value = item.text;
        examinerDropdown.style.display = 'none';
        searchExaminer();
      });
      examinerDropdown.appendChild(div);
    });
    examinerDropdown.style.display = 'block';
  } catch(e) {
    examinerDropdown.style.display = 'none';
  }
}

async function searchExaminer() {
  const name = examinerInput.value.trim();
  if (!name) return;
  const container = document.getElementById('examiner-results');
  container.innerHTML = '<div class="tip-card"><span class="tip-loading"></span> Loading examiner data...</div>';
  examinerDropdown.style.display = 'none';

  try {
    const resp = await fetch('/tip-api/v1/examiner/overview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ examiner_name: name })
    });
    const json = await resp.json();
    if (!json.status) {
      container.innerHTML = '<div class="tip-card tip-error-card"><div class="tip-card-value">Error</div><p>' + escHtml(json.message || 'Unknown error') + '</p></div>';
      updateDiagnostics('POST /tip-api/v1/examiner/overview', 'examiner_name: ' + name, 'status: false, message: ' + (json.message || ''), '—');
      return;
    }
    const p = json.data.ex_rule.profile;
    const oa = json.data.ex_rule.oa;
    const pend = json.data.ex_rule.pendency;
    const totalApps = p.total;
    const grantRate = p.grant_rate_text + '%';
    const avgPend = pend.average;
    const avgOA = oa.average_oa;
    const experience = p.experience;
    const gau = p.gau;
    const appRange = p.app_range;

    container.innerHTML = `
      <div class="tip-card tip-result-card">
        <h3>${escHtml(p.name || name)}</h3>
        <div class="tip-stats-row">
          <div class="tip-card">
            <div class="tip-card-value">${totalApps}</div>
            <div class="tip-card-label">Total Applications</div>
          </div>
          <div class="tip-card">
            <div class="tip-card-value">${grantRate}</div>
            <div class="tip-card-label">Grant Rate</div>
          </div>
          <div class="tip-card">
            <div class="tip-card-value">${avgPend}</div>
            <div class="tip-card-label">Avg Pendency</div>
          </div>
          <div class="tip-card">
            <div class="tip-card-value">${avgOA}</div>
            <div class="tip-card-label">Avg Office Actions</div>
          </div>
          <div class="tip-card">
            <div class="tip-card-value">${experience} yrs</div>
            <div class="tip-card-label">Experience</div>
          </div>
        </div>
        <div class="tip-detail-grid">
          <div class="tip-detail-item"><label>Group Art Units</label><span>${escHtml(gau || '—')}</span></div>
          <div class="tip-detail-item"><label>Application Range</label><span>${escHtml(appRange || '—')}</span></div>
          <div class="tip-detail-item"><label>Granted</label><span>${escHtml(String(p.granted))}</span></div>
          <div class="tip-detail-item"><label>Shortest Pendency</label><span>${escHtml(pend.shortest)}</span></div>
          <div class="tip-detail-item"><label>Longest Pendency</label><span>${escHtml(pend.longest)}</span></div>
          <div class="tip-detail-item"><label>Least / Most OA</label><span>${oa.least_oa} / ${oa.most_oa}</span></div>
        </div>
      </div>`;

    const outputStr = 'data.ex_rule.profile.total=' + totalApps +
      ', grant_rate_text=' + p.grant_rate_text +
      ', pendency.average=' + avgPend +
      ', oa.average_oa=' + avgOA +
      ', profile.experience=' + experience;
    updateDiagnostics(
      'POST /tip-api/v1/examiner/overview',
      'examiner_name: ' + name,
      outputStr,
      'data.ex_rule.profile.total → Total Applications card; .grant_rate_text → Grant Rate card; .pendency.average → Avg Pendency card; .oa.average_oa → Avg Office Actions card; .profile.experience → Experience card; .profile.gau → GAU detail; .pendency.shortest/longest → Pendency range'
    );
  } catch(e) {
    container.innerHTML = '<div class="tip-card tip-error-card"><div class="tip-card-value">Network Error</div><p>' + escHtml(e.message) + '</p></div>';
    updateDiagnostics('POST /tip-api/v1/examiner/overview', 'examiner_name: ' + name, 'Error: ' + e.message, '—');
  }
}

// ===================== ART UNIT PREDICTOR =====================
const predictorTextarea = document.getElementById('predictor-textarea');
const charCount = document.getElementById('predictor-char-count');

predictorTextarea.addEventListener('input', function() {
  const words = this.value.trim().split(/\\s+/).filter(w => w.length > 0).length;
  charCount.textContent = words + ' word' + (words !== 1 ? 's' : '');
});

async function predictGAU() {
  const text = predictorTextarea.value.trim();
  if (text.split(/\\s+/).filter(w => w.length > 0).length < 50) {
    document.getElementById('predictor-results').innerHTML =
      '<div class="tip-card tip-error-card"><div class="tip-card-value">Input Too Short</div><p>Please provide at least 50 words describing the invention.</p></div>';
    return;
  }
  const container = document.getElementById('predictor-results');
  container.innerHTML = '<div class="tip-card"><span class="tip-loading"></span> Predicting group art units...</div>';

  try {
    const formData = new FormData();
    formData.append('data_text', text);
    formData.append('type', 'gau');

    const resp = await fetch('/tip-api/v1/predictor/predict', {
      method: 'POST',
      body: formData
    });
    const json = await resp.json();
    if (!json.status) {
      container.innerHTML = '<div class="tip-card tip-error-card"><div class="tip-card-value">Error</div><p>' + escHtml(json.message || 'Unknown error') + '</p></div>';
      updateDiagnostics('POST /tip-api/v1/predictor/predict (multipart)', 'data_text: [' + text.length + ' chars], type: gau', 'status: false, message: ' + (json.message || ''), '—');
      return;
    }

    const ratings = json.data.rating || [];
    const allowance = json.data.allowance || [];
    const gauTitles = json.data.gau_titles || {};
    const sigTerms = json.data.significant_terms || {};

    let ratingsHtml = '';
    if (ratings.length > 0) {
      ratingsHtml = '<div class="tip-card tip-result-card"><h3>Predicted Group Art Units by Confidence Rating</h3>';
      ratings.forEach(r => {
        const ratingNum = parseInt(r.rating);
        let tagClass = 'tip-tag-default';
        if (ratingNum >= 5) tagClass = 'tip-tag-success';
        else if (ratingNum >= 3) tagClass = 'tip-tag-warning';
        else tagClass = 'tip-tag-error';
        ratingsHtml += '<div class="tip-gau-item"><div><span class="tip-gau-units">' + escHtml(r.group_art_units) + '</span>';
        // Show titles for each GAU
        const units = r.group_art_units.split(',').map(u => u.trim());
        units.forEach(u => {
          if (gauTitles[u]) {
            ratingsHtml += ' <span class="tip-tag tip-tag-default" style="margin-left:6px;">' + escHtml(u) + ': ' + escHtml(gauTitles[u]) + '</span>';
          }
        });
        ratingsHtml += '</div><div><span class="tip-tag ' + tagClass + '">Rating: ' + escHtml(r.rating) + '/5</span></div></div>';
      });
      ratingsHtml += '</div>';
    }

    let allowanceHtml = '';
    if (allowance.length > 0) {
      allowanceHtml = '<div class="tip-card tip-result-card"><h3>Allowance Rates by Art Unit</h3><div class="tip-table-wrap"><table class="tip-table"><thead><tr><th>Art Unit</th><th>Class</th><th>Allowance Rate</th></tr></thead><tbody>';
      allowance.forEach(a => {
        const rate = parseFloat(a.allowance_rate);
        let tagClass = 'tip-tag-success';
        if (rate < 50) tagClass = 'tip-tag-error';
        else if (rate < 70) tagClass = 'tip-tag-warning';
        allowanceHtml += '<tr><td>' + escHtml(a.group_art) + '</td><td>' + escHtml(a.class || '—') + '</td><td><span class="tip-tag ' + tagClass + '">' + a.allowance_rate + '%</span></td></tr>';
      });
      allowanceHtml += '</tbody></table></div></div>';
    }

    let termsHtml = '';
    if (sigTerms.term_gau_map) {
      const allTerms = Object.keys(sigTerms.term_gau_map);
      if (allTerms.length > 0) {
        termsHtml = '<div class="tip-card tip-result-card"><h3>Significant Terms</h3><div style="display:flex;flex-wrap:wrap;gap:8px;">';
        allTerms.slice(0, 30).forEach(term => {
          termsHtml += '<span class="tip-tag tip-tag-primary">' + escHtml(term) + '</span>';
        });
        if (allTerms.length > 30) termsHtml += '<span class="tip-tag tip-tag-default">+' + (allTerms.length - 30) + ' more</span>';
        termsHtml += '</div></div>';
      }
    }

    container.innerHTML = ratingsHtml + allowanceHtml + termsHtml;

    const outputStr = 'data.rating.length=' + ratings.length +
      ', data.allowance.length=' + allowance.length +
      ', data.gau_titles keys=' + Object.keys(gauTitles).join(',') +
      ', data.significant_terms.term_gau_map keys=' + (sigTerms.term_gau_map ? Object.keys(sigTerms.term_gau_map).length : 0);
    updateDiagnostics(
      'POST /tip-api/v1/predictor/predict (multipart/form-data)',
      'data_text: [' + text.length + ' chars], type: gau',
      outputStr,
      'data.rating[].group_art_units → GAU list; .rating → confidence tag; data.allowance[].group_art → Art Unit col; .allowance_rate → rate tag; data.gau_titles → GAU title badges; data.significant_terms.term_gau_map → term tags'
    );
  } catch(e) {
    container.innerHTML = '<div class="tip-card tip-error-card"><div class="tip-card-value">Network Error</div><p>' + escHtml(e.message) + '</p></div>';
    updateDiagnostics('POST /tip-api/v1/predictor/predict (multipart)', 'data_text: [' + text.length + ' chars], type: gau', 'Error: ' + e.message, '—');
  }
}

// ===================== HELPERS =====================
function escHtml(str) {
  if (str === null || str === undefined) return '';
  const div = document.createElement('div');
  div.textContent = String(str);
  return div.innerHTML;
}

function statusTag(status) {
  if (!status) return '<span class="tip-tag tip-tag-default">Unknown</span>';
  const s = status.toLowerCase();
  if (s.includes('patent')) return '<span class="tip-tag tip-tag-success">' + escHtml(status) + '</span>';
  if (s.includes('pend') || s.includes('allow')) return '<span class="tip-tag tip-tag-primary">' + escHtml(status) + '</span>';
  if (s.includes('abandon')) return '<span class="tip-tag tip-tag-error">' + escHtml(status) + '</span>';
  if (s.includes('expir')) return '<span class="tip-tag tip-tag-warning">' + escHtml(status) + '</span>';
  return '<span class="tip-tag tip-tag-default">' + escHtml(status) + '</span>';
}
</script>
</body>
</html>"""
    return HttpResponse(html, content_type='text/html')
