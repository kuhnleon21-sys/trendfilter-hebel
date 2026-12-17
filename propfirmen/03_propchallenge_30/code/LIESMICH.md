# Code von Propchallenge 30 % (1,25x Hebel) – so hängt alles zusammen

Gleicher Code wie in `../../01_propchallenge_53/code/`, aber in sich vollständig, damit beide Varianten unabhängig bleiben.
Unterschied: `HEBEL = 1.25` in `schritt2_challenges.py`, dazu Schritt 3 (Vergleich der Hebelstufen). Die Prüfung nach den Testregeln liegt nur in Ordner 01.

```
daten_laden.py              Lädt die Kurse der 22 Aktien, SPY und ^IRX von Yahoo (liegen nicht im Repo)
   │
grundlagen.py               Signale der Strategie (wie im Notebook) und simuliere() Tag für Tag
   │
   ├─ schritt2_challenges.py      100 Prop-Challenges mit 1,25x Hebel, festes und trailing Limit  →  report/challenges.json
   └─ schritt3_hebel_vergleich.py Hebelstufen 1x bis 3x im Vergleich                               →  report/hebel_vergleich.json
                                     └─ bericht1_challenges.py  →  ../berichte/Prop_Challenges_100_Hebel_1_25.pdf
```

| Datei | Beantwortet die Frage |
|---|---|
| `grundlagen.py` | Was macht die Strategie jede Woche, und wie entwickelt sich das Konto? |
| `schritt2_challenges.py` | Wie oft und wie schnell besteht sie eine Prop-Challenge mit 1,25x Hebel? |
| `schritt3_hebel_vergleich.py` | Warum 1,25x? Wie verhalten sich 1x bis 3x? |
| `bericht1_challenges.py` | Baut den PDF-Bericht |
| `alles_neu_berechnen.sh` | Lädt fehlende Daten, rechnet alles neu, baut das PDF (gut 1 Minute) |

Braucht Python mit `numpy` und `pandas`, für das PDF Node.js mit Playwright.
