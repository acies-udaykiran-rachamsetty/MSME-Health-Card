/* ============================================================
   MSME Financial Health Card — Application Logic
   ============================================================ */

const API_BASE = 'http://localhost:8000/api';

// Chart instances (for cleanup on re-render)
let radarChart = null;
let revenueChart = null;
let cashFlowChart = null;
let upiChart = null;
let employeesChart = null;

// ── Chart.js Global Config ─────────────────────────────────────
Chart.defaults.color = '#94a3b8';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 11;
Chart.defaults.plugins.legend.labels.usePointStyle = true;
Chart.defaults.plugins.legend.labels.pointStyleWidth = 8;
Chart.defaults.plugins.legend.labels.padding = 16;

// ── Utility: Indian Currency Format ────────────────────────────
function formatCurrencyINR(amount) {
  if (amount >= 10000000) {
    return '₹' + (amount / 10000000).toFixed(1) + ' Cr';
  } else if (amount >= 100000) {
    return '₹' + (amount / 100000).toFixed(1) + ' Lakh';
  } else {
    return '₹' + amount.toLocaleString('en-IN');
  }
}

function formatCurrencyFull(amount) {
  return '₹' + amount.toLocaleString('en-IN');
}

// ── Utility: Animate Counter ───────────────────────────────────
function animateCounter(element, target, duration = 1500, prefix = '', suffix = '') {
  let start = 0;
  const startTime = performance.now();

  function update(currentTime) {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);
    // easeOutExpo
    const eased = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
    const current = Math.round(start + (target - start) * eased);
    element.textContent = prefix + current + suffix;
    if (progress < 1) {
      requestAnimationFrame(update);
    }
  }
  requestAnimationFrame(update);
}

// ── Utility: Delay ─────────────────────────────────────────────
function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// ── Utility: Pillar Name Formatting ────────────────────────────
function formatPillarName(key) {
  return key
    .split('_')
    .map(w => w.charAt(0).toUpperCase() + w.slice(1))
    .join(' ');
}

// ── Show/Hide Loading ──────────────────────────────────────────
function showLoading() {
  document.getElementById('loading-overlay').classList.add('active');
}

function hideLoading() {
  document.getElementById('loading-overlay').classList.remove('active');
}

// ── Fetch Profiles & Init ──────────────────────────────────────
async function init() {
  try {
    const res = await fetch(`${API_BASE}/profiles`);
    if (!res.ok) throw new Error('Failed to fetch profiles');
    const profiles = await res.json();

    const select = document.getElementById('profile-select');
    select.innerHTML = '';
    profiles.forEach(p => {
      const opt = document.createElement('option');
      opt.value = p.id;
      opt.textContent = `${p.business_name} — ${p.sector}, ${p.city}`;
      select.appendChild(opt);
    });

    select.addEventListener('change', () => loadHealthCard(select.value));

    if (profiles.length > 0) {
      await loadHealthCard(profiles[0].id);
    }
  } catch (err) {
    console.error('Init error:', err);
    document.getElementById('main-content').innerHTML = `
      <div class="card" style="text-align:center; padding: 4rem;">
        <div style="font-size:3rem; margin-bottom:1rem;">⚠️</div>
        <h2 style="margin-bottom:0.5rem;">Unable to Connect</h2>
        <p style="color:var(--text-muted);">Could not reach the API at <code>${API_BASE}</code>.</p>
        <p style="color:var(--text-muted); margin-top:0.5rem;">Please ensure the backend server is running.</p>
      </div>
    `;
  }
}

// ── Load Health Card Data ──────────────────────────────────────
async function loadHealthCard(profileId) {
  showLoading();
  try {
    const res = await fetch(`${API_BASE}/health-card/${profileId}`);
    if (!res.ok) throw new Error('Failed to fetch health card');
    const data = await res.json();

    hideLoading();
    renderDashboard(data);
  } catch (err) {
    hideLoading();
    console.error('Load error:', err);
  }
}

// ── Master Render ──────────────────────────────────────────────
function renderDashboard(data) {
  renderProfileInfo(data.profile);
  renderHealthScore(data.scores.composite_score, data.scores.grade);
  renderCreditRecommendation(data.scores.credit_recommendation);
  renderPillarBars(data.scores.pillar_scores);
  renderRadarChart(data.scores.pillar_scores);
  renderDataSourceCards(data.data_sources);
  renderTrends(data.trends);
  renderAIInsights(data.ai_insights);
  renderRisksAndStrengths(data.risks, data.strengths);
  renderEcosystemStatus(data.ecosystem_status);
}

// ── 1. Profile Info ────────────────────────────────────────────
function renderProfileInfo(profile) {
  const el = document.getElementById('profile-info');
  el.innerHTML = `
    <div class="card profile-banner animate-fade-in-up">
      <div class="profile-name">${profile.business_name}</div>
      <div class="profile-sector-badge">
        <span>🏭</span> ${profile.sector} · ${profile.entity_type}
      </div>
      <div class="profile-details">
        <div class="profile-detail-item">
          <span class="label">GSTIN</span>
          <span class="value">${profile.gstin}</span>
        </div>
        <div class="profile-detail-item">
          <span class="label">Location</span>
          <span class="value">${profile.city}, ${profile.state}</span>
        </div>
        <div class="profile-detail-item">
          <span class="label">Annual Revenue</span>
          <span class="value">${formatCurrencyINR(profile.annual_revenue_estimate)}</span>
        </div>
        <div class="profile-detail-item">
          <span class="label">Employees</span>
          <span class="value">${profile.employee_count}</span>
        </div>
        <div class="profile-detail-item">
          <span class="label">Credit History</span>
          <span class="value">${profile.credit_history}</span>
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
    <div class="card score-section animate-scale-in delay-1">
      <div class="card-header">
        <div class="icon">📊</div>
        <h3>Financial Health Score</h3>
      </div>
      <div class="gauge-container">
        <svg class="gauge-svg" viewBox="0 0 200 200">
          <defs>
            <linearGradient id="gaugeGradient" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" style="stop-color:#10b981"/>
              <stop offset="50%" style="stop-color:#06b6d4"/>
              <stop offset="100%" style="stop-color:#3b82f6"/>
            </linearGradient>
          </defs>
          <circle class="gauge-bg" cx="100" cy="100" r="${radius}"/>
          <circle class="gauge-fill" cx="100" cy="100" r="${radius}"
            stroke-dasharray="${circumference}"
            stroke-dashoffset="${circumference}"
            data-target-offset="${offset}"/>
        </svg>
        <div class="gauge-center">
          <div class="gauge-score" id="gauge-score-num">0</div>
          <div class="gauge-label">out of 100</div>
        </div>
      </div>
      <div style="text-align:center;">
        <div class="grade-badge grade-${grade}" style="margin: 0 auto;">
          ${grade}
        </div>
        <div style="font-size:0.75rem; color:var(--text-muted); margin-top:8px;">Overall Grade</div>
      </div>
    </div>
  `;

  // Animate gauge fill
  requestAnimationFrame(() => {
    const gaugeFill = el.querySelector('.gauge-fill');
    setTimeout(() => {
      gaugeFill.style.strokeDashoffset = offset;
    }, 100);
  });

  // Animate score counter
  const scoreEl = document.getElementById('gauge-score-num');
  setTimeout(() => animateCounter(scoreEl, score, 1500), 200);
}

// ── 3. Credit Recommendation ───────────────────────────────────
function renderCreditRecommendation(rec) {
  const el = document.getElementById('credit-recommendation');
  el.innerHTML = `
    <div class="card credit-card animate-fade-in-up delay-2">
      <div class="card-header">
        <div class="icon">💳</div>
        <h3>Credit Recommendation</h3>
      </div>
      <div class="credit-range">
        ${formatCurrencyINR(rec.min_limit)} – ${formatCurrencyINR(rec.max_limit)}
      </div>
      <div style="font-size:0.8rem; color:var(--text-secondary); margin-top:4px;">
        Recommended Credit Facility Range
      </div>
      <div class="credit-meta">
        <div class="credit-meta-item">
          <span class="label">Confidence</span>
          <span class="value">
            <span class="badge ${rec.confidence === 'high' ? 'badge-success' : rec.confidence === 'medium' ? 'badge-warning' : 'badge-danger'}">
              ${rec.confidence.toUpperCase()}
            </span>
          </span>
        </div>
        <div class="credit-meta-item">
          <span class="label">Tenure</span>
          <span class="value">${rec.tenure_months} months</span>
        </div>
        <div class="credit-meta-item">
          <span class="label">Min Limit</span>
          <span class="value">${formatCurrencyFull(rec.min_limit)}</span>
        </div>
        <div class="credit-meta-item">
          <span class="label">Max Limit</span>
          <span class="value">${formatCurrencyFull(rec.max_limit)}</span>
        </div>
      </div>
    </div>
  `;
}

// ── 4. Pillar Score Bars ───────────────────────────────────────
function renderPillarBars(pillarScores) {
  const el = document.getElementById('pillar-bars');
  if (!el) return;

  let html = '';
  Object.entries(pillarScores).forEach(([key, value], i) => {
    let quality = 'excellent';
    if (value < 50) quality = 'poor';
    else if (value < 70) quality = 'average';
    else if (value < 85) quality = 'good';

    html += `
      <div class="pillar-bar-container animate-slide-right delay-${i + 1}">
        <div class="pillar-bar-header">
          <span class="pillar-name">${formatPillarName(key)}</span>
          <span class="pillar-score">${value}/100</span>
        </div>
        <div class="pillar-bar-track">
          <div class="pillar-bar-fill ${quality}" data-width="${value}"></div>
        </div>
      </div>
    `;
  });
  el.innerHTML = html;

  // Animate bar widths
  setTimeout(() => {
    el.querySelectorAll('.pillar-bar-fill').forEach(bar => {
      bar.style.width = bar.dataset.width + '%';
    });
  }, 300);
}

// ── 5. Radar Chart ─────────────────────────────────────────────
function renderRadarChart(pillarScores) {
  const canvas = document.getElementById('radar-canvas');
  if (!canvas) return;

  if (radarChart) radarChart.destroy();

  const labels = Object.keys(pillarScores).map(formatPillarName);
  const values = Object.values(pillarScores);

  radarChart = new Chart(canvas, {
    type: 'radar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Pillar Scores',
        data: values,
        backgroundColor: 'rgba(59, 130, 246, 0.15)',
        borderColor: '#3b82f6',
        borderWidth: 2,
        pointBackgroundColor: '#3b82f6',
        pointBorderColor: '#fff',
        pointBorderWidth: 1,
        pointRadius: 4,
        pointHoverRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: 'rgba(17, 24, 39, 0.95)',
          borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1,
          titleFont: { weight: '600' },
          padding: 12,
          cornerRadius: 8,
          displayColors: false,
          callbacks: {
            label: ctx => `Score: ${ctx.raw}/100`
          }
        }
      },
      scales: {
        r: {
          beginAtZero: true,
          max: 100,
          ticks: {
            stepSize: 20,
            display: true,
            color: '#475569',
            backdropColor: 'transparent',
            font: { size: 9 }
          },
          grid: {
            color: 'rgba(255, 255, 255, 0.05)',
            circular: true
          },
          angleLines: {
            color: 'rgba(255, 255, 255, 0.05)'
          },
          pointLabels: {
            color: '#94a3b8',
            font: { size: 11, weight: '500' }
          }
        }
      },
      animation: {
        duration: 1200,
        easing: 'easeOutQuart'
      }
    }
  });
}

// ── 6. Data Source Cards ───────────────────────────────────────
function renderDataSourceCards(sources) {
  const el = document.getElementById('data-sources-grid');
  if (!el) return;

  const config = {
    gst: {
      icon: '📋',
      title: 'GST Returns',
      stat: (d) => `${d.months_available} months`,
      detail: (d) => `Avg ₹${(d.avg_monthly_revenue / 100000).toFixed(1)}L/mo · Last: ${d.last_filed}`
    },
    upi: {
      icon: '📱',
      title: 'UPI Transactions',
      stat: (d) => d.total_transactions.toLocaleString('en-IN'),
      detail: (d) => `Avg Inward: ${formatCurrencyINR(d.avg_monthly_inward)}/mo`
    },
    aa: {
      icon: '🏦',
      title: 'Account Aggregator',
      stat: (d) => d.bank_name,
      detail: (d) => `Avg Balance: ${formatCurrencyINR(d.avg_balance)} · ${d.months_available}mo data`
    },
    epfo: {
      icon: '👥',
      title: 'EPFO Records',
      stat: (d) => `${d.current_employees} employees`,
      detail: (d) => `${d.quarters_available} quarters · ${d.compliance_rate}% compliance`
    }
  };

  let html = '';
  Object.entries(config).forEach(([key, cfg], i) => {
    const data = sources[key];
    if (!data) return;
    html += `
      <div class="card data-source-card animate-fade-in-up delay-${i + 2}">
        <div class="data-source-icon ${key}">${cfg.icon}</div>
        <div class="data-source-title">${cfg.title}</div>
        <div class="data-source-stat">${cfg.stat(data)}</div>
        <div class="data-source-detail">${cfg.detail(data)}</div>
      </div>
    `;
  });
  el.innerHTML = html;
}

// ── 7. Trend Charts ───────────────────────────────────────────
function renderTrends(trends) {
  renderRevenueChart(trends.revenue);
  renderCashFlowChart(trends.cash_flow);
  renderUPIChart(trends.upi_volume);
  renderEmployeesChart(trends.employees);
}

const chartGridColor = 'rgba(255, 255, 255, 0.04)';
const chartTooltipConfig = {
  backgroundColor: 'rgba(17, 24, 39, 0.95)',
  borderColor: 'rgba(255,255,255,0.1)',
  borderWidth: 1,
  titleFont: { weight: '600' },
  padding: 12,
  cornerRadius: 8,
  displayColors: true,
};

function createChartScales(yCallback) {
  return {
    x: {
      grid: { color: chartGridColor, drawBorder: false },
      ticks: { color: '#64748b', maxRotation: 45, font: { size: 10 } },
      border: { display: false }
    },
    y: {
      grid: { color: chartGridColor, drawBorder: false },
      ticks: { color: '#64748b', font: { size: 10 }, callback: yCallback },
      border: { display: false }
    }
  };
}

function renderRevenueChart(data) {
  if (!data || data.length === 0) return;
  const canvas = document.getElementById('revenue-chart');
  if (!canvas) return;
  if (revenueChart) revenueChart.destroy();

  revenueChart = new Chart(canvas, {
    type: 'line',
    data: {
      labels: data.map(d => d.month),
      datasets: [{
        label: 'Revenue',
        data: data.map(d => d.value),
        borderColor: '#3b82f6',
        backgroundColor: createGradient(canvas, '#3b82f6'),
        fill: true,
        tension: 0.4,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: '#3b82f6',
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          ...chartTooltipConfig,
          callbacks: { label: ctx => `Revenue: ${formatCurrencyINR(ctx.raw)}` }
        }
      },
      scales: createChartScales(v => formatCurrencyINR(v)),
      interaction: { mode: 'index', intersect: false },
      animation: { duration: 1000, easing: 'easeOutQuart' }
    }
  });
}

function renderCashFlowChart(data) {
  if (!data || data.length === 0) return;
  const canvas = document.getElementById('cashflow-chart');
  if (!canvas) return;
  if (cashFlowChart) cashFlowChart.destroy();

  cashFlowChart = new Chart(canvas, {
    type: 'line',
    data: {
      labels: data.map(d => d.month),
      datasets: [
        {
          label: 'Inflow',
          data: data.map(d => d.inflow),
          borderColor: '#10b981',
          backgroundColor: createGradient(canvas, '#10b981'),
          fill: true,
          tension: 0.4,
          borderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 5,
        },
        {
          label: 'Outflow',
          data: data.map(d => d.outflow),
          borderColor: '#f43f5e',
          backgroundColor: createGradient(canvas, '#f43f5e'),
          fill: true,
          tension: 0.4,
          borderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 5,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'top', align: 'end' },
        tooltip: {
          ...chartTooltipConfig,
          callbacks: { label: ctx => `${ctx.dataset.label}: ${formatCurrencyINR(ctx.raw)}` }
        }
      },
      scales: createChartScales(v => formatCurrencyINR(v)),
      interaction: { mode: 'index', intersect: false },
      animation: { duration: 1000, easing: 'easeOutQuart' }
    }
  });
}

function renderUPIChart(data) {
  if (!data || data.length === 0) return;
  const canvas = document.getElementById('upi-chart');
  if (!canvas) return;
  if (upiChart) upiChart.destroy();

  upiChart = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: data.map(d => d.month),
      datasets: [{
        label: 'UPI Volume',
        data: data.map(d => d.amount),
        backgroundColor: 'rgba(6, 182, 212, 0.6)',
        borderColor: '#06b6d4',
        borderWidth: 1,
        borderRadius: 4,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          ...chartTooltipConfig,
          callbacks: {
            label: (ctx) => {
              const item = data[ctx.dataIndex];
              return [`Amount: ${formatCurrencyINR(ctx.raw)}`, `Transactions: ${item.count}`];
            }
          }
        }
      },
      scales: createChartScales(v => formatCurrencyINR(v)),
      animation: { duration: 1000, easing: 'easeOutQuart' }
    }
  });
}

function renderEmployeesChart(data) {
  if (!data || data.length === 0) return;
  const canvas = document.getElementById('employees-chart');
  if (!canvas) return;
  if (employeesChart) employeesChart.destroy();

  employeesChart = new Chart(canvas, {
    type: 'line',
    data: {
      labels: data.map(d => d.quarter),
      datasets: [{
        label: 'Employees',
        data: data.map(d => d.count),
        borderColor: '#8b5cf6',
        backgroundColor: createGradient(canvas, '#8b5cf6'),
        fill: true,
        tension: 0.4,
        borderWidth: 2.5,
        pointRadius: 4,
        pointBackgroundColor: '#8b5cf6',
        pointBorderColor: '#1a1f35',
        pointBorderWidth: 2,
        pointHoverRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          ...chartTooltipConfig,
          callbacks: { label: ctx => `Employees: ${ctx.raw}` }
        }
      },
      scales: createChartScales(v => v),
      animation: { duration: 1000, easing: 'easeOutQuart' }
    }
  });
}

function createGradient(canvas, color) {
  const ctx = canvas.getContext('2d');
  const gradient = ctx.createLinearGradient(0, 0, 0, canvas.parentElement.clientHeight || 280);
  gradient.addColorStop(0, color + '30');
  gradient.addColorStop(1, color + '00');
  return gradient;
}

// ── 8. AI Insights ─────────────────────────────────────────────
function renderAIInsights(insights) {
  const el = document.getElementById('ai-insights-content');
  if (!el) return;

  let riskNarrativesHtml = '';
  if (insights.risk_narratives && insights.risk_narratives.length) {
    riskNarrativesHtml = `
      <div class="ai-subsection">
        <h4>⚡ Risk Analysis</h4>
        <ul>${insights.risk_narratives.map(r => `<li>${r}</li>`).join('')}</ul>
      </div>
    `;
  }

  let recommendationsHtml = '';
  if (insights.recommendations && insights.recommendations.length) {
    recommendationsHtml = `
      <div class="ai-subsection">
        <h4>💡 Recommendations</h4>
        <ul>${insights.recommendations.map(r => `<li>${r}</li>`).join('')}</ul>
      </div>
    `;
  }

  let creditHtml = '';
  if (insights.credit_assessment) {
    creditHtml = `
      <div class="ai-subsection">
        <h4>🏦 Credit Assessment</h4>
        <div class="ai-credit-box">${insights.credit_assessment}</div>
      </div>
    `;
  }

  el.innerHTML = `
    <div class="ai-summary">${insights.summary}</div>
    ${riskNarrativesHtml}
    ${recommendationsHtml}
    ${creditHtml}
  `;
}

// ── 9. Risks & Strengths ──────────────────────────────────────
function renderRisksAndStrengths(risks, strengths) {
  const risksEl = document.getElementById('risks-list');
  const strengthsEl = document.getElementById('strengths-list');
  if (!risksEl || !strengthsEl) return;

  risksEl.innerHTML = risks.map((r, i) => `
    <div class="card risk-strength-card risk severity-${r.severity} animate-slide-right delay-${i + 1}">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span class="risk-strength-title">⚠️ ${r.title}</span>
        <span class="severity-badge ${r.severity}">${r.severity}</span>
      </div>
      <div class="risk-strength-desc">${r.description}</div>
      <div class="risk-strength-impact">Impact: ${r.impact}</div>
    </div>
  `).join('');

  strengthsEl.innerHTML = strengths.map((s, i) => `
    <div class="card risk-strength-card strength animate-slide-right delay-${i + 1}">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <span class="risk-strength-title">✅ ${s.title}</span>
        <span class="severity-badge ${s.severity}" style="background:rgba(16,185,129,0.15); color:#10b981;">${s.severity}</span>
      </div>
      <div class="risk-strength-desc">${s.description}</div>
      <div class="risk-strength-impact">Impact: ${s.impact}</div>
    </div>
  `).join('');
}

// ── 10. Ecosystem Status ───────────────────────────────────────
function renderEcosystemStatus(ecosystem) {
  const el = document.getElementById('ecosystem-grid');
  if (!el) return;

  const config = {
    uli: {
      icon: '🔗',
      name: 'ULI',
      fullName: 'Unified Lending Interface',
      getStatus: (d) => d.status,
      getDetail: (d) => `Last Sync: ${d.last_sync}`
    },
    ocen: {
      icon: '🌐',
      name: 'OCEN',
      fullName: 'Open Credit Enablement Network',
      getStatus: (d) => d.status,
      getDetail: (d) => `Readiness Score: ${d.readiness_score}%`
    },
    aa: {
      icon: '🛡️',
      name: 'AA',
      fullName: 'Account Aggregator',
      getStatus: (d) => d.status,
      getDetail: (d) => `Consent: ${d.consent_status} · Expires: ${d.consent_expiry}`
    }
  };

  let html = '';
  Object.entries(config).forEach(([key, cfg], i) => {
    const data = ecosystem[key];
    if (!data) return;

    const status = cfg.getStatus(data);
    let badgeClass = 'badge-success';
    let pulseColor = 'green';
    if (status === 'ready' || status === 'pending') {
      badgeClass = 'badge-warning';
      pulseColor = 'amber';
    } else if (status === 'disconnected' || status === 'error') {
      badgeClass = 'badge-danger';
      pulseColor = 'red';
    }

    html += `
      <div class="card ecosystem-card animate-fade-in-up delay-${i + 5}">
        <div class="ecosystem-icon">${cfg.icon}</div>
        <div class="ecosystem-name">${cfg.name}</div>
        <div style="font-size:0.72rem; color:var(--text-muted); margin-bottom:12px;">${cfg.fullName}</div>
        <div class="badge ${badgeClass}">
          <span class="pulse-dot ${pulseColor}"></span>
          ${status}
        </div>
        <div class="ecosystem-detail">${cfg.getDetail(data)}</div>
      </div>
    `;
  });
  el.innerHTML = html;
}

// ── Kick off ───────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', init);
