// Convertit les pages HTML du guide en PDF avec Chromium (Playwright).
// Usage : node pdf.js <dossier des HTML> <dossier de sortie>
const path = require('path');
const { chromium } = require('playwright');
const [src, dest] = process.argv.slice(2);
const pied = '<div style="font-size:7pt;color:#5b6b7f;width:100%;padding:0 16mm;display:flex;justify-content:space-between">'
  + '<span>Outil interne de conformité RGPD – guide pédagogique du prototype</span>'
  + '<span>Page <span class="pageNumber"></span> / <span class="totalPages"></span></span></div>';
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  for (const n of ['guide-pedagogique', 'corrige-autoevaluation']) {
    await p.goto('file://' + path.resolve(src, n + '.html'));
    await p.pdf({ path: path.resolve(dest, n + '.pdf'), format: 'A4', printBackground: true, displayHeaderFooter: true,
      headerTemplate: '<span></span>', footerTemplate: pied,
      margin: { top: '16mm', bottom: '18mm', left: '16mm', right: '16mm' } });
  }
  await b.close();
})();
