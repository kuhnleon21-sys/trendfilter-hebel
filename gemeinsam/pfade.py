"""Gemeinsame Pfade für alle Strategien. Import: sys.path.insert(0, <repo>/gemeinsam); import pfade"""
import os

GEMEINSAM = os.path.dirname(os.path.abspath(__file__))
DATEN = os.path.join(GEMEINSAM, "daten")
INDIZES = os.path.join(DATEN, "indizes")
BERICHT = os.path.join(GEMEINSAM, "bericht")
STIL_CSS = os.path.join(BERICHT, "stil.css")
RENDER_PDF = os.path.join(BERICHT, "render_pdf.js")
