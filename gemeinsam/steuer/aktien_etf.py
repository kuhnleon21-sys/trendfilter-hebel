"""Deutsches Steuermodell für Aktien, ETFs und ETPs (Privatanleger, heutiges Recht, vereinfacht).

Kann von jeder Strategie benutzt werden, die einen ETF entweder ganz hält oder ganz verkauft
(„rein oder raus“). Strategien mit Teilverkäufen rechnen die Steuer selbst (siehe Strategie 01, Schritt 5).

Was berechnet wird:
  • Abgeltungsteuer 25 % + Soli = 26,375 % auf realisierte Gewinne (ohne Kirchensteuer)
  • Teilfreistellung: bei Aktienfonds sind 30 % des Gewinns (und Verlusts) steuerfrei, bei Swap-ETFs und ETPs 0 %
  • Verlusttopf: Verluste werden mit späteren Gewinnen verrechnet
  • Zinsen auf Cash werden jedes Jahr versteuert
  • Vorabpauschale: Für Fonds im Depot wird jedes Jahr ein Teil vorab versteuert
    (Wert am Jahresanfang × Basiszins × 0,7, höchstens der Jahresgewinn) und beim Verkauf angerechnet
  • optional der Sparer-Pauschbetrag (Freibetrag) pro Jahr
  • am Ende wird alles verkauft und versteuert
Die Steuer wird aus dem Depot bezahlt. Beträge gelten als Euro, Wechselkurse werden ignoriert.
"""

STEUERSATZ = 0.26375                  # Abgeltungsteuer + Solidaritätszuschlag
TEILFREISTELLUNG_AKTIENFONDS = 0.30   # normaler Aktien-ETF
TEILFREISTELLUNG_KEINE = 0.0          # Swap-ETF, ETP, Zertifikat

# Basiszins für die Vorabpauschale in Prozent: amtlich ab 2018,
# davor ungefähr die Rendite 10-jähriger Bundesanleihen zum Jahresbeginn (Näherung)
BASISZINS = {1993: 6.5, 1994: 5.7, 1995: 7.5, 1996: 6.0, 1997: 5.8, 1998: 5.3, 1999: 3.9, 2000: 5.3, 2001: 4.9, 2002: 5.0,
             2003: 4.3, 2004: 4.3, 2005: 3.6, 2006: 3.3, 2007: 4.0, 2008: 4.3, 2009: 3.0, 2010: 3.4, 2011: 2.9, 2012: 1.8,
             2013: 1.4, 2014: 1.9, 2015: 0.5, 2016: 0.6, 2017: 0.2, 2018: 0.87, 2019: 0.52, 2020: 0.07, 2021: 0.0,
             2022: 0.0, 2023: 2.55, 2024: 2.29, 2025: 2.53, 2026: 3.20}


def depot_nach_steuern(tage, depot_vor_steuer, investiert, teilfreistellung, ist_fonds=True,
                       start=10000.0, freibetrag=0.0, von=0, bis=None):
    """Rechnet einen Depotverlauf vor Steuern in einen Verlauf nach Steuern um.

    tage              Handelstage
    depot_vor_steuer  Depotwert vor Steuern an jedem Tag (aus der Strategie-Simulation)
    investiert        True/False je Tag: im ETF (True) oder in Cash (False)
    teilfreistellung  0,30 für Aktienfonds, 0,0 für Swap-ETFs / ETPs
    ist_fonds         True = Vorabpauschale fällt an (Fonds), False = keine (ETP)
    start             Startkapital in Euro
    freibetrag        Sparer-Pauschbetrag pro Jahr (0 = ohne)
    von, bis          Positionen in tage, falls nur ein Teilzeitraum gerechnet werden soll

    Gibt zurück: (Depotwert nach Steuern je Tag, gezahlte Steuern gesamt, Anzahl steuerpflichtiger Verkäufe)
    """
    bis = len(tage) - 1 if bis is None else bis
    wert = start
    verlusttopf = 0.0
    steuern = 0.0
    verkaeufe = 0
    im_fonds = investiert[von]
    einstand = wert                    # Kaufwert (Basis für den Gewinn beim Verkauf)
    wert_jahresanfang = wert
    gekauft_im_monat = tage[von].month if im_fonds else None
    zinsen = 0.0
    freibetrag_rest = freibetrag
    verlauf = [wert]

    def versteuern(gewinn):
        """Bucht einen Gewinn (oder Verlust) und zieht die fällige Steuer vom Depot ab."""
        nonlocal wert, verlusttopf, steuern, freibetrag_rest
        if gewinn < 0:
            verlusttopf += -gewinn
            return
        verrechnet = min(verlusttopf, gewinn)
        verlusttopf -= verrechnet
        gewinn -= verrechnet
        frei = min(freibetrag_rest, gewinn)
        freibetrag_rest -= frei
        gewinn -= frei
        steuer = gewinn * STEUERSATZ
        wert -= steuer
        steuern += steuer

    for i in range(von + 1, bis + 1):
        rendite = depot_vor_steuer[i] / depot_vor_steuer[i - 1] - 1 if depot_vor_steuer[i - 1] else -1
        vorher = wert
        wert *= 1 + rendite
        if not investiert[i - 1]:              # in Cash: der Zuwachs sind Zinsen
            zinsen += wert - vorher
        if investiert[i] != investiert[i - 1]:
            if investiert[i - 1]:              # Ausstieg: Fonds verkaufen, Gewinn versteuern
                versteuern((wert - einstand) * (1 - teilfreistellung))
                verkaeufe += 1
                im_fonds = False
            else:                              # Wiedereinstieg: Fonds kaufen
                im_fonds = True
                einstand = wert
                wert_jahresanfang = wert
                gekauft_im_monat = tage[i].month
        jahresende = i == bis or tage[i + 1].year != tage[i].year
        if jahresende:
            versteuern(zinsen)
            zinsen = 0.0
            if im_fonds and ist_fonds and i != bis:   # Vorabpauschale
                monate = 12 - gekauft_im_monat + 1 if gekauft_im_monat else 12
                basisertrag = wert_jahresanfang * BASISZINS.get(tage[i].year, 0) / 100 * 0.7 * monate / 12
                pauschale = max(0.0, min(basisertrag, wert - wert_jahresanfang))
                versteuern(pauschale * (1 - teilfreistellung))
                einstand += pauschale          # wird beim Verkauf angerechnet
            freibetrag_rest = freibetrag
            wert_jahresanfang = wert
            gekauft_im_monat = 1 if im_fonds else None
        verlauf.append(wert)
    if im_fonds:                               # am Ende alles verkaufen
        versteuern((wert - einstand) * (1 - teilfreistellung))
        verkaeufe += 1
        verlauf[-1] = wert
    return verlauf, steuern, verkaeufe
