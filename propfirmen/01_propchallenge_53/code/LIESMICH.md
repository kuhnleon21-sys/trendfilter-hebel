# Code von Propchallenge 53 % (ohne Hebel) – so hängt alles zusammen

```
daten_laden.py              Lädt die Kurse der 22 Aktien, SPY und ^IRX von Yahoo (liegen nicht im Repo)
   │
grundlagen.py               Signale der Strategie (wie im Notebook) und simuliere() Tag für Tag
   │
   ├─ schritt1_testregeln.py    Testregeln: eigenes Depot und Prop-Fall (0 / 0,02 / 0,05 % Kosten)  →  report/testregeln.json
   └─ schritt2_challenges.py    100 Prop-Challenges, festes und trailing Limit                     →  report/challenges.json
                                   └─ bericht1_challenges.py  →  ../berichte/Prop_Challenges_100.pdf
```

| Datei | Beantwortet die Frage |
|---|---|
| `grundlagen.py` | Was macht die Strategie jede Woche, und wie entwickelt sich das Konto? |
| `schritt1_testregeln.py` | Besteht sie die Testregeln des Repos? Wie sieht es ohne Kosten und Steuern aus? |
| `schritt2_challenges.py` | Wie oft und wie schnell besteht sie eine Prop-Challenge? |
| `bericht1_challenges.py` | Baut den PDF-Bericht |
| `alles_neu_berechnen.sh` | Lädt fehlende Daten, rechnet alles neu, baut das PDF (gut 1 Minute) |

Braucht Python mit `numpy` und `pandas`, für das PDF Node.js mit Playwright.
