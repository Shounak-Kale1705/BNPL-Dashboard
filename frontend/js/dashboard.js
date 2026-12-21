/**
 * BNPL Insight Lab — Bento Dashboard Orchestrator.
 */

import { api } from "./api.js";
import {
  BENTO_PALETTE,
  renderCategoryBento,
  renderOutcomeDonut,
  renderRepaymentStacked,
  renderRiskHeatmap,
  renderServerFigure,
  resizeVisibleCharts,
} from "./charts.js";
import { FilterDrawer } from "./filters.js";
import { TransactionTable, outcomePill } from "./table.js";

const state = {
  view: "overview",
  mainGroup: "by_provider",
  categoryMetric: "total_spend",
  providerMetric: "transactions",
  heatmapMode: "provider_category",
  lastPayload: null,
  datasetTotalRows: 0,
};

let filterDrawer = null;
let txTable = null;

function fmtInt(n) {
  return Number(n || 0).toLocaleString("en-US");
}
function fmtMoney(n) {
  return `$${Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
}
function fmtPct(n) {
  return `${Number(n || 0).toFixed(2)}%`;
}
function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function toast(msg, type = "ok") {
  const stack = document.getElementById("toastStack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

function setLoading(on) {
  document.getElementById("loadingBar")?.classList.toggle("hidden", !on);
}

function setError(msg) {
  const banner = document.getElementById("errorBanner");
  const msgEl = document.getElementById("errorMessage");
  if (!banner) return;
  if (!msg) {
    banner.classList.add("hidden");
    return;
  }
  if (msgEl) msgEl.textContent = msg;
  banner.classList.remove("hidden");
}

function updateHealthChip(health) {
  const dot = document.getElementById("datasetDot");
  const text = document.getElementById("datasetText");
  if (!dot || !text) return;
  if (health?.dataset_available && health.dataset) {
    dot.className = "chip-dot ok";
    text.textContent = `${fmtInt(health.dataset.total_records)} records`;
    state.datasetTotalRows = health.dataset.total_records;
  } else {
    dot.className = "chip-dot err";
    text.textContent = "API offline";
  }
}

function switchView(viewId) {
  state.view = viewId;
  document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b.dataset.view === viewId));
  document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("active", p.id === `view-${viewId}`));
  document.getElementById("topNavLinks")?.classList.remove("open");
  document.getElementById("mobileNavBtn")?.setAttribute("aria-expanded", "false");

  requestAnimationFrame(() => {
    resizeVisibleCharts();
    setTimeout(resizeVisibleCharts, 160);
  });

  if (window.location.hash !== `#${viewId}`) {
    history.replaceState(null, "", `#${viewId}`);
  }
}

function renderKpisAndSummary(kpis, totalDatasetRows) {
  document.getElementById("kpiTotalVal").textContent = fmtInt(kpis.total_transactions);
  document.getElementById("kpiDefaultVal").textContent = fmtPct(kpis.default_rate);
  document.getElementById("kpiLateVal").textContent = fmtPct(kpis.late_payment_rate);
  document.getElementById("kpiOnTimeVal").textContent = fmtPct(kpis.paid_on_time_rate);

  const sharePct = totalDatasetRows > 0 ? (kpis.total_transactions / totalDatasetRows) * 100 : 0;
  document.getElementById("kpiTotalBadge").textContent = `${sharePct.toFixed(0)}% of set`;

  document.getElementById("mainTotalSpend").textContent = fmtMoney(kpis.total_purchase_value);
  document.getElementById("mainSpendShare").textContent = `across ${fmtInt(kpis.total_transactions)} txns`;
  document.getElementById("mainDefaultRate").textContent = fmtPct(kpis.default_rate);
}

function renderIntelligence(intel) {
  if (!intel) return;
  document.getElementById("intelHeadline").textContent = intel.headline || "—";
  document.getElementById("intelDetail").textContent = intel.detail || "";

  const alertTitle = document.getElementById("riskAlertTitle");
  const alertSub = document.getElementById("riskAlertSub");
  const band = intel.highest_risk_band;
  if (band && alertTitle && alertSub) {
    alertTitle.textContent = `Credit Band Watch: ${band.label}`;
    alertSub.textContent = `${band.default_rate.toFixed(2)}% default rate (${fmtInt(band.transactions)} txns)`;
  }
}

function renderDonutLegend(repaymentMixFig) {
  const el = document.getElementById("donutLegendGrid");
  if (!el || !repaymentMixFig?.data?.[0]) return;
  const { labels, values } = repaymentMixFig.data[0];
  const colorMap = {
    "Paid On Time": BENTO_PALETTE.mint,
    "Late Payment": BENTO_PALETTE.lime,
    Defaulted: BENTO_PALETTE.lavender,
  };
  el.innerHTML = labels
    .map(
      (label, i) => `
      <div class="donut-leg-item">
        <span class="legend-swatch" style="background:${colorMap[label] || BENTO_PALETTE.paleYellow}"></span>
        <span>${esc(label)}</span>
        <strong>${fmtInt(values[i])}</strong>
      </div>`
    )
    .join("");
}

function renderProviderRows(rankings = []) {
  const container = document.getElementById("providerRows");
  if (!container) return;

  const metric = state.providerMetric;
  const sorted = [...rankings].sort((a, b) => b[metric] - a[metric]);
  const maxVal = Math.max(...sorted.map((r) => r[metric]), 1);

  const fmtVal = (v) => {
    if (metric === "total_spend") return fmtMoney(v);
    if (metric === "transactions") return fmtInt(v);
    return fmtPct(v);
  };

  const barClass =
    metric === "default_rate" ? "risk" : metric === "on_time_rate" ? "lime" : "";

  container.innerHTML = sorted
    .map((row) => {
      const pct = Math.max(4, (row[metric] / maxVal) * 100);
      return `
      <div class="prov-row">
        <div class="prov-row-head">
          <span class="prov-name">${esc(row.provider)}</span>
          <span class="prov-val">${fmtVal(row[metric])}</span>
        </div>
        <div class="prov-track">
          <div class="prov-fill ${barClass}" style="width:${pct.toFixed(1)}%"></div>
        </div>
      </div>`;
    })
    .join("");
}

function renderProviderSummaryTable(rankings = []) {
  const tbody = document.getElementById("providerSummaryBody");
  if (!tbody) return;
  tbody.innerHTML = rankings
    .map(
      (r) => `
      <tr>
        <td><strong>${esc(r.provider)}</strong></td>
        <td class="num">${fmtInt(r.transactions)}</td>
        <td class="num">${fmtMoney(r.total_spend)}</td>
        <td class="num" style="color:${BENTO_PALETTE.mint}">${fmtPct(r.on_time_rate)}</td>
        <td class="num" style="color:${BENTO_PALETTE.amber}">${fmtPct(r.late_rate)}</td>
        <td class="num" style="color:${BENTO_PALETTE.coral}">${fmtPct(r.default_rate)}</td>
      </tr>`
    )
    .join("");
}

function renderNetworkTables(tables) {
  const pc = document.querySelector("#tableProviderCategory tbody");
  const co = document.querySelector("#tableCategoryOutcome tbody");
  if (pc) {
    pc.innerHTML = (tables?.provider_category || [])
      .map(
        (r) => `<tr><td>${esc(r.BNPL_Provider)}</td><td>${esc(r.Purchase_Category)}</td><td class="num">${fmtInt(r.transactions)}</td></tr>`
      )
      .join("");
  }
  if (co) {
    co.innerHTML = (tables?.category_outcome || [])
      .map(
        (r) => `<tr><td>${esc(r.Purchase_Category)}</td><td>${outcomePill(r.Repayment_Status)}</td><td class="num">${fmtInt(r.transactions)}</td></tr>`
      )
      .join("");
  }
}

async function renderAllCharts(data) {
  const insights = data.insights || {};
  const tasks = [];

  tasks.push(renderRepaymentStacked(insights.repayment_series?.[state.mainGroup] || []));
  tasks.push(renderRiskHeatmap("chartRiskHeatmapMini", insights.heatmaps?.provider_category, true));
  tasks.push(renderRiskHeatmap("chartRiskHeatmapFull", insights.heatmaps?.[state.heatmapMode], false));
  tasks.push(renderCategoryBento(insights.category_breakdown || [], state.categoryMetric));
  tasks.push(renderOutcomeDonut(data.kpis, data.charts?.repayment_mix));

  if (data.charts?.credit_default) {
    tasks.push(renderServerFigure("chartCreditDefault", data.charts.credit_default, { height: 330 }));
  }
  if (data.charts?.relationship_network) {
    tasks.push(renderServerFigure("chartRelationshipNetwork", data.charts.relationship_network, { height: 560 }));
  }
  if (data.charts?.customer_risk) {
    tasks.push(renderServerFigure("chartCustomerRisk", data.charts.customer_risk, { height: 560 }));
  }

  await Promise.all(tasks);
  requestAnimationFrame(resizeVisibleCharts);
}

async function refreshDashboard() {
  if (!filterDrawer || !txTable) return;
  setError(null);
  setLoading(true);

  try {
    const data = await api.filterDashboard({
      ...filterDrawer.getAppliedPayload(),
      ...txTable.getQueryState(),
      include_charts: true,
      include_3d: true,
    });

    state.lastPayload = data;
    state.datasetTotalRows = data.dataset_total_rows || state.datasetTotalRows;
    renderKpisAndSummary(data.kpis, state.datasetTotalRows);

    const empty = document.getElementById("emptyState");
    const views = document.getElementById("viewsContainer");
    const exportBtn = document.getElementById("exportCsvBtn");

    if (data.is_empty) {
      empty?.classList.remove("hidden");
      views?.classList.add("hidden");
      if (exportBtn) exportBtn.disabled = true;
      return;
    }

    empty?.classList.add("hidden");
    views?.classList.remove("hidden");
    if (exportBtn) exportBtn.disabled = false;

    renderIntelligence(data.insights?.intelligence);
    renderDonutLegend(data.charts?.repayment_mix);
    renderProviderRows(data.insights?.provider_rankings || []);
    renderProviderSummaryTable(data.insights?.provider_rankings || []);
    renderNetworkTables(data.network_tables);

    const badge = document.getElementById("riskSampleBadge");
    const cap = document.getElementById("riskSampleCaption");
    if (badge) badge.textContent = `${fmtInt(data.risk_sample_count)} pts`;
    if (cap) {
      cap.textContent = `Showing ${fmtInt(data.risk_sample_count)} of ${fmtInt(data.kpis.total_transactions)} filtered transactions (deterministic seed = 42, capped at 2,500). Filters apply before sampling.`;
    }

    txTable.render(data.transactions);
    await renderAllCharts(data);
  } catch (err) {
    if (err.name === "AbortError") return;
    console.error("Dashboard load error:", err);
    setError(err.message || "Unexpected error loading analytics.");
  } finally {
    setLoading(false);
  }
}

function bindControls() {
  // Top nav view switch
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  document.getElementById("brandLink")?.addEventListener("click", (e) => {
    e.preventDefault();
    switchView("overview");
  });

  document.getElementById("mobileNavBtn")?.addEventListener("click", (e) => {
    const nav = document.getElementById("topNavLinks");
    const open = nav?.classList.toggle("open");
    e.currentTarget.setAttribute("aria-expanded", String(Boolean(open)));
  });

  // Intelligence CTA & lime alert pill -> jump to Risk Analytics
  document.getElementById("intelCtaBtn")?.addEventListener("click", () => switchView("risk"));
  document.getElementById("riskAlertBtn")?.addEventListener("click", () => switchView("risk"));

  // Main Repayment Analytics toggle
  document.querySelectorAll("#mainGroupToggle .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#mainGroupToggle .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.mainGroup = btn.dataset.group;
      renderRepaymentStacked(state.lastPayload?.insights?.repayment_series?.[state.mainGroup] || []);
    });
  });

  // Category Spend/Volume toggle
  document.querySelectorAll("#categoryMetricToggle .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#categoryMetricToggle .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.categoryMetric = btn.dataset.metric;
      renderCategoryBento(state.lastPayload?.insights?.category_breakdown || [], state.categoryMetric);
    });
  });

  // Provider Performance metric toggle
  document.querySelectorAll("#providerMetricToggle .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#providerMetricToggle .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.providerMetric = btn.dataset.metric;
      renderProviderRows(state.lastPayload?.insights?.provider_rankings || []);
    });
  });

  // Full Risk Heatmap dimension toggle
  document.querySelectorAll("#heatmapModeToggle .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#heatmapModeToggle .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.heatmapMode = btn.dataset.hm;
      renderRiskHeatmap("chartRiskHeatmapFull", state.lastPayload?.insights?.heatmaps?.[state.heatmapMode], false);
    });
  });

  document.getElementById("retryBtn")?.addEventListener("click", bootstrap);
  document.getElementById("emptyResetBtn")?.addEventListener("click", () => filterDrawer?.resetAndApply());
}

async function bootstrap() {
  setError(null);
  setLoading(true);
  try {
    const [health, options] = await Promise.all([api.health(), api.getFilters()]);
    updateHealthChip(health);

    if (!filterDrawer) {
      filterDrawer = new FilterDrawer(() => {
        txTable?.resetSearch();
        refreshDashboard();
        toast("Filters applied.", "ok");
      });
    }
    filterDrawer.init(options);

    if (!txTable) {
      txTable = new TransactionTable(() => filterDrawer.getAppliedPayload(), toast);
    }

    const hash = window.location.hash.replace("#", "");
    if (["overview", "risk", "viz3d", "explorer"].includes(hash)) {
      switchView(hash);
    }

    await refreshDashboard();
  } catch (err) {
    console.error("Bootstrap failed:", err);
    updateHealthChip(null);
    setError(err.message || "Could not connect to BNPL Insight Lab API.");
  } finally {
    setLoading(false);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bindControls();
  bootstrap();
});
