# gemeinsam – von allen Strategien genutzt

Damit jede Strategie mit denselben Daten, Steuern und demselben Berichtsstil gerechnet wird.

| Pfad | Inhalt |
|---|---|
| `pfade.py` | Zentrale Pfade. In einem Strategie-Skript unter `strategien/NN_name/code/`: `sys.path.insert(0, "../../../gemeinsam")` bzw. wie in `01_trendfilter_hebel/code/grundlagen.py`, dann `import pfade` |
| `daten/lade_kursdaten.py` | **Lädt die Kursdaten von Yahoo Finance.** Die Daten liegen nicht im Repo (Yahoo erlaubt keine Weitergabe). Aufruf: `python3 gemeinsam/daten/lade_kursdaten.py` |
| `daten/indizes/` | Hierhin werden die Tageskurse geladen: SPY, QQQ, EFA, EEM, TLT, IEF, GLD, DBC, VNQ, ^IRX (Geldmarktzins) |
| `daten/aktien/`, `daten/krypto/` | Noch leer, für künftige Strategien |
| `steuer/aktien_etf.py` | Deutsches Steuermodell für Aktien, ETFs und ETPs: Steuersatz, Basiszins und `depot_nach_steuern()` |
| `bericht/stil.css` | Gemeinsames Aussehen der PDF-Berichte |
| `bericht/render_pdf.js` | Wandelt einen HTML-Bericht in ein PDF um: `node render_pdf.js bericht.html bericht.pdf` |
| `vorlage_steckbrief.md` | Vorlage für den Steckbrief einer neuen Strategie |
| `vorlage_bot_checkliste.md` | Checkliste zum Abhaken für jeden neuen Bot (gehört zum [Bot-Leitfaden](../BOT_LEITFADEN.md)) |

## Steuer je Markt (Stand 2026, vereinfacht, vor Nutzung prüfen)

| Markt | Regel | Im Code |
|---|---|---|
| Aktien, ETFs, ETPs | Abgeltungsteuer 25 % + Soli = 26,375 %. Aktien-ETFs: 30 % Teilfreistellung. Vorabpauschale für Fonds. Verlusttopf. | ✅ `steuer/aktien_etf.py` |
| Krypto (direkt gehalten) | Privates Veräußerungsgeschäft: nach mehr als 1 Jahr Haltedauer steuerfrei. Davor persönlicher Einkommensteuersatz, Freigrenze 1.000 € pro Jahr. | ⬜ noch nicht umgesetzt |
| Optionen, Futures, CFDs | Abgeltungsteuer 26,375 %, Details je nach Produkt. | ⬜ noch nicht umgesetzt |

Ein neues Steuermodell kommt als eigene Datei nach `steuer/` (z. B. `krypto.py`), sobald eine Strategie es braucht.
