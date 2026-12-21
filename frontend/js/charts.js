/**
 * Reusable Plotly.js Bento theme and chart renderers.
 * Dark charcoal surfaces + muted mint/lime/pale-yellow/lavender palette.
 */

export const BENTO_PALETTE = {
  bgDashboard: "#191C1E",
  bgCard: "#202325",
  bgSecondary: "#262A2D",
  border: "#363B3E",
  mint: "#72B49A",
  lime: "#C4E2A5",
  paleYellow: "#E8EFC0",
  lavender: "#D8D3E8",
  amber: "#E7C17A",
  coral: "#E58F91",
  textPrimary: "#F4F5F3",
  textSecondary: "#B1B6B5",
  textMuted: "#858E8D",
  grid: "rgba(133, 142, 141, 0.2)",
};

export const PLOTLY_CONFIG = {
  responsive: true,
  displaylogo: false,
  displayModeBar: true,
  modeBarButtonsToRemove: ["lasso2d", "select2d", "sendDataToCloud"],
};

export const PLOTLY_BENTO_LAYOUT = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  font: {
    family: "Inter, -apple-system, BlinkMacSystemFont, sans-serif",
    color: BENTO_PALETTE.textSecondary,
    size: 11,
  },
  hoverlabel: {
    bgcolor: "#191C1E",
    bordercolor: BENTO_PALETTE.border,
    font: {
      family: "Inter, -apple-system, BlinkMacSystemFont, sans-serif",
      color: BENTO_PALETTE.textPrimary,
      size: 12,
    },
  },
};

const ALL_PLOT_IDS = [
  "chartRepaymentMain",
  "chartRiskHeatmapMini",
  "chartCategoryBento",
  "chartOutcomeDonut",
  "chartCreditDefault",
  "chartRiskHeatmapFull",
  "chartRelationshipNetwork",
  "chartCustomerRisk",
];

function waitForPlotly() {
  if (window.Plotly) return Promise.resolve(window.Plotly);
  return new Promise((resolve, reject) => {
    const start = Date.now();
    const id = setInterval(() => {
      if (window.Plotly) {
        clearInterval(id);
        resolve(window.Plotly);
      } else if (Date.now() - start > 15000) {
        clearInterval(id);
        reject(new Error("Plotly.js failed to load."));
      }
    }, 80);
  });
}

function clearSkeleton(el) {
  el.querySelector(".chart-skeleton")?.remove();
}

async function plot(containerId, data, layout, configOverrides = {}) {
  const el = document.getElementById(containerId);
  if (!el) return;
  const Plotly = await waitForPlotly();
  clearSkeleton(el);
  const mergedLayout = { ...PLOTLY_BENTO_LAYOUT, ...layout, autosize: true };
  const mergedConfig = { ...PLOTLY_CONFIG, ...configOverrides };
  if (el.classList.contains("js-plotly-plot")) {
    await Plotly.react(el, data, mergedLayout, mergedConfig);
  } else {
    el.innerHTML = "";
    await Plotly.newPlot(el, data, mergedLayout, mergedConfig);
  }
}

/**
 * Main REPAYMENT ANALYTICS pill-rounded stacked bar chart.
 */
export async function renderRepaymentStacked(seriesRows = []) {
  const labels = seriesRows.map((r) => r.label);
  const paid = seriesRows.map((r) => r.paid_on_time);
  const late = seriesRows.map((r) => r.late_payment);
  const defaulted = seriesRows.map((r) => r.defaulted);
  const defRates = seriesRows.map((r) => r.default_rate);

  const traces = [
    {
      name: "Paid On Time",
      type: "bar",
      x: labels,
      y: paid,
      marker: { color: BENTO_PALETTE.mint, cornerradius: 6, line: { color: BENTO_PALETTE.bgCard, width: 1 } },
      hovertemplate: "<b>%{x}</b><br>Paid On Time: %{y:,}<extra></extra>",
    },
    {
      name: "Late Payment",
      type: "bar",
      x: labels,
      y: late,
      marker: { color: BENTO_PALETTE.lime, cornerradius: 6, line: { color: BENTO_PALETTE.bgCard, width: 1 } },
      hovertemplate: "<b>%{x}</b><br>Late Payment: %{y:,}<extra></extra>",
    },
    {
      name: "Defaulted",
      type: "bar",
      x: labels,
      y: defaulted,
      customdata: defRates,
      marker: { color: BENTO_PALETTE.paleYellow, cornerradius: 6, line: { color: BENTO_PALETTE.bgCard, width: 1 } },
      hovertemplate: "<b>%{x}</b><br>Defaulted: %{y:,}<br>Default Rate: %{customdata:.2f}%<extra></extra>",
    },
  ];

  await plot(
    "chartRepaymentMain",
    traces,
    {
      barmode: "stack",
      bargap: labels.length <= 4 ? 0.56 : 0.36,
      height: window.innerWidth <= 620 ? 260 : 292,
      showlegend: false,
      margin: { t: 10, r: 10, b: 34, l: 42 },
      xaxis: {
        showgrid: false,
        tickfont: { color: BENTO_PALETTE.textMuted, size: 10 },
        linecolor: "rgba(0,0,0,0)",
      },
      yaxis: {
        gridcolor: BENTO_PALETTE.grid,
        griddash: "dash",
        zeroline: false,
        tickfont: { color: BENTO_PALETTE.textMuted, size: 10 },
      },
      transition: { duration: 240, easing: "cubic-in-out" },
    },
    { displayModeBar: false }
  );
}

/**
 * Compact square-cell heatmap (used in both Overview right column and Risk Analytics).
 */
export async function renderRiskHeatmap(containerId, matrix, compact = true) {
  if (!matrix || !matrix.x_labels?.length || !matrix.y_labels?.length) return;

  const shortX = compact
    ? matrix.x_labels.map((s) => (s.length > 7 ? s.slice(0, 6) : s))
    : matrix.x_labels;
  const shortY = compact
    ? matrix.y_labels.map((s) => (s.length > 8 ? s.slice(0, 7) : s))
    : matrix.y_labels;

  const customData = matrix.z_counts.map((row, yi) =>
    row.map((cnt, xi) => [matrix.x_labels[xi], matrix.y_labels[yi], cnt])
  );

  const trace = {
    type: "heatmap",
    z: matrix.z_values,
    x: shortX,
    y: shortY,
    customdata: customData,
    xgap: compact ? 5 : 4,
    ygap: compact ? 5 : 4,
    showscale: false,
    colorscale: [
      [0.0, "#2A2F32"],
      [0.25, "#3E6254"],
      [0.5, "#72B49A"],
      [0.78, "#C4E2A5"],
      [1.0, "#E8EFC0"],
    ],
    hoverongaps: false,
    hovertemplate:
      `<b>%{customdata[1]} × %{customdata[0]}</b><br>` +
      `${matrix.value_label || "Value"}: %{z:.2f}${matrix.value_suffix || "%"}<br>` +
      `Transactions: %{customdata[2]:,}<extra></extra>`,
  };

  await plot(
    containerId,
    [trace],
    {
      height: compact ? 215 : 330,
      margin: compact
        ? { t: 8, r: 8, b: 36, l: 58 }
        : { t: 12, r: 14, b: 56, l: 92 },
      xaxis: {
        side: "bottom",
        showgrid: false,
        zeroline: false,
        tickfont: { color: BENTO_PALETTE.textMuted, size: compact ? 9 : 10 },
      },
      yaxis: {
        showgrid: false,
        zeroline: false,
        autorange: "reversed",
        tickfont: { color: BENTO_PALETTE.textMuted, size: compact ? 9 : 10 },
      },
    },
    { displayModeBar: false }
  );
}

/**
 * Category Analytics horizontal rounded bar chart (Spend / Volume toggle).
 */
export async function renderCategoryBento(rows = [], metric = "total_spend") {
  const sorted = [...rows].sort((a, b) => a[metric] - b[metric]);
  const isSpend = metric === "total_spend";
  const values = sorted.map((r) => r[metric]);
  const maxVal = Math.max(...values, 1);
  const colors = values.map((v) => {
    const t = v / maxVal;
    if (t > 0.72) return BENTO_PALETTE.lime;
    if (t > 0.4) return BENTO_PALETTE.mint;
    return "#4A7D6A";
  });

  await plot(
    "chartCategoryBento",
    [
      {
        type: "bar",
        orientation: "h",
        y: sorted.map((r) => r.category),
        x: values,
        customdata: sorted.map((r) => [r.transactions, r.total_spend, r.default_rate]),
        marker: { color: colors, cornerradius: 6 },
        hovertemplate: isSpend
          ? "<b>%{y}</b><br>Purchase Value: $%{x:,.0f}<br>Transactions: %{customdata[0]:,}<br>Default Rate: %{customdata[2]:.2f}%<extra></extra>"
          : "<b>%{y}</b><br>Transactions: %{x:,}<br>Purchase Value: $%{customdata[1]:,.0f}<br>Default Rate: %{customdata[2]:.2f}%<extra></extra>",
      },
    ],
    {
      height: 245,
      margin: { t: 8, r: 16, b: 28, l: 108 },
      bargap: 0.34,
      xaxis: {
        gridcolor: BENTO_PALETTE.grid,
        griddash: "dash",
        tickprefix: isSpend ? "$" : "",
        tickfont: { color: BENTO_PALETTE.textMuted, size: 10 },
      },
      yaxis: {
        showgrid: false,
        tickfont: { color: BENTO_PALETTE.textSecondary, size: 10 },
      },
    },
    { displayModeBar: false }
  );
}

/**
 * Outcome Distribution thick segmented donut (reference: ASSET CONCENTRATION).
 */
export async function renderOutcomeDonut(kpis, repaymentMixFig) {
  if (!repaymentMixFig?.data?.[0]) return;
  const src = repaymentMixFig.data[0];
  const colorMap = {
    "Paid On Time": BENTO_PALETTE.mint,
    "Late Payment": BENTO_PALETTE.lime,
    Defaulted: BENTO_PALETTE.lavender,
  };
  const colors = src.labels.map((l) => colorMap[l] || BENTO_PALETTE.paleYellow);
  const onTime = Number(kpis?.paid_on_time_rate || 0);

  await plot(
    "chartOutcomeDonut",
    [
      {
        type: "pie",
        labels: src.labels,
        values: src.values,
        hole: 0.7,
        sort: false,
        textinfo: "percent",
        textposition: "outside",
        textfont: { color: BENTO_PALETTE.textSecondary, size: 10 },
        marker: { colors, line: { color: BENTO_PALETTE.bgCard, width: 4 } },
        hovertemplate: "<b>%{label}</b><br>Transactions: %{value:,}<br>Share: %{percent}<extra></extra>",
      },
    ],
    {
      height: 215,
      showlegend: false,
      margin: { t: 18, r: 24, b: 18, l: 24 },
      annotations: [
        {
          text: `<b>${onTime.toFixed(1)}%</b><br><span style="font-size:9px;letter-spacing:0.08em;color:${BENTO_PALETTE.textMuted}">ON TIME</span>`,
          x: 0.5,
          y: 0.5,
          showarrow: false,
          font: { size: 22, color: BENTO_PALETTE.textPrimary },
        },
      ],
    },
    { displayModeBar: false }
  );
}

/**
 * Render backend-generated Plotly figures (Credit Curve, 3D Network, 3D Risk Landscape).
 */
export async function renderServerFigure(containerId, figureJson, options = {}) {
  if (!figureJson?.data) return;
  const layout = {
    ...(figureJson.layout || {}),
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: PLOTLY_BENTO_LAYOUT.font,
    hoverlabel: PLOTLY_BENTO_LAYOUT.hoverlabel,
  };
  if (options.height) layout.height = options.height;
  await plot(containerId, figureJson.data, layout, options.config || {});
}

export function resizeVisibleCharts() {
  if (!window.Plotly) return;
  ALL_PLOT_IDS.forEach((id) => {
    const el = document.getElementById(id);
    if (el && el.classList.contains("js-plotly-plot") && el.offsetParent !== null) {
      try {
        window.Plotly.Plots.resize(el);
      } catch {
        // ignore unmounted plot resize warnings
      }
    }
  });
}

window.addEventListener("resize", () => {
  clearTimeout(window.__bnplBentoResize);
  window.__bnplBentoResize = setTimeout(resizeVisibleCharts, 140);
});
