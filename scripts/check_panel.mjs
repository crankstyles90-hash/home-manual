// Render the panel with fake data in jsdom and fail on any error.
import { JSDOM } from "jsdom";
import { readFileSync, writeFileSync } from "node:fs";

const src = readFileSync(process.argv[2], "utf8");
const rule = { when: ["15 Minuten nach Sonnenuntergang"], only_if: [], then: ["6 Rollläden schließen sich"] };
const data = {
  language: "de",
  location_name: "Testhaus",
  floors: [{ floor_id: "eg", name: "Erdgeschoss", level: 0 }],
  areas: [
    { area_id: "wohnzimmer", name: "Wohnzimmer", floor_id: "eg" },
    { area_id: "bad", name: "Bad", floor_id: null },
  ],
  counts: { areas: 2, devices: 2, entities: 10, automations: 2, scripts: 1, scenes: 1 },
  automations: [
    { entity_id: "automation.a", name: "Rollläden zu", description: "Notiz <b>", enabled: true, area_id: "wohnzimmer",
      area_source: "derived", entities: [], last_triggered: "2026-12-01T15:46:52+00:00", config_hash: "x",
      explanation: { rules: [rule], unknown: [], partial: [], complete: true } },
    { entity_id: "automation.b", name: "Ohne Raum", description: null, enabled: false, area_id: null,
      area_source: null, entities: [], last_triggered: null, config_hash: "y",
      explanation: { rules: [rule], unknown: ["x"], partial: [], complete: false } },
  ],
  scripts: [{ entity_id: "script.s", name: "Skript", description: null, enabled: true, area_id: null, area_source: null,
    entities: [], last_triggered: null, config_hash: "z", explanation: { rules: [{ when: [], only_if: [], then: ["X geht an"] }], complete: true } }],
  controls: [
    { entity_id: "light.w", domain: "light", name: "Deckenlicht", area_id: "wohnzimmer" },
    { entity_id: "cover.w", domain: "cover", name: "Rollladen", area_id: "wohnzimmer" },
  ],
  scenes: [{ entity_id: "scene.x", name: "Wohnzimmer-Aus", area_id: "wohnzimmer", area_source: "derived" }],
  devices: [
    { device_id: "1", name: "Wohnzimmer Licht", manufacturer: "Loxone", model: "Dimmer", area_id: "wohnzimmer", integration: "Loxone" },
    { device_id: "2", name: "Kamera", manufacturer: null, model: null, area_id: null, integration: "UniFi Protect" },
  ],
  hints: [{ entity_id: "automation.b", kind: "no_area" }],
  emergency: { server_location: "Keller", without_ha: "Lichtschalter", contacts: [{ name: "Benny", role: "Elektriker", phone: "0123" }], notes: "" },
  last_export: "2026-11-30T10:00:00+00:00",
  changed_since_export: ["automation.a"],
};

const dom = new JSDOM("<!DOCTYPE html><body></body>", { runScripts: "outside-only", pretendToBeVisual: true });
const { window } = dom;
const errors = [];
window.addEventListener("error", (e) => errors.push(e.message));
window.structuredClone = (x) => JSON.parse(JSON.stringify(x));
let printed = "";
window.open = () => ({
  document: { open() {}, write(h) { printed += h; }, close() {} },
  addEventListener() {},
  print() {},
});
const calls = [];
window.eval(src);
const el = window.document.createElement("home-manual-panel");
window.document.body.appendChild(el);
el.hass = {
  language: "de",
  callWS: async (msg) => {
    calls.push(msg.type);
    if (msg.type === "home_manual/overview") return structuredClone(data);
    if (msg.type === "home_manual/save_emergency") return msg.emergency;
    return { at: "now" };
  },
};
await new Promise((r) => setTimeout(r, 50));
const root = el.shadowRoot;
const check = (cond, what) => { if (!cond) errors.push(`missing: ${what}`); };
check(root.innerHTML.includes("Deckenlicht"), "control chip");
check(root.innerHTML.includes("Wohnzimmer-Aus"), "scene chip");
check(root.innerHTML.includes("neu/geändert"), "changed badge");
check(!root.innerHTML.includes("Notiz <b>"), "escaping");
for (const tab of ["devices", "emergency", "setup", "rooms"]) {
  root.querySelector(`[data-tab="${tab}"]`).click();
  await new Promise((r) => setTimeout(r, 10));
  check(root.querySelector("main").innerHTML.length > 50, `tab ${tab}`);
}
root.querySelector('[data-tab="devices"]').click();
const f = root.getElementById("filter");
f.value = "loxone"; f.dispatchEvent(new window.Event("input"));
check(root.innerHTML.includes("Wohnzimmer Licht") && !root.innerHTML.includes("UniFi Protect"), "device filter");
root.querySelector('[data-tab="emergency"]').click();
root.getElementById("add").click();
root.getElementById("save").click();
await new Promise((r) => setTimeout(r, 20));
check(calls.includes("home_manual/save_emergency"), "save call");
check(root.innerHTML.includes("Gespeichert"), "saved message");
root.getElementById("print").click();
check(printed.includes("Notfallblatt") && printed.includes("Geräteverzeichnis") && printed.includes("Inhalt"), "print document");
if (process.argv[3]) writeFileSync(process.argv[3], printed);
if (errors.length) { console.error("ERRORS:", errors); process.exit(1); }
console.log("panel ok, calls:", calls.join(", "), "print bytes:", printed.length);
