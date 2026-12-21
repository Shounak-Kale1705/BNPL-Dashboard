/**
 * Centralized API client for BNPL Insight Lab.
 * Uses relative URLs so frontend and FastAPI backend share the same Vercel domain.
 */

const API_BASE = window.BNPL_API_BASE || "";

class ApiError extends Error {
  constructor(message, status, detail) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

let dashboardAbortController = null;
let transactionsAbortController = null;

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const payload = await response.json();
      if (payload && payload.detail) {
        detail = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // Fall back to default message
    }
    throw new ApiError(detail, response.status, detail);
  }

  return response.json();
}

export const api = {
  ApiError,

  async health() {
    return request("/api/health", { method: "GET" });
  },

  async getFilters() {
    return request("/api/filters", { method: "GET" });
  },

  async getOverview() {
    return request("/api/dashboard/overview", { method: "GET" });
  },

  async filterDashboard(payload) {
    if (dashboardAbortController) {
      dashboardAbortController.abort();
    }
    dashboardAbortController = new AbortController();
    return request("/api/dashboard/filter", {
      method: "POST",
      body: JSON.stringify(payload),
      signal: dashboardAbortController.signal,
    });
  },

  async getRelationshipNetwork(payload) {
    return request("/api/charts/relationship-network", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async getCustomerRisk(payload) {
    return request("/api/charts/customer-risk", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async getTransactions(payload) {
    if (transactionsAbortController) {
      transactionsAbortController.abort();
    }
    transactionsAbortController = new AbortController();
    return request("/api/transactions", {
      method: "POST",
      body: JSON.stringify(payload),
      signal: transactionsAbortController.signal,
    });
  },

  async exportCsv(payload) {
    const response = await fetch(`${API_BASE}/api/export/csv`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      let detail = `Export failed (${response.status})`;
      try {
        const data = await response.json();
        if (data && data.detail) detail = data.detail;
      } catch {
        // ignore
      }
      throw new ApiError(detail, response.status, detail);
    }

    const blob = await response.blob();
    const rowCount = response.headers.get("X-Total-Rows");
    return { blob, rowCount: rowCount ? Number(rowCount) : null };
  },
};
