// Home Manual (Hausbuch) – sidebar panel.
// Plain Web Component without a build step for the first versions.

const STRINGS = {
  de: {
    title: "Hausbuch",
    subtitle: "Was dein Zuhause automatisch tut",
    loading: "Hausbuch wird erstellt …",
    error: "Das Hausbuch konnte nicht geladen werden:",
    reload: "Neu laden",
    print: "Drucken / PDF",
    areas: "Räume",
    devices: "Geräte",
    automations: "Automationen",
    scripts: "Skripte",
    scenes: "Szenen",
    noArea: "Ohne Raum",
    noFloor: "Weitere Räume",
    empty: "Hier passiert nichts automatisch.",
    off: "ausgeschaltet",
    derived: "Raum abgeleitet",
    lastRun: "zuletzt",
    never: "noch nie ausgeführt",
    setupTitle: "Hinweise für den Einrichter",
    hint_no_area: "ohne Raum",
    hint_no_description: "ohne Beschreibung",
    hint_disabled: "ausgeschaltet",
    hint_not_explained: "nur teilweise erklärt",
    when: "Wann",
    onlyIf: "Nur wenn",
    then: "Was passiert",
    note: "Notiz",
    partly: "teilweise erklärt",
    or: "oder",
    and: "und",
    preview:
      "Das Hausbuch erklärt jede Automation automatisch in einfachen Worten. Wo es etwas noch nicht versteht, steht das ehrlich dabei.",
  },
  en: {
    title: "Home Manual",
    subtitle: "What your home does on its own",
    loading: "Building the manual …",
    error: "The manual could not be loaded:",
    reload: "Reload",
    print: "Print / PDF",
    areas: "Areas",
    devices: "Devices",
    automations: "Automations",
    scripts: "Scripts",
    scenes: "Scenes",
    noArea: "No area",
    noFloor: "Other areas",
    empty: "Nothing happens here automatically.",
    off: "turned off",
    derived: "area derived",
    lastRun: "last run",
    never: "never run",
    setupTitle: "Notes for whoever set this up",
    hint_no_area: "without an area",
    hint_no_description: "without a description",
    hint_disabled: "turned off",
    hint_not_explained: "only partly explained",
    when: "When",
    onlyIf: "Only if",
    then: "What happens",
    note: "Note",
    partly: "partly explained",
    or: "or",
    and: "and",
    preview:
      "The manual explains every automation in plain words. Where it does not understand something yet, it says so.",
  },
};

const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );

class HomeManualPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._error = null;
    this._loading = false;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._load();
  }

  set narrow(value) {
    this._narrow = value;
  }

  get _t() {
    const lang = (this._hass?.language || "en").split("-")[0];
    return STRINGS[lang] || STRINGS.en;
  }

  async _load() {
    if (this._loading) return;
    this._loading = true;
    this._error = null;
    this._render();
    try {
      this._data = await this._hass.callWS({ type: "home_manual/overview" });
    } catch (err) {
      this._error = err?.message || String(err);
    }
    this._loading = false;
    this._render();
  }

  _formatDate(iso) {
    if (!iso) return this._t.never;
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return this._t.never;
    return `${this._t.lastRun} ${date.toLocaleString(this._hass?.language || undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    })}`;
  }

  _joinWords(items, word) {
    const list = items.filter(Boolean);
    if (list.length <= 1) return list.join("");
    return `${list.slice(0, -1).join(", ")} ${word} ${list[list.length - 1]}`;
  }

  _cap(text) {
    return text ? text[0].toUpperCase() + text.slice(1) : text;
  }

  _rules(explanation) {
    const t = this._t;
    const rules = explanation?.rules || [];
    return rules
      .map((rule) => {
        const rows = [];
        if (rule.when?.length)
          rows.push(`<dt>${esc(t.when)}</dt><dd>${esc(this._cap(this._joinWords(rule.when, t.or)))}</dd>`);
        if (rule.only_if?.length)
          rows.push(`<dt>${esc(t.onlyIf)}</dt><dd>${esc(this._cap(this._joinWords(rule.only_if, t.and)))}</dd>`);
        if (rule.then?.length)
          rows.push(
            `<dt>${esc(t.then)}</dt><dd>${
              rule.then.length === 1
                ? esc(rule.then[0])
                : `<ol>${rule.then.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>`
            }</dd>`,
          );
        return rows.length ? `<dl class="rule">${rows.join("")}</dl>` : "";
      })
      .join("");
  }

  _item(item) {
    const t = this._t;
    const meta = [];
    if (!item.enabled) meta.push(`<span class="badge off">${esc(t.off)}</span>`);
    if (item.area_source === "derived") meta.push(`<span class="badge">${esc(t.derived)}</span>`);
    if (item.explanation && item.explanation.complete === false)
      meta.push(`<span class="badge warn">${esc(t.partly)}</span>`);
    return `
      <li class="item ${item.enabled ? "" : "disabled"}">
        <div class="name">${esc(item.name)} ${meta.join(" ")}</div>
        ${this._rules(item.explanation)}
        ${item.description ? `<div class="desc"><b>${esc(t.note)}:</b> ${esc(item.description)}</div>` : ""}
        <div class="when">${esc(this._formatDate(item.last_triggered))}</div>
      </li>`;
  }

  _section(title, items) {
    return `
      <section class="area">
        <h3>${esc(title)}</h3>
        ${
          items.length
            ? `<ul>${items.map((i) => this._item(i)).join("")}</ul>`
            : `<p class="muted">${esc(this._t.empty)}</p>`
        }
      </section>`;
  }

  _body() {
    const t = this._t;
    const d = this._data;
    const byArea = new Map();
    for (const item of d.automations) {
      const key = item.area_id || "";
      if (!byArea.has(key)) byArea.set(key, []);
      byArea.get(key).push(item);
    }

    const floors = [...d.floors, { floor_id: null, name: d.floors.length ? t.noFloor : null }];
    const chapters = floors
      .map((floor) => {
        const areas = d.areas.filter((a) => (a.floor_id || null) === floor.floor_id);
        if (!areas.length) return "";
        return `
          <div class="floor">
            ${floor.name ? `<h2>${esc(floor.name)}</h2>` : ""}
            ${areas.map((a) => this._section(a.name, byArea.get(a.area_id) || [])).join("")}
          </div>`;
      })
      .join("");

    const loose = byArea.get("") || [];
    const counts = d.counts;
    const stat = (n, label) => `<div class="stat"><b>${esc(n)}</b><span>${esc(label)}</span></div>`;

    const hintGroups = {};
    for (const hint of d.hints) (hintGroups[hint.kind] ||= []).push(hint.entity_id);
    const hints = Object.entries(hintGroups)
      .map(([kind, ids]) => `<li>${ids.length} ${esc(t.automations)} ${esc(t[`hint_${kind}`] || kind)}</li>`)
      .join("");

    return `
      <div class="stats">
        ${stat(counts.areas, t.areas)}
        ${stat(counts.devices, t.devices)}
        ${stat(counts.automations, t.automations)}
        ${stat(counts.scripts, t.scripts)}
        ${stat(counts.scenes, t.scenes)}
      </div>
      <p class="notice">${esc(t.preview)}</p>
      ${chapters}
      ${loose.length ? `<div class="floor">${this._section(t.noArea, loose)}</div>` : ""}
      ${hints ? `<aside class="setup"><h3>${esc(t.setupTitle)}</h3><ul>${hints}</ul></aside>` : ""}
    `;
  }

  _render() {
    const t = this._t;
    let content;
    if (this._error) {
      content = `<p class="error">${esc(t.error)} ${esc(this._error)}</p>`;
    } else if (!this._data) {
      content = `<p class="muted">${esc(t.loading)}</p>`;
    } else {
      content = this._body();
    }

    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; background: var(--primary-background-color); color: var(--primary-text-color);
          min-height: 100vh; font-family: var(--paper-font-body1_-_font-family, sans-serif); }
        header { display: flex; align-items: center; gap: 12px; padding: 16px 24px;
          background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
        header h1 { font-size: 20px; font-weight: 500; margin: 0; flex: 1; }
        header small { display: block; font-size: 13px; opacity: .8; }
        header button { background: transparent; border: 1px solid currentColor; color: inherit; border-radius: 8px;
          padding: 6px 12px; cursor: pointer; font: inherit; }
        main { max-width: 900px; margin: 0 auto; padding: 24px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 12px; margin-bottom: 16px; }
        .stat { background: var(--card-background-color); border-radius: 12px; padding: 12px 16px; display: flex; flex-direction: column; }
        .stat b { font-size: 24px; }
        .stat span, .muted, .when { color: var(--secondary-text-color); }
        .notice { background: var(--card-background-color); border-left: 4px solid var(--primary-color);
          padding: 12px 16px; border-radius: 8px; }
        h2 { margin: 32px 0 8px; font-size: 22px; }
        .area { background: var(--card-background-color); border-radius: 12px; padding: 4px 16px 12px; margin: 12px 0; }
        .area h3 { margin: 12px 0 4px; }
        ul { list-style: none; padding: 0; margin: 0; }
        .item { padding: 10px 0; border-top: 1px solid var(--divider-color); }
        .item:first-child { border-top: none; }
        .item.disabled { opacity: .6; }
        .name { font-weight: 500; }
        .desc { margin-top: 6px; font-size: 13px; color: var(--secondary-text-color); }
        .rule { display: grid; grid-template-columns: max-content 1fr; gap: 2px 12px; margin: 6px 0 0; }
        .rule + .rule { border-top: 1px dashed var(--divider-color); padding-top: 6px; }
        .rule dt { color: var(--secondary-text-color); font-size: 13px; }
        .rule dd { margin: 0; }
        .rule ol { margin: 0; padding-left: 18px; }
        .badge.warn { color: var(--warning-color); border-color: var(--warning-color); }
        .when { font-size: 12px; margin-top: 2px; }
        .badge { font-size: 11px; font-weight: 400; border: 1px solid var(--divider-color); border-radius: 10px; padding: 1px 8px; }
        .badge.off { color: var(--error-color); border-color: var(--error-color); }
        .setup { margin-top: 32px; padding: 12px 16px; border: 1px dashed var(--divider-color); border-radius: 12px; }
        .setup li { padding: 2px 0; }
        .error { color: var(--error-color); }
        @media print {
          header button, .notice, .setup { display: none; }
          :host { background: #fff; color: #000; }
          .area { break-inside: avoid; border: 1px solid #ccc; }
        }
      </style>
      <header>
        <h1>${esc(t.title)}<small>${esc(this._data?.location_name || t.subtitle)}</small></h1>
        <button id="print">${esc(t.print)}</button>
        <button id="reload">${esc(t.reload)}</button>
      </header>
      <main>${content}</main>
    `;
    this.shadowRoot.getElementById("reload").onclick = () => this._load();
    this.shadowRoot.getElementById("print").onclick = () => window.print();
  }
}

if (!customElements.get("home-manual-panel")) {
  customElements.define("home-manual-panel", HomeManualPanel);
}
