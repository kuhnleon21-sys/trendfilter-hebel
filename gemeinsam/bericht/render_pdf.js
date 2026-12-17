// Wandelt einen HTML-Bericht in ein A4-PDF um (mit Seitenzahlen in der Fußzeile).
//
// Aufruf:  node render_pdf.js <bericht.html> <bericht.pdf> ["Titel in der Fußzeile"]
// Benutzt den Chromium-Browser über Playwright: Der Bericht wird wie im Browser geöffnet und „gedruckt“.
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [eingabe, ausgabe, titel = 'Trendfilter mit Hebel'] = process.argv.slice(2);
  const browser = await chromium.launch();
  const seite = await browser.newPage();
  await seite.goto('file://' + path.resolve(eingabe), { waitUntil: 'networkidle' });
  await seite.evaluate(() => document.fonts.ready);          // warten, bis die Schriften geladen sind
  await seite.pdf({
    path: ausgabe, format: 'A4', printBackground: true, preferCSSPageSize: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;color:#6B7384;width:100%;text-align:center;font-family:Arial">'
      + titel + ' · Seite <span class="pageNumber"></span> von <span class="totalPages"></span></div>',
  });
  await browser.close();
})();
