/**
 * Collapsible filter drawer with staged draft values, Apply & Reset actions.
 */

function formatMoney(v) {
  return `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
}

export class FilterDrawer {
  constructor(onApply) {
    this.onApply = onApply;
    this.options = null;
    this.applied = null;
    this.draft = null;
    this.dropdowns = {};

    this.drawer = document.getElementById("filterDrawer");
    this.backdrop = document.getElementById("drawerBackdrop");
    this.openBtn = document.getElementById("openFiltersBtn");
    this.closeBtn = document.getElementById("closeDrawerBtn");
    this.applyBtn = document.getElementById("applyFiltersBtn");
    this.resetBtn = document.getElementById("resetFiltersBtn");

    this._bindDrawerEvents();
  }

  _bindDrawerEvents() {
    this.openBtn?.addEventListener("click", () => this.open());
    this.closeBtn?.addEventListener("click", () => this.close());
    this.backdrop?.addEventListener("click", () => this.close());

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && this.drawer?.classList.contains("open")) {
        this.close();
      }
    });

    document.addEventListener("click", () => this._closeAllDropdowns());

    this.applyBtn?.addEventListener("click", () => {
      if (!this.draft) return;
      this.applied = this._clone(this.draft);
      this._updateBadge();
      this.close();
      this.onApply?.(this.getAppliedPayload());
    });

    this.resetBtn?.addEventListener("click", () => {
      this.resetAndApply();
    });
  }

  open() {
    if (!this.options) return;
    this.draft = this._clone(this.applied);
    this._syncControlsFromDraft();
    this.drawer?.classList.add("open");
    this.backdrop?.classList.add("open");
    this.drawer?.setAttribute("aria-hidden", "false");
    this.openBtn?.setAttribute("aria-expanded", "true");
  }

  close() {
    this._closeAllDropdowns();
    this.drawer?.classList.remove("open");
    this.backdrop?.classList.remove("open");
    this.drawer?.setAttribute("aria-hidden", "true");
    this.openBtn?.setAttribute("aria-expanded", "false");
  }

  init(options) {
    this.options = options;
    this.applied = this._getDefaults();
    this.draft = this._clone(this.applied);

    this._buildMultiSelect("providerSelect", "providers", options.providers, "providers");
    this._buildMultiSelect("categorySelect", "categories", options.categories, "categories");
    this._buildMultiSelect("statusSelect", "statuses", options.statuses, "outcomes");

    this._initSlider({
      minEl: document.getElementById("ageMinRange"),
      maxEl: document.getElementById("ageMaxRange"),
      fillEl: document.getElementById("ageRangeFill"),
      labelEl: document.getElementById("ageValueLabel"),
      minBound: options.customer_age.min,
      maxBound: options.customer_age.max,
      minKey: "age_min",
      maxKey: "age_max",
      format: (a, b) => `${a}–${b} yrs`,
    });

    this._initSlider({
      minEl: document.getElementById("amountMinRange"),
      maxEl: document.getElementById("amountMaxRange"),
      fillEl: document.getElementById("amountRangeFill"),
      labelEl: document.getElementById("amountValueLabel"),
      minBound: options.purchase_amount.min,
      maxBound: options.purchase_amount.max,
      minKey: "amount_min",
      maxKey: "amount_max",
      format: (a, b) => `${formatMoney(a)}–${formatMoney(b)}`,
    });

    const hint = document.getElementById("amountHint");
    if (hint) {
      hint.textContent = `Default cap: ${formatMoney(options.purchase_amount.max)} (99th percentile; full max ${formatMoney(options.purchase_amount.absolute_max)}).`;
    }

    this._updateBadge();
  }

  _getDefaults() {
    return {
      providers: [...this.options.providers],
      categories: [...this.options.categories],
      statuses: [...this.options.statuses],
      age_min: this.options.customer_age.default_min,
      age_max: this.options.customer_age.default_max,
      amount_min: this.options.purchase_amount.default_min,
      amount_max: this.options.purchase_amount.default_max,
    };
  }

  _clone(obj) {
    return {
      ...obj,
      providers: [...obj.providers],
      categories: [...obj.categories],
      statuses: [...obj.statuses],
    };
  }

  _buildMultiSelect(id, key, values, noun) {
    const container = document.getElementById(id);
    if (!container) return;

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "ms-trigger";
    trigger.innerHTML = `<span class="ms-summary"></span><span aria-hidden="true">▾</span>`;

    const panel = document.createElement("div");
    panel.className = "ms-panel hidden";
    panel.innerHTML = `
      <div class="ms-actions">
        <button type="button" class="ms-action-btn" data-act="all">Select all</button>
        <button type="button" class="ms-action-btn clear" data-act="clear">Clear</button>
      </div>
    `;

    const checkboxes = values.map((val) => {
      const label = document.createElement("label");
      label.className = "ms-option";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = val;
      cb.checked = true;
      cb.addEventListener("change", () => {
        this.draft[key] = checkboxes.filter((c) => c.checked).map((c) => c.value);
        this._updateMsText(trigger, this.draft[key], values, noun);
      });
      const span = document.createElement("span");
      span.textContent = val;
      label.append(cb, span);
      panel.appendChild(label);
      return cb;
    });

    panel.addEventListener("click", (e) => {
      e.stopPropagation();
      const act = e.target.getAttribute("data-act");
      if (!act) return;
      const checked = act === "all";
      checkboxes.forEach((cb) => (cb.checked = checked));
      this.draft[key] = checked ? [...values] : [];
      this._updateMsText(trigger, this.draft[key], values, noun);
    });

    trigger.addEventListener("click", (e) => {
      e.stopPropagation();
      const opening = panel.classList.contains("hidden");
      this._closeAllDropdowns();
      if (opening) {
        panel.classList.remove("hidden");
        trigger.classList.add("open");
      }
    });

    container.innerHTML = "";
    container.append(trigger, panel);
    this.dropdowns[key] = { trigger, panel, checkboxes, values, noun };
    this._updateMsText(trigger, this.draft[key], values, noun);
  }

  _updateMsText(trigger, selected, all, noun) {
    const el = trigger.querySelector(".ms-summary");
    if (!el) return;
    if (selected.length === all.length) el.textContent = `All ${noun} (${all.length})`;
    else if (selected.length === 0) el.textContent = "None selected";
    else if (selected.length <= 2) el.textContent = selected.join(", ");
    else el.textContent = `${selected.length} of ${all.length} selected`;
  }

  _closeAllDropdowns() {
    Object.values(this.dropdowns).forEach(({ trigger, panel }) => {
      panel.classList.add("hidden");
      trigger.classList.remove("open");
    });
  }

  _initSlider(cfg) {
    const { minEl, maxEl, fillEl, labelEl, minBound, maxBound, minKey, maxKey, format } = cfg;
    if (!minEl || !maxEl) return;

    minEl.min = maxEl.min = String(minBound);
    minEl.max = maxEl.max = String(maxBound);
    minEl.step = maxEl.step = "1";

    const paint = () => {
      const lo = Number(minEl.value);
      const hi = Number(maxEl.value);
      const span = Math.max(maxBound - minBound, 1);
      fillEl.style.left = `${((lo - minBound) / span) * 100}%`;
      fillEl.style.width = `${Math.max(((hi - lo) / span) * 100, 0)}%`;
      labelEl.textContent = format(lo, hi);
    };

    const handle = (side) => {
      let lo = Number(minEl.value);
      let hi = Number(maxEl.value);
      if (lo > hi) {
        if (side === "min") { hi = lo; maxEl.value = String(hi); }
        else { lo = hi; minEl.value = String(lo); }
      }
      this.draft[minKey] = lo;
      this.draft[maxKey] = hi;
      paint();
    };

    minEl.addEventListener("input", () => handle("min"));
    maxEl.addEventListener("input", () => handle("max"));

    minEl.value = String(this.draft[minKey]);
    maxEl.value = String(this.draft[maxKey]);
    paint();
    this[`_paint_${minKey}`] = paint;
  }

  _syncControlsFromDraft() {
    Object.entries(this.dropdowns).forEach(([key, dd]) => {
      dd.checkboxes.forEach((cb) => {
        cb.checked = this.draft[key].includes(cb.value);
      });
      this._updateMsText(dd.trigger, this.draft[key], dd.values, dd.noun);
    });

    const a0 = document.getElementById("ageMinRange");
    const a1 = document.getElementById("ageMaxRange");
    if (a0 && a1) {
      a0.value = String(this.draft.age_min);
      a1.value = String(this.draft.age_max);
      this._paint_age_min?.();
    }

    const m0 = document.getElementById("amountMinRange");
    const m1 = document.getElementById("amountMaxRange");
    if (m0 && m1) {
      m0.value = String(this.draft.amount_min);
      m1.value = String(this.draft.amount_max);
      this._paint_amount_min?.();
    }
  }

  getActiveCount() {
    if (!this.options || !this.applied) return 0;
    let c = 0;
    if (this.applied.providers.length !== this.options.providers.length) c++;
    if (this.applied.categories.length !== this.options.categories.length) c++;
    if (this.applied.statuses.length !== this.options.statuses.length) c++;
    if (
      this.applied.age_min !== this.options.customer_age.default_min ||
      this.applied.age_max !== this.options.customer_age.default_max
    ) c++;
    if (
      this.applied.amount_min !== this.options.purchase_amount.default_min ||
      this.applied.amount_max !== this.options.purchase_amount.default_max
    ) c++;
    return c;
  }

  _updateBadge() {
    const count = this.getActiveCount();
    const dot = document.getElementById("activeFilterDot");
    if (!dot) return;
    dot.textContent = String(count);
    dot.classList.toggle("hidden", count === 0);
  }

  getAppliedPayload() {
    return this._clone(this.applied);
  }

  resetAndApply() {
    if (!this.options) return;
    this.applied = this._getDefaults();
    this.draft = this._clone(this.applied);
    this._syncControlsFromDraft();
    this._updateBadge();
    this.close();
    this.onApply?.(this.getAppliedPayload());
  }
}
