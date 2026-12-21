/**
 * Transaction Explorer controller: search, sort, pagination & CSV export.
 */

import { api } from "./api.js";

function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function outcomePill(status) {
  let cls = "paid";
  if (status === "Late Payment") cls = "late";
  else if (status === "Defaulted") cls = "defaulted";
  return `<span class="outcome-pill ${cls}">${esc(status)}</span>`;
}

export class TransactionTable {
  constructor(getFilterPayload, notify) {
    this.getFilterPayload = getFilterPayload;
    this.notify = notify;
    this.page = 1;
    this.pageSize = 25;
    this.search = "";
    this.sortBy = null;
    this.sortDir = "asc";
    this.totalPages = 1;
    this._debounce = null;

    this._bindEvents();
  }

  _bindEvents() {
    document.getElementById("txSearchInput")?.addEventListener("input", (e) => {
      clearTimeout(this._debounce);
      this._debounce = setTimeout(() => {
        this.search = e.target.value.trim();
        this.page = 1;
        this.refresh();
      }, 250);
    });

    document.getElementById("txPageSize")?.addEventListener("change", (e) => {
      this.pageSize = Number(e.target.value) || 25;
      this.page = 1;
      this.refresh();
    });

    document.getElementById("prevPageBtn")?.addEventListener("click", () => {
      if (this.page > 1) {
        this.page -= 1;
        this.refresh();
      }
    });

    document.getElementById("nextPageBtn")?.addEventListener("click", () => {
      if (this.page < this.totalPages) {
        this.page += 1;
        this.refresh();
      }
    });

    document.querySelectorAll("#transactionsTable thead th[data-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const col = th.dataset.sort;
        if (this.sortBy === col) {
          this.sortDir = this.sortDir === "asc" ? "desc" : "asc";
        } else {
          this.sortBy = col;
          this.sortDir = "asc";
        }
        this.page = 1;
        this.refresh();
      });
    });

    document.getElementById("exportCsvBtn")?.addEventListener("click", () => this.exportCsv());
  }

  getQueryState() {
    return {
      page: this.page,
      page_size: this.pageSize,
      search: this.search || null,
      sort_by: this.sortBy,
      sort_dir: this.sortDir,
    };
  }

  resetSearch() {
    this.search = "";
    this.page = 1;
    const input = document.getElementById("txSearchInput");
    if (input) input.value = "";
  }

  render(data) {
    const tbody = document.getElementById("transactionsBody");
    const meta = document.getElementById("explorerMetaText");
    const info = document.getElementById("paginationInfo");
    const indicator = document.getElementById("pageIndicator");
    const prevBtn = document.getElementById("prevPageBtn");
    const nextBtn = document.getElementById("nextPageBtn");

    const rows = data?.rows || [];
    const p = data?.pagination || { page: 1, page_size: this.pageSize, total_rows: 0, total_pages: 1 };
    this.page = p.page;
    this.totalPages = p.total_pages;

    document.querySelectorAll("#transactionsTable thead th[data-sort]").forEach((th) => {
      const ind = th.querySelector(".sort-ind");
      if (!ind) return;
      ind.textContent = th.dataset.sort === this.sortBy ? (this.sortDir === "desc" ? "▼" : "▲") : "";
    });

    if (tbody) {
      tbody.innerHTML = rows.length
        ? rows
            .map(
              (r) => `
          <tr>
            <td class="mono-id" title="${esc(r.Transaction_ID)}">${esc(String(r.Transaction_ID).slice(0, 13))}…</td>
            <td class="num">${Number(r.Customer_Age).toLocaleString("en-US")}</td>
            <td>${esc(r.Gender)}</td>
            <td class="num">$${Number(r.Annual_Income).toLocaleString("en-US", { maximumFractionDigits: 0 })}</td>
            <td class="num">${Number(r.Credit_Score).toLocaleString("en-US")}</td>
            <td>${esc(r.Purchase_Category)}</td>
            <td>${esc(r.BNPL_Provider)}</td>
            <td class="num">$${Number(r.Purchase_Amount).toLocaleString("en-US", { maximumFractionDigits: 0 })}</td>
            <td>${outcomePill(r.Repayment_Status)}</td>
          </tr>`
            )
            .join("")
        : `<tr><td colspan="9" style="text-align:center;padding:24px;color:#858E8D;">No matching transactions.</td></tr>`;
    }

    const start = p.total_rows === 0 ? 0 : (p.page - 1) * p.page_size + 1;
    const end = Math.min(p.page * p.page_size, p.total_rows);
    if (meta) meta.textContent = `${p.total_rows.toLocaleString("en-US")} matching records · CSV export streams all filtered rows.`;
    if (info) info.textContent = `Showing ${start.toLocaleString("en-US")}–${end.toLocaleString("en-US")} of ${p.total_rows.toLocaleString("en-US")}`;
    if (indicator) indicator.textContent = `Page ${p.page.toLocaleString("en-US")} of ${p.total_pages.toLocaleString("en-US")}`;
    if (prevBtn) prevBtn.disabled = p.page <= 1;
    if (nextBtn) nextBtn.disabled = p.page >= p.total_pages;
  }

  async refresh() {
    try {
      const res = await api.getTransactions({
        ...this.getFilterPayload(),
        ...this.getQueryState(),
      });
      this.render(res);
    } catch (err) {
      if (err.name === "AbortError") return;
      this.notify?.(err.message || "Failed to load transactions.", "err");
    }
  }

  async exportCsv() {
    const btn = document.getElementById("exportCsvBtn");
    const label = btn?.querySelector("span");
    const prev = label?.textContent || "Export CSV";
    if (btn) btn.disabled = true;
    if (label) label.textContent = "Exporting…";

    try {
      const { blob, rowCount } = await api.exportCsv(this.getFilterPayload());
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "bnpl_filtered_transactions.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      this.notify?.(
        rowCount ? `Exported ${rowCount.toLocaleString("en-US")} filtered rows.` : "CSV exported.",
        "ok"
      );
    } catch (err) {
      this.notify?.(err.message || "CSV export failed.", "err");
    } finally {
      if (btn) btn.disabled = false;
      if (label) label.textContent = prev;
    }
  }
}
