# Home Manual (Hausbuch)

**Turns your Home Assistant setup into a plain-language manual for everyone at home.**

One person sets up Home Assistant. Everyone else lives with it. Home Manual reads your floors, areas, devices, automations and scripts and builds a manual that your partner, kids, guests or electrician can actually read: room by room, what happens automatically, what you can control yourself, and what to do when Home Assistant is down.

> **Status: beta (v0.5).** Room chapters, plain-language automations, device index, emergency sheet and a printable manual. See the [roadmap](#roadmap).

*🇩🇪 Deutsch weiter unten.*

## Features

- **Sidebar panel** "Home Manual" (shown as "Hausbuch" in German), admins only
- **Plain language**: every automation and script explained as "When / Only if / What happens", in German and English. Building blocks the manual does not know yet are marked honestly instead of guessed.
- **Room chapters**: per area what you can control yourself (lights, shutters, heating …), its scenes and what runs automatically. When an automation has no area, Home Manual derives it from the devices it controls.
- **Device index**: every device with area, manufacturer, model and integration, searchable
- **Emergency sheet**: where the server is, what still works without Home Assistant, whom to call – filled in once, printed with the manual
- **Print / PDF**: a clean A4 document with cover page, contents, room chapters, emergency sheet and device index
- **What changed?** Automations that are new or changed since the last printout are marked
- **Notes for whoever set it up**: automations without an area, without a description, or turned off
- **100 % local and read-only**: no cloud, no AI required, nothing in your configuration is changed

## Installation

### Marketplace (custom repository, during development)

1. Open **Marketplace** in Home Assistant → ⋮ → **Custom repositories**.
2. Add `https://github.com/crankstyles90-hash/home-manual` as type **Integration**.
3. Install **Home Manual** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → Home Manual**.

### Manual

Copy `custom_components/home_manual` into your `config/custom_components` folder, restart, then add the integration as above.

Requires Home Assistant 2026.11 or newer.

## Roadmap

| Version | Content |
| --- | --- |
| 0.0.x | Groundwork: integration, panel, automations per room, print view |
| 0.1 ✅ | Plain-language sentences for the most common triggers and actions |
| 0.2 ✅ | Tested against 2,500+ public automations; simple templates understood |
| 0.5 ✅ | Room chapters with controls and scenes, device index, emergency sheet, change log, print layout |
| 1.0 | English and German complete, Marketplace release |
| 1.x | Optional AI polishing via Home Assistant AI tasks, more languages |

## How well does it explain?

Every change is checked against more than 2,000 automations from public Home Assistant configurations on GitHub (`scripts/coverage.py`). Current result:

- **99.7 %** of automations contain no unknown building block
- **81 %** are explained completely, without any "custom-written condition" left

Templates (`{{ … }}`) are read, never executed. Simple ones such as `is_state(…)`, `states(…) > 20`, time of day, weekdays or trigger details are translated; anything more complex is labelled honestly.

## Help wanted

Is an automation explained badly? Open an issue with the (anonymised) automation YAML. Every bad sentence becomes a test case.

---

## Deutsch

**Das Hausbuch macht aus deiner Home-Assistant-Installation ein verständliches Handbuch für alle im Haus.**

Eine Person richtet Home Assistant ein, alle anderen leben damit. Das Hausbuch liest Etagen, Räume, Geräte, Automationen und Skripte aus und erstellt daraus ein Handbuch, das auch Partner, Kinder, Gäste oder der Elektriker verstehen. Es zeigt Raum für Raum, was automatisch passiert und was man selbst bedienen kann. Außerdem steht drin, was zu tun ist, wenn Home Assistant ausfällt.

**Stand:** Beta (v0.5). Raum-Kapitel mit allem, was man selbst bedienen kann, Szenen und Automationen in einfachen Worten; dazu Geräteverzeichnis, Notfallblatt und ein druckfertiges Handbuch als PDF.

Installation wie oben beschrieben. In deutscher Sprache heißt das Panel in der Seitenleiste **Hausbuch**.

## License

MIT © 2026 Tim Volle
