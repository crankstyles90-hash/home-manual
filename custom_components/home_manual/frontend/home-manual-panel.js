// Home Manual (Hausbuch) – sidebar panel.
// Plain Web Component without a build step.

const STRINGS = {
  de: {
    title: "Hausbuch",
    subtitle: "Was dein Zuhause automatisch tut",
    loading: "Hausbuch wird erstellt …",
    error: "Das Hausbuch konnte nicht geladen werden:",
    reload: "Neu laden",
    print: "Drucken / PDF",
    tab_rooms: "Räume",
    tab_devices: "Geräte",
    tab_emergency: "Notfall",
    tab_setup: "Einrichter",
    areas: "Räume",
    devices: "Geräte",
    automations: "Automationen",
    scripts: "Skripte",
    scenes: "Szenen",
    noArea: "Ohne Raum",
    noFloor: "Weitere Räume",
    controls: "Selbst bedienen",
    scenesTitle: "Szenen",
    autoTitle: "Läuft automatisch",
    scriptsTitle: "Skripte (auf Knopfdruck)",
    nothing: "In diesem Raum gibt es nichts zu bedienen und keine Automationen.",
    off: "ausgeschaltet",
    partly: "teilweise erklärt",
    changed: "neu/geändert",
    lastRun: "zuletzt",
    never: "noch nie ausgeführt",
    when: "Wann",
    onlyIf: "Nur wenn",
    then: "Was passiert",
    note: "Notiz",
    or: "oder",
    and: "und",
    changedBanner: "{n} Automationen sind neu oder geändert seit dem letzten Ausdruck am {date}.",
    neverPrinted: "Noch nie ausgedruckt.",
    lastPrinted: "Zuletzt ausgedruckt am {date}.",
    filter: "Suchen …",
    col_name: "Gerät",
    col_model: "Hersteller / Modell",
    col_area: "Raum",
    col_integration: "Integration",
    em_intro:
      "Was tun, wenn Home Assistant ausfällt? Diese Seite wird mit ausgedruckt. Am besten einmal ausfüllen und das Blatt z. B. an den Sicherungskasten hängen.",
    em_server: "Wo steht der Home-Assistant-Server?",
    em_without: "Was funktioniert auch ohne Home Assistant? (z. B. Lichtschalter, Heizung)",
    em_contacts: "Wen anrufen?",
    em_name: "Name",
    em_role: "Wofür (z. B. Elektriker)",
    em_phone: "Telefon",
    em_add: "Kontakt hinzufügen",
    em_remove: "Entfernen",
    em_notes: "Weitere Hinweise",
    em_save: "Speichern",
    em_saved: "Gespeichert.",
    em_empty: "Das Notfallblatt ist noch leer. Im Reiter „Notfall“ ausfüllen.",
    setupIntro: "Diese Hinweise erscheinen nicht im gedruckten Hausbuch.",
    hint_no_area: "ohne eigenen Raum (zugeordnet über die Geräte oder gar nicht)",
    hint_no_description: "ohne Beschreibung",
    hint_disabled: "ausgeschaltet",
    hint_not_explained: "nur teilweise erklärt",
    setupNone: "Keine Hinweise – alles bestens.",
    markPrinted: "Aktuellen Stand als gedruckt merken",
    coverTitle: "Hausbuch",
    coverSub: "Das Handbuch für alle, die hier wohnen",
    coverStand: "Stand",
    toc: "Inhalt",
    emergencyTitle: "Notfallblatt",
    deviceIndex: "Geräteverzeichnis",
    d_light: "Licht",
    d_cover: "Rollläden und Fenster",
    d_climate: "Heizung und Klima",
    d_fan: "Lüfter",
    d_switch: "Schalter und Steckdosen",
    d_media_player: "Medien",
    d_lock: "Schlösser",
    d_vacuum: "Saugroboter",
  },
  en: {
    title: "Home Manual",
    subtitle: "What your home does on its own",
    loading: "Building the manual …",
    error: "The manual could not be loaded:",
    reload: "Reload",
    print: "Print / PDF",
    tab_rooms: "Rooms",
    tab_devices: "Devices",
    tab_emergency: "Emergency",
    tab_setup: "Setup",
    areas: "Areas",
    devices: "Devices",
    automations: "Automations",
    scripts: "Scripts",
    scenes: "Scenes",
    noArea: "No area",
    noFloor: "Other areas",
    controls: "Control yourself",
    scenesTitle: "Scenes",
    autoTitle: "Runs automatically",
    scriptsTitle: "Scripts (on demand)",
    nothing: "Nothing to control and no automations in this room.",
    off: "turned off",
    partly: "partly explained",
    changed: "new/changed",
    lastRun: "last run",
    never: "never run",
    when: "When",
    onlyIf: "Only if",
    then: "What happens",
    note: "Note",
    or: "or",
    and: "and",
    changedBanner: "{n} automations are new or changed since the last printout on {date}.",
    neverPrinted: "Never printed.",
    lastPrinted: "Last printed on {date}.",
    filter: "Search …",
    col_name: "Device",
    col_model: "Manufacturer / model",
    col_area: "Area",
    col_integration: "Integration",
    em_intro:
      "What to do when Home Assistant is down? This page is printed with the manual. Fill it in once and pin it near the fuse box, for example.",
    em_server: "Where is the Home Assistant server?",
    em_without: "What still works without Home Assistant? (e.g. light switches, heating)",
    em_contacts: "Whom to call?",
    em_name: "Name",
    em_role: "For what (e.g. electrician)",
    em_phone: "Phone",
    em_add: "Add contact",
    em_remove: "Remove",
    em_notes: "Further notes",
    em_save: "Save",
    em_saved: "Saved.",
    em_empty: "The emergency sheet is still empty. Fill it in on the “Emergency” tab.",
    setupIntro: "These notes are not part of the printed manual.",
    hint_no_area: "without an area of their own (taken from their devices, or none)",
    hint_no_description: "without a description",
    hint_disabled: "turned off",
    hint_not_explained: "only partly explained",
    setupNone: "No notes – all good.",
    markPrinted: "Remember the current state as printed",
    coverTitle: "Home Manual",
    coverSub: "The handbook for everyone who lives here",
    coverStand: "As of",
    toc: "Contents",
    emergencyTitle: "Emergency sheet",
    deviceIndex: "Device index",
    d_light: "Lights",
    d_cover: "Shutters and windows",
    d_climate: "Heating and climate",
    d_fan: "Fans",
    d_switch: "Switches and sockets",
    d_media_player: "Media",
    d_lock: "Locks",
    d_vacuum: "Vacuums",
  },
};

const DOMAIN_ORDER = ["light", "cover", "climate", "fan", "switch", "media_player", "lock", "vacuum"];

const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );

const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");

const STYLE_SHARED = `
  .rule { display: grid; grid-template-columns: max-content 1fr; gap: 2px 12px; margin: 6px 0 0; }
  .rule + .rule { border-top: 1px dashed #8886; padding-top: 6px; }
  .rule dt { opacity: .7; font-size: 13px; }
  .rule dd { margin: 0; }
  .rule ol { margin: 0; padding-left: 18px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 8px; }
  .chip { border: 1px solid #8884; border-radius: 12px; padding: 2px 10px; font-size: 13px; }
  .group-label { font-size: 13px; opacity: .7; margin-top: 6px; }
`;

class HomeManualPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._error = null;
    this._loading = false;
    this._tab = "rooms";
    this._filter = "";
    this._emergency = null;
    this._saved = false;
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

  get _lang() {
    return this._hass?.language || undefined;
  }

  async _load() {
    if (this._loading) return;
    this._loading = true;
    this._error = null;
    this._render();
    try {
      this._data = await this._hass.callWS({ type: "home_manual/overview" });
      this._emergency = structuredClone(this._data.emergency);
    } catch (err) {
      this._error = err?.message || String(err);
    }
    this._loading = false;
    this._render();
  }

  // ---------------------------------------------------------------- helpers

  _date(iso, withTime = false) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    return d.toLocaleString(
      this._lang,
      withTime ? { dateStyle: "medium", timeStyle: "short" } : { dateStyle: "long" },
    );
  }

  _join(items, word) {
    const list = items.filter(Boolean);
    if (list.length <= 1) return list.join("");
    return `${list.slice(0, -1).join(", ")} ${word} ${list[list.length - 1]}`;
  }

  _cap(text) {
    if (!text) return text;
    const second = text[1] || "";
    if (second && second === second.toUpperCase() && second !== second.toLowerCase()) return text;
    return text[0].toUpperCase() + text.slice(1);
  }

  _rules(explanation) {
    const t = this._t;
    return (explanation?.rules || [])
      .map((rule) => {
        const rows = [];
        if (rule.when?.length)
          rows.push(`<dt>${esc(t.when)}</dt><dd>${esc(this._cap(this._join(rule.when, t.or)))}</dd>`);
        if (rule.only_if?.length)
          rows.push(`<dt>${esc(t.onlyIf)}</dt><dd>${esc(this._cap(this._join(rule.only_if, t.and)))}</dd>`);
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

  _item(item, forPrint = false) {
    const t = this._t;
    const changed = (this._data.changed_since_export || []).includes(item.entity_id);
    const meta = [];
    if (!forPrint) {
      if (!item.enabled) meta.push(`<span class="badge off">${esc(t.off)}</span>`);
      if (changed) meta.push(`<span class="badge new">${esc(t.changed)}</span>`);
      if (item.explanation?.complete === false) meta.push(`<span class="badge warn">${esc(t.partly)}</span>`);
    } else if (!item.enabled) {
      meta.push(`<em>(${esc(t.off)})</em>`);
    }
    const when = forPrint
      ? ""
      : `<div class="when">${esc(
          item.last_triggered ? `${t.lastRun} ${this._date(item.last_triggered, true)}` : t.never,
        )}</div>`;
    return `
      <li class="item ${item.enabled ? "" : "disabled"}">
        <div class="name">${esc(item.name)} ${meta.join(" ")}</div>
        ${this._rules(item.explanation)}
        ${item.description ? `<div class="desc"><b>${esc(t.note)}:</b> ${esc(item.description)}</div>` : ""}
        ${when}
      </li>`;
  }

  _chapters() {
    // One chapter per area (grouped by floor), plus "no area" at the end.
    const d = this._data;
    const t = this._t;
    const by = (list) => {
      const map = new Map();
      for (const x of list) {
        const key = x.area_id || "";
        if (!map.has(key)) map.set(key, []);
        map.get(key).push(x);
      }
      return map;
    };
    const autos = by(d.automations);
    const controls = by(d.controls || []);
    const scenes = by(d.scenes || []);
    const floors = [...d.floors, { floor_id: null, name: d.floors.length ? t.noFloor : null }];
    const chapters = [];
    for (const floor of floors) {
      for (const area of d.areas.filter((a) => (a.floor_id || null) === floor.floor_id)) {
        chapters.push({
          floor: floor.name,
          id: area.area_id,
          name: area.name,
          automations: autos.get(area.area_id) || [],
          controls: controls.get(area.area_id) || [],
          scenes: scenes.get(area.area_id) || [],
        });
      }
    }
    const loose = autos.get("") || [];
    const looseScenes = scenes.get("") || [];
    if (loose.length || looseScenes.length) {
      chapters.push({ floor: null, id: "_none", name: t.noArea, automations: loose, controls: [], scenes: looseScenes });
    }
    return chapters;
  }

  _chapterBody(ch, forPrint = false) {
    const t = this._t;
    const parts = [];
    if (ch.controls.length) {
      const groups = DOMAIN_ORDER.map((dom) => [dom, ch.controls.filter((c) => c.domain === dom)]).filter(
        ([, list]) => list.length,
      );
      parts.push(
        `<h4>${esc(t.controls)}</h4>` +
          groups
            .map(
              ([dom, list]) =>
                `<div class="group-label">${esc(t[`d_${dom}`] || dom)}</div><div class="chips">${list
                  .map((c) => `<span class="chip">${esc(c.name)}</span>`)
                  .join("")}</div>`,
            )
            .join(""),
      );
    }
    if (ch.scenes.length) {
      parts.push(
        `<h4>${esc(t.scenesTitle)}</h4><div class="chips">${ch.scenes
          .map((s) => `<span class="chip">${esc(s.name)}</span>`)
          .join("")}</div>`,
      );
    }
    if (ch.automations.length) {
      parts.push(
        `<h4>${esc(t.autoTitle)}</h4><ul class="items">${ch.automations
          .map((i) => this._item(i, forPrint))
          .join("")}</ul>`,
      );
    }
    return parts.length ? parts.join("") : `<p class="muted">${esc(t.nothing)}</p>`;
  }

  // ------------------------------------------------------------------ tabs

  _tabRooms() {
    const t = this._t;
    const d = this._data;
    const c = d.counts;
    const stat = (n, label) => `<div class="stat"><b>${esc(n)}</b><span>${esc(label)}</span></div>`;
    const changed = d.changed_since_export || [];
    const banner =
      changed.length && d.last_export
        ? `<p class="notice">${esc(fill(t.changedBanner, { n: changed.length, date: this._date(d.last_export) }))}</p>`
        : "";
    let lastFloor;
    const chapters = this._chapters()
      .map((ch) => {
        const floorHead = ch.floor && ch.floor !== lastFloor ? `<h2>${esc(ch.floor)}</h2>` : "";
        lastFloor = ch.floor;
        return `${floorHead}<section class="area"><h3>${esc(ch.name)}</h3>${this._chapterBody(ch)}</section>`;
      })
      .join("");
    const scripts = d.scripts.length
      ? `<section class="area"><h3>${esc(t.scriptsTitle)}</h3><ul class="items">${d.scripts
          .map((i) => this._item(i))
          .join("")}</ul></section>`
      : "";
    return `
      <div class="stats">
        ${stat(c.areas, t.areas)}${stat(c.devices, t.devices)}${stat(c.automations, t.automations)}
        ${stat(c.scripts, t.scripts)}${stat(c.scenes, t.scenes)}
      </div>
      ${banner}${chapters}${scripts}`;
  }

  _tabDevices() {
    const t = this._t;
    const d = this._data;
    const q = this._filter.trim().toLowerCase();
    const areaName = new Map(d.areas.map((a) => [a.area_id, a.name]));
    const rows = (d.devices || []).filter(
      (x) =>
        !q ||
        [x.name, x.manufacturer, x.model, x.integration, areaName.get(x.area_id)]
          .join(" ")
          .toLowerCase()
          .includes(q),
    );
    const groups = new Map();
    for (const dev of rows) {
      const key = areaName.get(dev.area_id) || t.noArea;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(dev);
    }
    const ordered = [...groups.entries()].sort(([a], [b]) =>
      a === t.noArea ? 1 : b === t.noArea ? -1 : a.localeCompare(b, this._lang),
    );
    return `
      <input id="filter" class="filter" placeholder="${esc(t.filter)}" value="${esc(this._filter)}">
      ${ordered
        .map(
          ([area, list]) => `
        <section class="area"><h3>${esc(area)} <span class="muted">(${list.length})</span></h3>
          <table><thead><tr><th>${esc(t.col_name)}</th><th>${esc(t.col_model)}</th><th>${esc(t.col_integration)}</th></tr></thead>
          <tbody>${list
            .map(
              (x) =>
                `<tr><td>${esc(x.name)}</td><td>${esc([x.manufacturer, x.model].filter(Boolean).join(" · "))}</td><td>${esc(x.integration)}</td></tr>`,
            )
            .join("")}</tbody></table>
        </section>`,
        )
        .join("")}`;
  }

  _tabEmergency() {
    const t = this._t;
    const e = this._emergency || { contacts: [] };
    const contacts = (e.contacts || [])
      .map(
        (c, i) => `
      <div class="contact">
        <input data-c="${i}" data-k="name" placeholder="${esc(t.em_name)}" value="${esc(c.name)}">
        <input data-c="${i}" data-k="role" placeholder="${esc(t.em_role)}" value="${esc(c.role)}">
        <input data-c="${i}" data-k="phone" placeholder="${esc(t.em_phone)}" value="${esc(c.phone)}">
        <button class="link" data-remove="${i}">${esc(t.em_remove)}</button>
      </div>`,
      )
      .join("");
    return `
      <section class="area form">
        <p>${esc(t.em_intro)}</p>
        <label>${esc(t.em_server)}<textarea data-f="server_location" rows="2">${esc(e.server_location)}</textarea></label>
        <label>${esc(t.em_without)}<textarea data-f="without_ha" rows="4">${esc(e.without_ha)}</textarea></label>
        <div class="label">${esc(t.em_contacts)}</div>
        ${contacts}
        <button class="link" id="add">${esc(t.em_add)}</button>
        <label>${esc(t.em_notes)}<textarea data-f="notes" rows="3">${esc(e.notes)}</textarea></label>
        <div class="actions"><button id="save" class="primary">${esc(t.em_save)}</button>
        ${this._saved ? `<span class="ok">${esc(t.em_saved)}</span>` : ""}</div>
      </section>`;
  }

  _tabSetup() {
    const t = this._t;
    const d = this._data;
    const names = new Map([...d.automations, ...d.scripts].map((i) => [i.entity_id, i.name]));
    const groups = {};
    for (const h of d.hints) (groups[h.kind] ||= []).push(names.get(h.entity_id) || h.entity_id);
    const blocks = Object.entries(groups)
      .map(
        ([kind, list]) => `
        <section class="area"><h3>${list.length} ${esc(t.automations)} ${esc(t[`hint_${kind}`] || kind)}</h3>
        <div class="chips">${list.map((n) => `<span class="chip">${esc(n)}</span>`).join("")}</div></section>`,
      )
      .join("");
    const printed = d.last_export ? fill(t.lastPrinted, { date: this._date(d.last_export, true) }) : t.neverPrinted;
    return `
      <p class="muted">${esc(t.setupIntro)}</p>
      ${blocks || `<p>${esc(t.setupNone)}</p>`}
      <section class="area"><p>${esc(printed)}</p><button id="mark" class="link">${esc(t.markPrinted)}</button></section>`;
  }

  // ----------------------------------------------------------------- print

  _printDocument() {
    const t = this._t;
    const d = this._data;
    const chapters = this._chapters();
    const e = d.emergency || {};
    const hasEmergency = e.server_location || e.without_ha || e.notes || (e.contacts || []).length;
    const emergency = hasEmergency
      ? `
      ${e.server_location ? `<h4>${esc(t.em_server)}</h4><p class="pre">${esc(e.server_location)}</p>` : ""}
      ${e.without_ha ? `<h4>${esc(t.em_without)}</h4><p class="pre">${esc(e.without_ha)}</p>` : ""}
      ${
        (e.contacts || []).length
          ? `<h4>${esc(t.em_contacts)}</h4><table><tbody>${e.contacts
              .map((c) => `<tr><td><b>${esc(c.name)}</b></td><td>${esc(c.role)}</td><td>${esc(c.phone)}</td></tr>`)
              .join("")}</tbody></table>`
          : ""
      }
      ${e.notes ? `<h4>${esc(t.em_notes)}</h4><p class="pre">${esc(e.notes)}</p>` : ""}`
      : `<p>${esc(t.em_empty)}</p>`;
    const areaName = new Map(d.areas.map((a) => [a.area_id, a.name]));
    const devices = [...(d.devices || [])].sort(
      (a, b) =>
        (areaName.get(a.area_id) || "~").localeCompare(areaName.get(b.area_id) || "~", this._lang) ||
        a.name.localeCompare(b.name, this._lang),
    );
    const filled = chapters.filter((ch) => ch.controls.length || ch.scenes.length || ch.automations.length);
    const toc = [
      ...filled.map((ch) => ch.name),
      ...(d.scripts.length ? [t.scriptsTitle] : []),
      t.emergencyTitle,
      t.deviceIndex,
    ];
    let lastFloor;
    return `<!DOCTYPE html><html lang="${esc((this._lang || "en").split("-")[0])}"><head><meta charset="utf-8">
      <title>${esc(t.coverTitle)} – ${esc(d.location_name)}</title>
      <style>
        @page { size: A4; margin: 18mm 16mm; }
        body { font: 11pt/1.45 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: #111; }
        h1 { font-size: 30pt; margin: 0 0 6pt; }
        h2 { font-size: 16pt; margin: 18pt 0 6pt; border-bottom: 1px solid #999; }
        h3 { font-size: 14pt; margin: 16pt 0 4pt; }
        h4 { font-size: 11pt; margin: 10pt 0 2pt; }
        .cover { height: 240mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }
        .cover p { font-size: 14pt; margin: 2pt 0; }
        .cover .meta { margin-top: 24pt; font-size: 11pt; color: #444; }
        .toc { page-break-after: always; }
        .toc ol { font-size: 12pt; line-height: 1.8; }
        .chapter { break-inside: avoid-page; margin-bottom: 14pt; }
        .floor { break-before: page; }
        .newpage { break-before: page; }
        ul.items { list-style: none; padding: 0; margin: 0; }
        .item { padding: 6pt 0; border-top: 1px solid #ddd; page-break-inside: avoid; }
        .name { font-weight: 600; }
        .desc { font-size: 10pt; color: #444; margin-top: 3pt; }
        .muted { color: #666; }
        .pre { white-space: pre-wrap; }
        table { width: 100%; border-collapse: collapse; font-size: 9.5pt; }
        td, th { text-align: left; padding: 3pt 4pt; border-bottom: 1px solid #ddd; vertical-align: top; }
        .emergency { page-break-before: always; border: 2px solid #c00; padding: 10pt 14pt; }
        ${STYLE_SHARED}
      </style></head><body>
      <section class="cover">
        <h1>${esc(t.coverTitle)}</h1>
        <p>${esc(d.location_name)}</p>
        <p class="muted">${esc(t.coverSub)}</p>
        <div class="meta">${esc(t.coverStand)}: ${esc(this._date(new Date().toISOString()))}<br>
          ${esc(d.counts.areas)} ${esc(t.areas)} · ${esc(d.counts.devices)} ${esc(t.devices)} ·
          ${esc(d.counts.automations)} ${esc(t.automations)} · ${esc(d.counts.scenes)} ${esc(t.scenes)}</div>
      </section>
      <section class="toc"><h2>${esc(t.toc)}</h2><ol>${toc.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></section>
      ${filled
        .map((ch, i) => {
          const newFloor = ch.floor && ch.floor !== lastFloor;
          lastFloor = ch.floor;
          const head = newFloor ? `<h2 class="${i ? "floor" : ""}">${esc(ch.floor)}</h2>` : "";
          return `${head}<section class="chapter"><h3>${esc(ch.name)}</h3>${this._chapterBody(ch, true)}</section>`;
        })
        .join("")}
      ${
        d.scripts.length
          ? `<section class="chapter newpage"><h3>${esc(t.scriptsTitle)}</h3><ul class="items">${d.scripts
              .map((i) => this._item(i, true))
              .join("")}</ul></section>`
          : ""
      }
      <section class="emergency"><h2>${esc(t.emergencyTitle)}</h2>${emergency}</section>
      <section class="newpage"><h2>${esc(t.deviceIndex)}</h2>
        <table><thead><tr><th>${esc(t.col_name)}</th><th>${esc(t.col_area)}</th><th>${esc(t.col_model)}</th><th>${esc(t.col_integration)}</th></tr></thead>
        <tbody>${devices
          .map(
            (x) =>
              `<tr><td>${esc(x.name)}</td><td>${esc(areaName.get(x.area_id) || "–")}</td><td>${esc(
                [x.manufacturer, x.model].filter(Boolean).join(" · "),
              )}</td><td>${esc(x.integration)}</td></tr>`,
          )
          .join("")}</tbody></table>
      </section>
      </body></html>`;
  }

  _print() {
    const win = window.open("", "_blank");
    if (!win) {
      window.print();
      return;
    }
    win.document.open();
    win.document.write(this._printDocument());
    win.document.close();
    win.addEventListener("afterprint", () => this._markExported(false));
    setTimeout(() => win.print(), 300);
  }

  async _markExported(reload = true) {
    try {
      await this._hass.callWS({ type: "home_manual/mark_exported" });
      if (reload) await this._load();
    } catch (err) {
      // Not critical: the change list just stays as it is.
      console.warn("home_manual: could not mark export", err);
    }
  }

  async _saveEmergency() {
    const e = this._emergency;
    const clean = {
      server_location: e.server_location || "",
      without_ha: e.without_ha || "",
      notes: e.notes || "",
      contacts: (e.contacts || [])
        .map((c) => ({ name: c.name || "", role: c.role || "", phone: c.phone || "" }))
        .filter((c) => c.name || c.role || c.phone),
    };
    try {
      const saved = await this._hass.callWS({ type: "home_manual/save_emergency", emergency: clean });
      this._data.emergency = saved;
      this._emergency = structuredClone(saved);
      this._saved = true;
    } catch (err) {
      this._error = err?.message || String(err);
    }
    this._render();
  }

  // ---------------------------------------------------------------- render

  _render() {
    const t = this._t;
    let content;
    if (this._error) content = `<p class="error">${esc(t.error)} ${esc(this._error)}</p>`;
    else if (!this._data) content = `<p class="muted">${esc(t.loading)}</p>`;
    else
      content = {
        rooms: () => this._tabRooms(),
        devices: () => this._tabDevices(),
        emergency: () => this._tabEmergency(),
        setup: () => this._tabSetup(),
      }[this._tab]();

    const tabs = ["rooms", "devices", "emergency", "setup"]
      .map(
        (k) =>
          `<button class="tab ${this._tab === k ? "active" : ""}" data-tab="${k}">${esc(t[`tab_${k}`])}</button>`,
      )
      .join("");

    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; background: var(--primary-background-color); color: var(--primary-text-color);
          min-height: 100vh; font-family: var(--paper-font-body1_-_font-family, sans-serif); }
        header { display: flex; align-items: center; gap: 12px; padding: 12px 24px 0; flex-wrap: wrap;
          background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
        header h1 { font-size: 20px; font-weight: 500; margin: 0; flex: 1; }
        header small { display: block; font-size: 13px; opacity: .8; }
        header .btn { background: transparent; border: 1px solid currentColor; color: inherit; border-radius: 8px;
          padding: 6px 12px; cursor: pointer; font: inherit; }
        nav { width: 100%; display: flex; gap: 4px; margin-top: 8px; overflow-x: auto; }
        .tab { background: transparent; border: none; color: inherit; opacity: .75; padding: 10px 14px; cursor: pointer;
          font: inherit; border-bottom: 3px solid transparent; }
        .tab.active { opacity: 1; border-bottom-color: currentColor; }
        main { max-width: 960px; margin: 0 auto; padding: 24px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 12px; margin-bottom: 16px; }
        .stat { background: var(--card-background-color); border-radius: 12px; padding: 12px 16px; display: flex; flex-direction: column; }
        .stat b { font-size: 24px; }
        .stat span, .muted, .when { color: var(--secondary-text-color); }
        .notice { background: var(--card-background-color); border-left: 4px solid var(--warning-color); padding: 12px 16px; border-radius: 8px; }
        h2 { margin: 32px 0 8px; font-size: 22px; }
        h4 { margin: 14px 0 4px; font-size: 15px; }
        .area { background: var(--card-background-color); border-radius: 12px; padding: 4px 16px 14px; margin: 12px 0; }
        .area h3 { margin: 12px 0 4px; }
        ul.items { list-style: none; padding: 0; margin: 0; }
        .item { padding: 10px 0; border-top: 1px solid var(--divider-color); }
        .item:first-child { border-top: none; }
        .item.disabled { opacity: .6; }
        .name { font-weight: 500; }
        .desc { margin-top: 6px; font-size: 13px; color: var(--secondary-text-color); }
        .when { font-size: 12px; margin-top: 2px; }
        .badge { font-size: 11px; font-weight: 400; border: 1px solid var(--divider-color); border-radius: 10px; padding: 1px 8px; }
        .badge.off { color: var(--error-color); border-color: var(--error-color); }
        .badge.warn { color: var(--warning-color); border-color: var(--warning-color); }
        .badge.new { color: var(--primary-color); border-color: var(--primary-color); }
        .rule dt, .group-label { color: var(--secondary-text-color); }
        .chip { background: var(--secondary-background-color); border-color: var(--divider-color); }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--divider-color); vertical-align: top; }
        th { color: var(--secondary-text-color); font-weight: 500; }
        .filter, .form input, .form textarea { width: 100%; box-sizing: border-box; padding: 8px 10px; border-radius: 8px;
          border: 1px solid var(--divider-color); background: var(--card-background-color); color: inherit; font: inherit; }
        .form label, .form .label { display: block; margin: 12px 0 4px; font-weight: 500; }
        .form textarea { margin-top: 4px; font-weight: 400; }
        .contact { display: grid; grid-template-columns: 1fr 1fr 1fr auto; gap: 8px; margin: 6px 0; }
        .link { background: none; border: none; color: var(--primary-color); cursor: pointer; font: inherit; padding: 4px 0; }
        .primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border: none; border-radius: 8px;
          padding: 8px 18px; cursor: pointer; font: inherit; }
        .actions { margin-top: 16px; display: flex; align-items: center; gap: 12px; }
        .ok { color: var(--success-color, green); }
        .error { color: var(--error-color); }
        ${STYLE_SHARED}
        @media (max-width: 600px) { .contact { grid-template-columns: 1fr; } main { padding: 12px; } }
      </style>
      <header>
        <h1>${esc(t.title)}<small>${esc(this._data?.location_name || t.subtitle)}</small></h1>
        <button class="btn" id="print" ${this._data ? "" : "disabled"}>${esc(t.print)}</button>
        <button class="btn" id="reload">${esc(t.reload)}</button>
        <nav>${tabs}</nav>
      </header>
      <main>${content}</main>
    `;
    this._bind();
  }

  _bind() {
    const root = this.shadowRoot;
    root.getElementById("reload").onclick = () => this._load();
    root.getElementById("print").onclick = () => this._print();
    root.querySelectorAll("[data-tab]").forEach((b) => {
      b.onclick = () => {
        this._tab = b.dataset.tab;
        this._saved = false;
        this._render();
      };
    });
    const filter = root.getElementById("filter");
    if (filter) {
      filter.oninput = () => {
        this._filter = filter.value;
        const pos = filter.selectionStart;
        this._render();
        const again = this.shadowRoot.getElementById("filter");
        again.focus();
        again.setSelectionRange(pos, pos);
      };
    }
    root.querySelectorAll("[data-f]").forEach((el) => {
      el.oninput = () => {
        this._emergency[el.dataset.f] = el.value;
        this._saved = false;
      };
    });
    root.querySelectorAll("[data-c]").forEach((el) => {
      el.oninput = () => {
        this._emergency.contacts[Number(el.dataset.c)][el.dataset.k] = el.value;
        this._saved = false;
      };
    });
    root.querySelectorAll("[data-remove]").forEach((el) => {
      el.onclick = () => {
        this._emergency.contacts.splice(Number(el.dataset.remove), 1);
        this._render();
      };
    });
    const add = root.getElementById("add");
    if (add)
      add.onclick = () => {
        (this._emergency.contacts ||= []).push({ name: "", role: "", phone: "" });
        this._render();
      };
    const save = root.getElementById("save");
    if (save) save.onclick = () => this._saveEmergency();
    const mark = root.getElementById("mark");
    if (mark) mark.onclick = () => this._markExported(true);
  }
}

if (!customElements.get("home-manual-panel")) {
  customElements.define("home-manual-panel", HomeManualPanel);
}
