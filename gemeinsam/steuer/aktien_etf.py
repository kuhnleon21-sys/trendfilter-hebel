"""Deutsches Steuermodell für Aktien, ETFs und ETPs (Privatanleger, heutiges Recht).

TAX   : Abgeltungsteuer 25 % + Soli 5,5 % darauf = 26,375 % (ohne Kirchensteuer)
BASIS : Basiszins für die Vorabpauschale in Prozent (amtlich ab 2018, davor angenähert)
TF_AKTIENFONDS / TF_KEINE : Teilfreistellung
Die Simulation selbst steht in strategien/01_trendfilter_hebel/code/tax_test.py (taxsim).
"""

TF_AKTIENFONDS = 0.30
TF_KEINE = 0.0
TAX = 0.26375
# Basiszins proxy: official values from 2018, before that roughly the German 10y Bund yield at the start of the year
BASIS = {1993: 6.5, 1994: 5.7, 1995: 7.5, 1996: 6.0, 1997: 5.8, 1998: 5.3, 1999: 3.9, 2000: 5.3, 2001: 4.9, 2002: 5.0,
         2003: 4.3, 2004: 4.3, 2005: 3.6, 2006: 3.3, 2007: 4.0, 2008: 4.3, 2009: 3.0, 2010: 3.4, 2011: 2.9, 2012: 1.8,
         2013: 1.4, 2014: 1.9, 2015: 0.5, 2016: 0.6, 2017: 0.2, 2018: 0.87, 2019: 0.52, 2020: 0.07, 2021: 0.0,
         2022: 0.0, 2023: 2.55, 2024: 2.29, 2025: 2.53, 2026: 3.20}
