# Bot-Leitfaden: Grundgerüst für jeden neuen Trading-Bot

Dieser Leitfaden ist der **Fahrplan für jedes neue Bot-Projekt**: Aktien, ETFs, Krypto, Daytrading oder Prop Firm.
Er sagt, **welche Schritte in welcher Reihenfolge** kommen und **was in jedem Schritt geprüft wird**.

Er ist eine **Leitlinie, kein Korsett**:

- 🔒 **Pflicht**: gilt für jeden Bot, egal welcher Markt. Wer das überspringt, macht sich etwas vor.
- 🔧 **Spielraum**: Richtwert. Darf je nach Bot angepasst werden, die Abweichung wird **im Steckbrief begründet**.

Die genauen Backtest-Annahmen (Kosten, Steuern, Daten) stehen in [TESTREGELN.md](TESTREGELN.md).
Zum Abhaken pro Projekt: [Checkliste zum Kopieren](gemeinsam/vorlage_bot_checkliste.md).

---

## Der Weg in 9 Schritten

| # | Schritt | Kernfrage | Status danach |
|---|---|---|---|
| 1 | Idee | Welche **prüfbare Frage** stelle ich? | 💡 Idee |
| 2 | Daten | Habe ich **saubere** Kurse für genug Jahre? | |
| 3 | Regeln programmieren | Kann ein Computer die Regeln **ohne Rückfrage** ausführen? | |
| 4 | Backtest | Was wäre in der Vergangenheit passiert, **mit Kosten**? | 🔬 Backtest |
| 5 | Auswerten | Lohnt sich das **mehr als Kaufen und Halten**? | |
| 6 | Robustheit | War es nur **Glück**? (Monte-Carlo, Zufallsreihenfolge) | |
| 7 | Überanpassung prüfen | Funktioniert es auch auf Daten, die ich **nicht kannte**? | |
| 8 | Papierhandel | Läuft der Bot technisch sauber, **ohne echtes Geld**? | 🟡 Papierhandel |
| 9 | Live und überwachen | Wann **bremse** ich, wann **stoppe** ich? | 🟢 Live mit kleinem Geld |

**Grundsatz:** Erst wenn alle Schritte erledigt sind, kommt echtes Geld. Scheitert ein Schritt, ist das
ein **gutes Ergebnis**: Es spart Zeit und Geld. Die Idee wandert dann nach `verworfen/` mit kurzer Begründung.

---

## Schritt 1: Idee

🔒 **Pflicht**
- Die Idee als **Frage formulieren**, die mit Daten mit Ja oder Nein beantwortet werden kann.
  Beispiel: „Bringt es mehr, nur über dem 200-Tage-Durchschnitt investiert zu sein, als immer investiert zu sein?“
- In einem Satz aufschreiben, **warum** das funktionieren sollte. Ohne Begründung ist ein guter Backtest meist Zufall.
- Festlegen, mit **was** verglichen wird (meist Kaufen und Halten im selben Markt).

🔧 **Spielraum**
- Quellen für Ideen: Forschungsarbeiten (z. B. SSRN; nur die Zusammenfassung lesen, dann die einfachste testbare Version ableiten),
  eigene Beobachtungen, bekannte Strategie-Familien.
- Die Strategie-Familie kennen hilft beim Einschätzen der Risiken:

| Familie | Grundidee | Typische Schwäche |
|---|---|---|
| Trendfolge / Momentum | Was steigt, steigt weiter | Verliert in Seitwärtsphasen |
| Rückkehr zum Mittelwert | Was zu weit lief, kommt zurück | Gefährlich, wenn ein echter Trend startet |
| Kalender-Effekte | Wiederkehrende Muster (Uhrzeit, Wochentag, Monat) | Effekt kann verschwinden |
| Swing | Bewegungen über Tage bis Wochen mitnehmen | Übernacht-Risiko |
| Ereignisse | Reaktion auf Zahlen, Zinsentscheide | Schwer zu testen, wenig Fälle |
| Relative Werte / Paare | Abstand zwischen zwei ähnlichen Werten | Zusammenhang kann brechen |
| Machine Learning | Muster vom Computer finden lassen | Sehr hohes Risiko der Überanpassung |

---

## Schritt 2: Daten

🔒 **Pflicht**
- Daten prüfen: **Lücken, Ausreißer, Splits/Dividenden** richtig drin?
- Die Datenquelle und den Zeitraum im Steckbrief notieren.
- Rohdaten **nicht** ins Repo (Lade-Skript statt Datei, siehe `gemeinsam/daten/`).

🔧 **Spielraum**

| Bot-Art | Richtwert Historie |
|---|---|
| Langfristig (Tagesdaten, wenige Wechsel im Jahr) | so lang wie möglich, mindestens 20 Jahre mit mehreren Crashs |
| Swing / Aktien (Tages- oder Wochendaten) | mindestens 10 Jahre |
| Daytrading (Minutendaten) | 5 bis 10 Jahre ideal; sauberer kurzer Zeitraum schlägt langen unsauberen |
| Krypto | was es gibt, aber Phasen getrennt betrachten (die Anfangsjahre sind kaum vergleichbar) |

Kostenlose Daten (Yahoo usw.) reichen zum Lernen und für erste Tests. Bezahlte Daten erst, wenn eine Idee vielversprechend ist.

---

## Schritt 3: Regeln programmieren

🔒 **Pflicht**: Jede Strategie hat genau **drei Teile**, alle eindeutig:

1. **Einstieg**: Wann genau wird gekauft? (Bedingung, Uhrzeit, welches Instrument)
2. **Ausstieg**: Wann wird verkauft? (Gewinnziel, Stopp, Zeit, Signal)
3. **Positionsgröße**: Wie viel?

Test für „eindeutig“: Zwei verschiedene Programme müssen **exakt dieselben Trades** machen.
„Kaufen, wenn es stark aussieht“ ist keine Regel. „Kaufen, wenn der Schlusskurs über dem 200-Tage-Durchschnitt liegt“ ist eine.

🔒 **Kein Blick in die Zukunft**: Das Signal entsteht mit Daten bis Zeitpunkt t, gehandelt wird frühestens danach.

🔧 **Spielraum**
- **Einfach anfangen**: fester Stopp, festes Ziel, feste Größe. Erst wenn ein Vorteil sichtbar ist, verfeinern
  (z. B. Stopp abhängig von der Schwankung, ATR).
- Sprache und Werkzeug sind egal (Python, MT5, TradingView …). Wichtig ist nur, dass die Regeln objektiv und wiederholbar sind.
- Code so schreiben, dass ein Mensch ihn nachvollziehen kann (deutsche Namen, nummerierte Schritte, `LIESMICH.md` im Code-Ordner).

---

## Schritt 4: Backtest

🔒 **Pflicht**
- Automatisch über den **ganzen** Zeitraum, nicht „von Hand durch den Chart scrollen“.
- **Mit Kosten**: Kommission, Spread, Schlupf, Finanzierung. Ohne Kosten sieht fast alles gut aus.
- Die Regeln sind **vor** dem Test festgelegt und werden danach nicht stillschweigend geändert.

🔧 **Spielraum**: Kosten und Steuern hängen vom Markt ab

| Bot-Art | Kosten | Steuern |
|---|---|---|
| ETFs / Aktien (eigenes Depot) | 0,1 % je Kauf/Verkauf (siehe Testregeln) | Deutsches Modell, `gemeinsam/steuer/` |
| Daytrading | Kommission **plus Spread und Schlupf pro Trade**: hier entscheidet sich fast alles | wie oben, häufiges Handeln kostet viel |
| Prop Firm | Spread und Übernachtgebühren (zur Sicherheit 0,02 bis 0,05 % je Seite) | keine pro Trade, aber Auszahlungen sind Einkommen |
| Krypto | Börsengebühr + Spread | steuerfrei nach 1 Jahr Haltedauer, sonst Einkommensteuer (Freigrenze 1.000 €) |

---

## Schritt 5: Auswerten

🔒 **Pflicht**: Diese Kennzahlen stehen in jedem Steckbrief:

| Kennzahl | Was sie sagt | Gut ist … |
|---|---|---|
| Rendite pro Jahr (nach Kosten, ggf. nach Steuern) | Was am Ende übrig bleibt | mehr als der Vergleich |
| Größter Einbruch (Max. Drawdown) | Wie weh es zwischendurch tut | so klein wie möglich und **für mich aushaltbar** |
| Kapitalkurve | Verlauf über die Zeit | gleichmäßig nach oben, keine einzelne Glücksphase |
| Vergleich mit Kaufen und Halten | Lohnt sich der Aufwand? | Strategie vorne oder deutlich weniger Risiko |

🔒 **Pflicht bei Bots mit vielen Trades** (Daytrading, Swing, Prop):

| Kennzahl | Gut ist … |
|---|---|
| **Durchschnitts-Trade** (Gewinn ÷ Anzahl Trades) | **deutlich größer als die Kosten pro Trade**. Liegt er nahe an den Kosten, frisst die Realität ihn auf |
| Trefferquote | allein egal: 30 % Treffer reichen, wenn Gewinner 3- bis 4-mal so groß sind wie Verlierer |
| Profitfaktor (Summe Gewinne ÷ Summe Verluste) | Richtwert **1,2 bis 2**. Unter 1,2 ist es dünn, über 2 ist es verdächtig (Überanpassung?) |

🔧 **Spielraum**: Zusätzliche Kennzahlen (Sharpe, Anteil der 10-Jahres-Zeiträume vorne, Crashs einzeln)
je nach Bot. Die Bestanden-Kriterien für das eigene Depot stehen in [TESTREGELN.md](TESTREGELN.md#3-wann-gilt-ein-test-als-bestanden).

---

## Schritt 6: Robustheit (Monte-Carlo)

Ein Backtest ist **eine** mögliche Geschichte. Die Monte-Carlo-Simulation spielt **tausende andere** durch,
um zu sehen, ob das Ergebnis Glück war.

🔒 **Pflicht**
- Mindestens **1.000 Durchläufe** (besser 10.000).
- Prüfen:
  - Der **Median** (mittleres Ergebnis) ist im Plus.
  - Höchstens **5 bis 10 %** der Durchläufe enden im Minus.
  - Den **schlechtesten realistischen Einbruch** ablesen (95. Perzentil): Halte ich das aus, finanziell und nerven-mäßig?
  - Die Ergebnisse liegen **nah beieinander**. Eine sehr breite Streuung bedeutet einen instabilen Bot.

🔧 **Spielraum**: Methode passend zum Bot

| Bot-Art | Methode |
|---|---|
| Viele Trades (Daytrading, Swing) | **Trades mischen** (Reihenfolge zufällig) und **Trades ziehen mit Zurücklegen** |
| Wenige Wechsel (Trendfilter, Langfrist) | Trades sind zu wenige. Stattdessen **Zeitblöcke ziehen** (z. B. Monate oder Jahre zufällig neu zusammensetzen) |
| Prop Firm | Zusätzlich **Challenges nachspielen** mit gestaffeltem Start: Wie oft erreiche ich das Ziel, **bevor** ich ein Firmenlimit reiße? |

Die Einbruch-Werte aus der Monte-Carlo-Simulation sind die Grundlage für die **Positionsgröße** (Schritt 9) und die **Stopp-Regeln** (Schritt 9).

---

## Schritt 7: Überanpassung prüfen

Überanpassung bedeutet: Die Strategie ist an die Vergangenheit angepasst statt an einen echten Vorteil.
Sie sieht im Backtest toll aus und versagt live.

🔒 **Pflicht**
- **Einfach halten**: Jede Regel braucht eine logische Begründung. Keine Filter nur, weil die Kurve dann schöner aussieht.
- **Daten aufteilen**: Entwickelt wird auf den ersten **80 %**, geprüft auf den letzten **20 %** (die vorher nicht angeschaut wurden).
  Funktioniert es nur auf den ersten 80 %, ist das ein Warnsignal.
- **Nachbarwerte testen**: Wenn 200 Tage gut sind, müssen 150 und 250 Tage auch ordentlich sein.
  Ist nur genau ein Wert gut, war es Zufall.

🔧 **Spielraum**
- Optimieren erst **grob** (große Schritte, weiter Bereich), dann **fein** (enger Bereich um die guten Werte).
  Nie tausende Kombinationen durchprobieren: Irgendeine sieht immer zufällig toll aus.
- Aufteilung 80/20 oder 85/15, je nach Datenmenge.
- Wenn genug Trades da sind: den Durchschnitts-Trade der ersten 80 % mit dem der letzten 20 % vergleichen. Er sollte ähnlich sein.
- Einstellungen nach dem Festlegen **mindestens 1 Monat** nicht verändern. Ständiges Nachjustieren jagt der Vergangenheit hinterher.

---

## Schritt 8: Papierhandel

🔒 **Pflicht**
- Bevor echtes Geld fließt, läuft der Bot auf einem **Demo- oder Papierkonto**.
- Prüfen: Kommen die Signale zur richtigen Zeit? Werden Orders richtig ausgeführt? Stimmen die Preise ungefähr mit dem Backtest?
- Ein **Tagebuch** führen: Was hat der Bot gemacht, was hätte er laut Backtest gemacht?

🔧 **Spielraum**: Dauer

| Bot-Art | Richtwert |
|---|---|
| Daytrading | mindestens 1 Woche (genug Trades für die Technik) |
| Swing / Prop | 8 bis 12 Wochen |
| Langfrist (wenige Wechsel) | Technik testen, indem man das Signal regelmäßig mitrechnet. Auf den ersten echten Wechsel muss man nicht warten |

🔒 **Freigabe**: Der Wechsel von Papier zu echtem Geld passiert **nur nach meiner ausdrücklichen Entscheidung**,
nie automatisch.

---

## Schritt 9: Live gehen, überwachen, stoppen

### Positionsgröße

🔒 **Pflicht**: Die Größe richtet sich nach dem Risiko, nicht nach dem Wunschgewinn.

> **Größe = Verlust, den ich verkraften kann ÷ schlechtester realistischer Einbruch pro Einheit (aus Monte-Carlo)**
>
> Beispiel: Ich verkrafte 2.000 € Verlust. Der Bot hat pro Einheit einen realistischen schlimmsten Einbruch von 1.000 €.
> Dann handle ich 2 Einheiten.

🔧 **Spielraum**: Anfangs bewusst **kleiner** starten und erst nach einigen Monaten ohne Auffälligkeiten erhöhen.
Bei Prop Firms richtet sich die Größe nach dem **Puffer bis zum Firmenlimit**, nicht nach dem Kontostand.

### Überwachen

🔒 **Pflicht**: Zwei Dinge regelmäßig mit dem Backtest vergleichen:

1. **Durchschnitts-Trade bzw. Rendite live**: Nähert er sich über die Zeit dem Backtest an?
   Richtwert: nach **3 Monaten** erste Anzeichen, nach **6 Monaten** sollte es passen.
   Wenn nicht, fragen: Überangepasst? Hat sich der Markt geändert? Gab es so eine Phase im Backtest schon?
2. **Einbruch live**: Ist er größer als im Backtest erwartet?

🔒 **Keine Eingriffe von Hand.** Änderungen werden im Backtest ausprobiert, **nie** am laufenden Bot.

### Bremsen und Stoppen

🔒 **Pflicht**: Die Stopp-Regeln werden **vor dem Start** festgelegt und im Steckbrief notiert.

| Auslöser | Was passiert |
|---|---|
| Einbruch live erreicht das **75. Perzentil** der Monte-Carlo-Einbrüche | **Bremsen**: Positionsgröße verkleinern |
| Einbruch live erreicht das **95. Perzentil** | **Harter Stopp**: Bot sofort pausieren, nicht verhandelbar |
| Letzte ~5 Monate (aufs Jahr gerechnet) deutlich schlechter als langfristig | **Prüfen** (kein automatischer Stopp): Gab es das im Backtest auch schon? Ist es erklärbar? |

**Wieder starten** nach einer Pause, wenn:
- die letzten ~5 Monate wieder im Plus sind,
- die letzten 12 Monate im Plus sind,
- und die letzten 3 Monate besser laufen als der langfristige Schnitt.

Pausieren heißt **nicht löschen**.

🔧 **Spielraum**
- Prozentwerte und Zeiträume an die Handelshäufigkeit anpassen. Beim Daytrading zählt man eher in Trades
  (nach 10, 20, 30, 40 Trades) als in Monaten.
- Bei Prop Firms liegt das Firmenlimit oft **vor** dem 95. Perzentil. Dann gilt: **eigener Stopp früher als das Firmenlimit**.

---

## Mehrere Bots gleichzeitig

🔒 **Pflicht**
- Bots sollen sich **ergänzen**, nicht dasselbe doppelt machen. 10 Trendstrategien auf den S&P 500 sind **keine** Streuung,
  sondern 10-faches Risiko.
- Gemeinsam überwachen: **Gesamtgewinn, Gesamteinbruch, Gleichlauf (Korrelation)**. Kaufen zwei Bots oft gleichzeitig,
  verdoppelt sich das Risiko.

🔧 **Spielraum**: Gute Mischung aus verschiedenen
- **Familien** (Trend + Mittelwert + Kalender),
- **Märkten** (Aktien, Anleihen, Gold, Krypto),
- **Zeitrahmen** (langfristig + kurzfristig).

Achtung: Eine Logik, die bei Aktien funktioniert, funktioniert nicht automatisch bei Krypto oder Rohstoffen. Jeder Markt wird einzeln getestet.

---

## Besonderheiten nach Bot-Art (Kurzüberblick)

| | Langfrist / ETF | Swing / Aktien | Daytrading | Prop Firm | Krypto |
|---|---|---|---|---|---|
| **Größte Gefahr** | Lange Phasen hinter Kaufen und Halten | Übernacht-Lücken | **Kosten** fressen den Vorteil | **Firmenlimit** reißen | Extreme Schwankung, Börsenrisiko |
| **Wichtigste Kennzahl** | Rendite nach Steuern vs. Kaufen und Halten | Profitfaktor, Einbruch | Durchschnitts-Trade vs. Kosten | Bestehensquote, Tage bis Ziel | Einbruch, Rendite nach Steuer |
| **Monte-Carlo** | Zeitblöcke | Trades | Trades | Challenges nachspielen | Zeitblöcke oder Trades |
| **Steuern** | Abgeltungsteuer, Vorabpauschale | Abgeltungsteuer | Abgeltungsteuer | Auszahlung = Einkommen | 1 Jahr halten = steuerfrei |
| **Beispiel im Repo** | [Strategie 01](strategien/01_trendfilter_hebel/STECKBRIEF.md) | – | [verworfen](verworfen/LIESMICH.md) (ORB, VWAP) | [Prop Firms](propfirmen/LIESMICH.md) | – |

---

## Neues Bot-Projekt starten: so geht's

1. Ordner anlegen: `strategien/NN_name/` (bzw. `propfirmen/NN_name/`), darin `code/` und `berichte/`.
2. [Checkliste](gemeinsam/vorlage_bot_checkliste.md) in den Ordner kopieren und unterwegs abhaken.
3. [Steckbrief-Vorlage](gemeinsam/vorlage_steckbrief.md) als `STECKBRIEF.md` kopieren und Idee + Regeln **vor dem Test** eintragen.
4. Schritte 1 bis 9 abarbeiten. Abweichungen vom Leitfaden im Steckbrief begründen.
5. Zeile in der Strategie-Tabelle der [README](README.md) eintragen. Gescheitert → nach `verworfen/` mit Begründung.

Keine Anlage- oder Steuerberatung. Backtests zeigen die Vergangenheit, nicht die Zukunft.
