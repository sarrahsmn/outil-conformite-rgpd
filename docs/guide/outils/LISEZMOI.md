# Régénérer les versions PDF et Word du guide

Les fichiers Markdown (`guide-pedagogique.md`, `corrige-autoevaluation.md`) font foi.
Après les avoir modifiés : `sh docs/guide/outils/construire.sh`
(prérequis : pandoc, Node.js avec Playwright et Chromium).

- `reference.docx` : styles de la version Word ;
- `style.css` : mise en page de la version PDF ;
- `saut-docx.lua`, `saut-html.lua` : transforment `<!-- saut de page -->` en saut de page.
