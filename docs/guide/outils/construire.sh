#!/bin/sh
# Régénère les versions Word et PDF du guide et du corrigé à partir des fichiers Markdown.
# Prérequis : pandoc, Node.js avec Playwright et Chromium. Usage : sh docs/guide/outils/construire.sh
set -e
ICI=$(cd "$(dirname "$0")" && pwd)
GUIDE=$(dirname "$ICI")
TMP=$(mktemp -d)
cd "$GUIDE"
for f in guide-pedagogique corrige-autoevaluation; do
  opt=""; [ "$f" = guide-pedagogique ] && opt="--toc --toc-depth=2"
  pandoc "$f.md" $opt -M toc-title=Sommaire --reference-doc="$ICI/reference.docx" --lua-filter="$ICI/saut-docx.lua" --resource-path=. -o "$f.docx"
  pandoc "$f.md" -s $opt --embed-resources --css="$ICI/style.css" --lua-filter="$ICI/saut-html.lua" --resource-path=. -o "$TMP/$f.html"
done
node "$ICI/pdf.js" "$TMP" "$GUIDE"
rm -rf "$TMP"
echo "Fichiers régénérés dans $GUIDE"
