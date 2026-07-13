/* ============================================================
   MSME Financial Health Card — Application Logic (v2)
   ============================================================ */

const API_BASE = 'http://localhost:8000/api';

// Chart instances
let radarChart = null;
let revenueChart = null;
let cashFlowChart = null;
let upiChart = null;
let employeesChart = null;

// ── Theme Management ───────────────────────────────────────────
function initTheme() {
  const toggleBtn = document.getElementById('theme-toggle');
  const currentTheme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', currentTheme);

  toggleBtn.addEventListener('click', () => {
    let theme = document.documentElement.getAttribute('data-theme');
    let newTheme = theme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    
    // Re-render radar chart if it exists so colors update
    if (radarChart) {
      Chart.defaults.color = newTheme === 'dark' ? '#94a3b8' : '#64748b';
      radarChart.update();
    }
  });
}

// ── Chart.js Global Config ─────────────────────────────────────
const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
Chart.defaults.color = isDark ? '#94a3b8' : '#64748b';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 11;
Chart.defaults.plugins.legend.labels.usePointStyle = true;
Chart.defaults.plugins.legend.labels.pointStyleWidth = 8;

// ── Utilities ──────────────────────────────────────────────────
function formatCurrencyINR(amount) {
  if (amount >= 10000000) return '₹' + (amount / 10000000).toFixed(1) + ' Cr';
  if (amount >= 100000) return '₹' + (amount / 100000).toFixed(1) + ' L';
  return '₹' + amount.toLocaleString('en-IN');
}

function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function formatEngineName(key) {
  const map = {
    'triangulation': 'Triangulation Engine',
    'cash_flow': 'Cash Flow Engine',
    'fraud_risk': 'Fraud & Risk Engine'
  };
  return map[key] || key;
}

// ── Multi-Step Loading ─────────────────────────────────────────
async function simulateLoadingSteps() {
  const overlay = document.getElementById('loading-overlay');
  const textEl = document.getElementById('loading-text');
  overlay.classList.add('active');
  
  const steps = [
    "Fetching GST returns...",
    "Connecting to Account Aggregator...",
    "Analyzing UPI transaction patterns...",
    "Checking Bureau & EPFO compliance...",
    "Running 3-Engine AI Model...",
    "Generating XAI Insights..."
  ];

  for (let i = 0; i < steps.length; i++) {
    textEl.textContent = steps[i];
    await delay(700); // Wait 700ms between steps
  }
}

function hideLoading() {
  document.getElementById('loading-overlay').classList.remove('active');
}

// ── Initialization & Landing Page ──────────────────────────────
async function init() {
  initTheme();

  // Load demo profiles
  try {
    const res = await fetch(`${API_BASE}/profiles`);
    const profiles = await res.json();
    const select = document.getElementById('demo-profile');
    profiles.forEach(p => {
      const opt = document.createElement('option');
      opt.value = p.gstin;
      opt.textContent = `${p.business_name} (${p.gstin})`;
      select.appendChild(opt);
    });

    select.addEventListener('change', (e) => {
      if (e.target.value) {
        document.getElementById('gstin-input').value = e.target.value;
      }
    });
  } catch (err) {
    console.warn("Failed to load demo profiles", err);
  }

  // Handle Form Submit
  document.getElementById('evaluation-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const gstin = document.getElementById('gstin-input').value.trim();
    if (!gstin) return;

    // Start multi-step loading animation in background
    const loadingPromise = simulateLoadingSteps();
    
    try {
      // Actually evaluate
      const res = await fetch(`${API_BASE}/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gstin: gstin,
          pan: document.getElementById('pan-input').value.trim(),
          udyam_id: document.getElementById('udyam-input').value.trim()
        })
      });
      
      if (!res.ok) throw new Error("Evaluation failed");
      const data = await res.json();
      
      // Wait for loading animation to finish to make it look cool
      await loadingPromise;
      hideLoading();

      // Transition to dashboard
      document.getElementById('landing-view').classList.remove('active');
      document.getElementById('dashboard-view').style.display = 'block';
      setTimeout(() => { document.getElementById('dashboard-view').style.opacity = '1'; }, 50);

      renderDashboard(data);
      loadHistory(gstin);

    } catch (err) {
      hideLoading();
      alert("Error generating health card: " + err.message);
    }
  });

  // Handle "New Evaluation" button
  document.getElementById('btn-new-eval').addEventListener('click', () => {
    document.getElementById('dashboard-view').style.display = 'none';
    document.getElementById('landing-view').classList.add('active');
    document.getElementById('evaluation-form').reset();
  });
}

// ── Master Render ──────────────────────────────────────────────
function renderDashboard(data) {
  renderProfileInfo(data.profile);
  renderHealthScore(data.scores.composite_score, data.scores.grade);
  renderCreditRecommendation(data.scores.decision, data.scores.cmr_equivalent);
  renderEngineBars(data.scores.engine_scores);
  renderRadarChart(data.scores.engine_scores);
  renderDataSourceCards(data.data_sources);
  renderTrends(data.trends);
  renderAIInsights(data.ai_insights);
  renderRisksAndStrengths(data.risks, data.strengths);
  renderEcosystemStatus(data.ecosystem_status);
}

// ── 1. Profile Info ────────────────────────────────────────────
function renderProfileInfo(profile) {
  const el = document.getElementById('profile-info');
  
  let cmrBadge = '';
  if (profile.bureau_cmr === -1) {
    cmrBadge = `<span class="badge badge-warning" style="margin-left: 12px;">NTC (New to Credit)</span>`;
  } else {
    cmrBadge = `<span class="badge badge-info" style="margin-left: 12px;">CMR-${profile.bureau_cmr}</span>`;
  }

  el.innerHTML = `
    <div class="card profile-banner animate-fade-in-up">
      <div style="display:flex; align-items:center;">
        <div class="profile-name">${profile.business_name}</div>
        ${cmrBadge}
      </div>
      <div class="profile-sector-badge">
        <span>🏭</span> ${profile.sector} · ${profile.entity_type}
      </div>
      <div class="profile-details">
        <div class="profile-detail-item">
          <span class="label">GSTIN</span>
          <span class="value">${profile.gstin}</span>
        </div>
        ${profile.pan ? `
        <div class="profile-detail-item">
          <span class="label">PAN</span>
          <span class="value">${profile.pan}</span>
        </div>` : ''}
        ${profile.udyam_id ? `
        <div class="profile-detail-item">
          <span class="label">Udyam</span>
          <span class="value">${profile.udyam_id}</span>
        </div>` : ''}
        <div class="profile-detail-item">
          <span class="label">Location</span>
          <span class="value">${profile.city}, ${profile.state}</span>
        </div>
        <div class="profile-detail-item">
          <span class="label">Annual Revenue</span>
          <span class="value">${formatCurrencyINR(profile.annual_revenue_estimate)}</span>
        </div>
      </div>
    </div>
  `;
}

// ── 2. Health Score Gauge ──────────────────────────────────────
function renderHealthScore(score, grade) {
  const el = document.getElementById('health-score');
  const radius = 90;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  el.innerHTML = `
    <div class="card score-section animate-fade-in-up delay-1">
      <div class="card-header">
        <div class="icon">📊</div>
        <h3>Financial Health Score</h3>
      </div>
      <div class="gauge-container">
        <svg class="gauge-svg" viewBox="0 0 200 200">
          <defs>
            <linearGradient id="gaugeGradient" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" style="stop-color:#ef4444"/>
              <stop offset="50%" style="stop-color:#f59e0b"/>
              <stop offset="100%" style="stop-color:#10b981"/>
            </linearGradient>
          </defs>
          <circle class="gauge-bg" cx="100" cy="100" r="${radius}"/>
          <circle class="gauge-fill" cx="100" cy="100" r="${radius}"
            stroke-dasharray="${circumference}"
            stroke-dashoffset="${circumference}"
            style="stroke-dashoffset: ${circumference};"/>
        </svg>
        <div class="gauge-center">
          <div class="gauge-score" id="gauge-score-num">${Math.round(score)}</div>
          <div class="gauge-label">out of 100</div>
        </div>
      </div>
      <div style="text-align:center;">
        <div class="grade-badge grade-${grade}" style="margin: 0 auto;">${grade}</div>
        <div style="font-size:0.75rem; color:var(--text-muted); margin-top:8px;">Overall Grade</div>
      </div>
    </div>
  `;

  // Animate gauge fill
  requestAnimationFrame(() => {
    setTimeout(() => {
      const gaugeFill = el.querySelector('.gauge-fill');
      if(gaugeFill) gaugeFill.style.strokeDashoffset = offset;
    }, 100);
  });
}

// ── 3. Credit Recommendation ───────────────────────────────────
function renderCreditRecommendation(decision, cmr) {
  const el = document.getElementById('credit-recommendation');
  
  let decisionBadge = '';
  if (decision === 'APPROVED') decisionBadge = `<span class="badge badge-success">APPROVED</span>`;
  else if (decision === 'REJECTED') decisionBadge = `<span class="badge badge-danger">REJECTED</span>`;
  else decisionBadge = `<span class="badge badge-warning">MANUAL REVIEW</span>`;

  el.innerHTML = `
    <div class="card credit-card animate-fade-in-up delay-2">
      <div class="card-header">
        <div class="icon">💳</div>
        <h3>Credit Decision</h3>
      </div>
      <div class="credit-range" style="margin-bottom: 12px;">
        ${decisionBadge}
      </div>
      <div class="credit-meta">
        <div class="credit-meta-item">
          <span class="label">Bureau Equivalent</span>
          <span class="value">CMR-${cmr}</span>
        </div>
      </div>
    </div>
  `;
}

// ── 4. Engine Bars (Replaces Pillar Scores) ────────────────────
function renderEngineBars(engineScores) {
  const el = document.getElementById('engine-bars');
  if (!el || !engineScores) return;

  let html = '';
  Object.entries(engineScores).forEach(([key, value], i) => {
    let quality = 'excellent';
    if (value < 50) quality = 'poor';
    else if (value < 70) quality = 'average';
    else if (value < 85) quality = 'good';

    html += `
      <div class="engine-bar-container animate-fade-in-up delay-${i + 1}">
        <div class="engine-bar-header">
          <span class="engine-name">${formatEngineName(key)}</span>
          <span class="engine-score">${Math.round(value)}/100</span>
        </div>
        <div class="engine-bar-track">
          <div class="engine-bar-fill ${quality}" data-width="${value}"></div>
        </div>
      </div>
    `;
  });
  el.innerHTML = html;

  setTimeout(() => {
    el.querySelectorAll('.engine-bar-fill').forEach(bar => {
      bar.style.width = bar.dataset.width + '%';
    });
  }, 300);
}

// ── 5. Radar Chart ─────────────────────────────────────────────
function renderRadarChart(engineScores) {
  const canvas = document.getElementById('radar-canvas');
  if (!canvas || !engineScores) return;

  if (radarChart) radarChart.destroy();

  const labels = Object.keys(engineScores).map(formatEngineName);
  const values = Object.values(engineScores).map(v => Math.round(v));
  
  const themeAccent = getComputedStyle(document.documentElement).getPropertyValue('--accent-blue').trim() || '#3b82f6';
  const themeBg = document.documentElement.getAttribute('data-theme') === 'dark' ? 'rgba(96, 165, 250, 0.15)' : 'rgba(59, 130, 246, 0.1)';

  radarChart = new Chart(canvas, {
    type: 'radar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Engine Score',
        data: values,
        backgroundColor: themeBg,
        borderColor: themeAccent,
        borderWidth: 2,
        pointBackgroundColor: themeAccent,
        pointBorderColor: '#fff',
        pointRadius: 4,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        r: {
          beginAtZero: true, max: 100,
          ticks: { stepSize: 20, display: false },
          pointLabels: { font: { size: 11, weight: '600' } }
        }
      }
    }
  });
}

// ── 6. AI Insights (Structured) ────────────────────────────────
function renderAIInsights(ai) {
  const badgeEl = document.getElementById('ai-decision-badge');
  if (badgeEl) {
    badgeEl.textContent = ai.decision;
    badgeEl.className = `badge badge-${ai.decision === 'APPROVED' ? 'success' : ai.decision === 'REJECTED' ? 'danger' : 'warning'}`;
  }

  const el = document.getElementById('ai-insights-content');
  if (!el || !ai) return;

  let factorsHtml = '';
  if (ai.approval_factors && ai.approval_factors.length) {
    factorsHtml = `
      <div class="ai-subsection">
        <h4 style="color:var(--color-positive)">🟢 Key Approval Factors</h4>
        <ul>${ai.approval_factors.map(r => `<li>${r}</li>`).join('')}</ul>
      </div>
    `;
  }

  let rejectionHtml = '';
  if (ai.rejection_reasons && ai.rejection_reasons.length) {
    rejectionHtml = `
      <div class="ai-subsection">
        <h4 style="color:var(--color-danger)">🔴 Rejection Reasons / Risks</h4>
        <ul>${ai.rejection_reasons.map(r => `<li>${r}</li>`).join('')}</ul>
      </div>
    `;
  }

  let recsHtml = '';
  if (ai.recommendations && ai.recommendations.length) {
    recsHtml = `
      <div class="ai-subsection">
        <h4 style="color:var(--color-info)">💡 Recommendations</h4>
        <ul>${ai.recommendations.map(r => `<li>${r}</li>`).join('')}</ul>
      </div>
    `;
  }

  el.innerHTML = `
    <div style="font-size: 1rem; font-weight: 600; margin-bottom: var(--space-md); color: var(--text-primary);">
      ${ai.summary}
    </div>
    <div class="ai-credit-box" style="margin-bottom: var(--space-md);">
      <strong>Narrative:</strong> ${ai.credit_narrative}
    </div>
    ${factorsHtml}
    ${rejectionHtml}
    ${recsHtml}
  `;
}

// ── 7. History Panel ───────────────────────────────────────────
async function loadHistory(gstin) {
  const el = document.getElementById('history-timeline');
  if (!el) return;
  
  try {
    const res = await fetch(`${API_BASE}/history/${gstin}`);
    if (!res.ok) throw new Error("Failed to fetch history");
    const history = await res.json();
    
    if (history.length === 0) {
      el.innerHTML = `<div style="color:var(--text-muted); font-size:0.8rem;">No previous evaluations found.</div>`;
      return;
    }
    
    el.innerHTML = history.map((item, idx) => {
      const d = new Date(item.evaluation_date);
      const dateStr = d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
      return `
        <div class="history-item ${item.is_valid ? 'active' : ''}">
          <div class="history-date">${dateStr} ${item.is_valid ? '<span class="history-badge">Valid Cache</span>' : ''}</div>
          <div class="history-score">${Math.round(item.composite_score)} (${item.grade}) — ${item.decision}</div>
        </div>
      `;
    }).join('');
    
  } catch(err) {
    console.error("History error", err);
    el.innerHTML = `<div style="color:var(--text-muted); font-size:0.8rem;">Error loading history.</div>`;
  }
}

// ── Keep existing functions for Risks, Trends, Ecosystem... ────
function renderRisksAndStrengths(risks, strengths) {
  const risksEl = document.getElementById('risks-list');
  const strengthsEl = document.getElementById('strengths-list');
  if (!risksEl || !strengthsEl) return;

  risksEl.innerHTML = risks.map((r, i) => `
    <div class="card risk-strength-card risk severity-${r.severity} animate-fade-in-up delay-${i}">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span class="risk-strength-title">⚠️ ${r.title}</span>
        <span class="badge badge-danger">${r.severity}</span>
      </div>
      <div class="risk-strength-desc">${r.description}</div>
    </div>
  `).join('');

  strengthsEl.innerHTML = strengths.map((s, i) => `
    <div class="card risk-strength-card strength animate-fade-in-up delay-${i}">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span class="risk-strength-title">✅ ${s.title}</span>
        <span class="badge badge-success">${s.severity}</span>
      </div>
      <div class="risk-strength-desc">${s.description}</div>
    </div>
  `).join('');
}

function renderDataSourceCards(sources) {
  const el = document.getElementById('data-sources-grid');
  if (!el) return;
  const config = {
    gst: { icon: '📋', title: 'GST Returns', stat: d => `${d.months_available}mo`, detail: d => `Avg ₹${(d.avg_monthly_revenue/100000).toFixed(1)}L` },
    upi: { icon: '📱', title: 'UPI Txn', stat: d => d.total_transactions.toLocaleString('en-IN'), detail: d => `Avg ${formatCurrencyINR(d.avg_monthly_inward)}` },
    aa: { icon: '🏦', title: 'Bank AA', stat: d => d.bank_name, detail: d => `Avg Bal: ${formatCurrencyINR(d.avg_balance)}` },
    epfo: { icon: '👥', title: 'EPFO', stat: d => `${d.current_employees} emp`, detail: d => `${d.compliance_rate}% compliance` }
  };
  let html = '';
  Object.entries(config).forEach(([key, cfg], i) => {
    if (!sources[key]) return;
    html += `
      <div class="card data-source-card animate-fade-in-up delay-${i}">
        <div class="data-source-icon ${key}">${cfg.icon}</div>
        <div class="data-source-title">${cfg.title}</div>
        <div class="data-source-stat">${cfg.stat(sources[key])}</div>
        <div class="data-source-detail">${cfg.detail(sources[key])}</div>
      </div>
    `;
  });
  el.innerHTML = html;
}

function renderTrends(trends) {
  renderRevenueChart(trends.revenue);
  renderCashFlowChart(trends.cash_flow);
  renderUPIChart(trends.upi_volume);
  renderEmployeesChart(trends.employees);
}

function createChartScales(yCallback) {
  return {
    x: { grid: { color: 'rgba(100, 116, 139, 0.1)', drawBorder: false }, ticks: { color: '#64748b' } },
    y: { grid: { color: 'rgba(100, 116, 139, 0.1)', drawBorder: false }, ticks: { color: '#64748b', callback: yCallback } }
  };
}

function renderRevenueChart(data) {
  const canvas = document.getElementById('revenue-chart');
  if (!canvas || !data) return;
  if (revenueChart) revenueChart.destroy();
  revenueChart = new Chart(canvas, {
    type: 'line',
    data: { labels: data.map(d => d.month), datasets: [{ label: 'Revenue', data: data.map(d => d.value), borderColor: '#3b82f6', tension: 0.4 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: createChartScales(v => formatCurrencyINR(v)) }
  });
}
function renderCashFlowChart(data) {
  const canvas = document.getElementById('cashflow-chart');
  if (!canvas || !data) return;
  if (cashFlowChart) cashFlowChart.destroy();
  cashFlowChart = new Chart(canvas, {
    type: 'line',
    data: { labels: data.map(d => d.month), datasets: [{ label: 'Inflow', data: data.map(d => d.inflow), borderColor: '#10b981', tension: 0.4 }, { label: 'Outflow', data: data.map(d => d.outflow), borderColor: '#f43f5e', tension: 0.4 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: createChartScales(v => formatCurrencyINR(v)) }
  });
}
function renderUPIChart(data) {
  const canvas = document.getElementById('upi-chart');
  if (!canvas || !data) return;
  if (upiChart) upiChart.destroy();
  upiChart = new Chart(canvas, {
    type: 'bar',
    data: { labels: data.map(d => d.month), datasets: [{ label: 'UPI Volume', data: data.map(d => d.amount), backgroundColor: '#06b6d4' }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: createChartScales(v => formatCurrencyINR(v)) }
  });
}
function renderEmployeesChart(data) {
  const canvas = document.getElementById('employees-chart');
  if (!canvas || !data) return;
  if (employeesChart) employeesChart.destroy();
  employeesChart = new Chart(canvas, {
    type: 'line',
    data: { labels: data.map(d => d.quarter), datasets: [{ label: 'Employees', data: data.map(d => d.count), borderColor: '#8b5cf6', tension: 0.4 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: createChartScales(v => v) }
  });
}

function renderEcosystemStatus(ecosystem) {
  const el = document.getElementById('ecosystem-grid');
  if (!el || !ecosystem) return;
  const config = {
    uli: { icon: '🔗', name: 'ULI', status: d => d.status, detail: d => `Last Sync: ${d.last_sync}` },
    ocen: { icon: '🌐', name: 'OCEN', status: d => d.status, detail: d => `Readiness: ${d.readiness_score}%` },
    aa: { icon: '🛡️', name: 'AA', status: d => d.status, detail: d => `Consent: ${d.consent_status}` }
  };
  let html = '';
  Object.entries(config).forEach(([key, cfg], i) => {
    if (!ecosystem[key]) return;
    const stat = cfg.status(ecosystem[key]);
    const badgeClass = stat === 'ready' ? 'badge-warning' : (stat === 'active' ? 'badge-success' : 'badge-danger');
    html += `
      <div class="card ecosystem-card animate-fade-in-up delay-${i}">
        <div class="ecosystem-icon">${cfg.icon}</div>
        <div class="ecosystem-name">${cfg.name}</div>
        <div class="badge ${badgeClass}" style="margin: 8px 0;">${stat}</div>
        <div class="ecosystem-detail">${cfg.detail(ecosystem[key])}</div>
      </div>
    `;
  });
  el.innerHTML = html;
}

// ── Kick off ───────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', init);
