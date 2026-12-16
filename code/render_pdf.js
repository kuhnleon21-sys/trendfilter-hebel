// Usage: node render_pdf.js <input.html> <output.pdf>
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [inp, out] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + path.resolve(inp), { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: out, format: 'A4', printBackground: true, preferCSSPageSize: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;color:#6B7384;width:100%;text-align:center;font-family:Arial">Trendfilter mit Hebel · Seite <span class="pageNumber"></span> von <span class="totalPages"></span></div>' });
  await b.close();
})();
