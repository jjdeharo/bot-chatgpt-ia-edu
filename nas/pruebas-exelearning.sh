#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Prepara en el NAS lo que usa el Mochuelo para probar recetas de eXeLearning en la revisión semanal (ADR 0061):
# una copia de la última versión publicada de eXeLearning con su orden de exportar (nas/exe-exportar.py), y
# Chromium y Firefox con Playwright. Todo en /volume1/docker/pruebas-exelearning, aparte del sistema:
#
#   v4.0.6/        la versión publicada, con sus dependencias (bun install, bundle:vendor y la orden en dist/cli.js)
#   node/          Node 22: Playwright no funciona con el Node 18 del NAS, que no se toca
#   playwright/    Playwright (se usa con «import { chromium, firefox } from "playwright"» desde un .mjs de aquí)
#   navegadores/   Chromium y Firefox de Playwright
#
# Sin argumentos, prepara la última etiqueta v* que no esté y borra las anteriores. Se puede repetir sin miedo.
# Ocupaba 3,1 GB el 02-12-2026 (1,9 eXeLearning, 1 los navegadores, 0,2 Node).
set -euo pipefail
RAIZ=/volume1/docker/pruebas-exelearning
FUENTE=/volume1/docker/memoria-telegram/repos/exelearning   # el clon que ya mantiene memoria-telegram
export PATH="$HOME/.local/bin:$PATH" PLAYWRIGHT_BROWSERS_PATH="$RAIZ/navegadores"
mkdir -p "$RAIZ"; cd "$RAIZ"

git -C "$FUENTE" fetch -q --tags 2>/dev/null || true
V=$(git -C "$FUENTE" tag --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -1)
if [ ! -f "$V/dist/cli.js" ]; then
  rm -rf "$V"
  git clone -q --depth 1 --branch "$V" "file://$FUENTE" "$V" 2>/dev/null
  (cd "$V" && bun install >/dev/null && bun run bundle:vendor >/dev/null &&
    bun build src/cli/index.ts --outfile dist/cli.js --target bun --external kysely --external 'kysely/*' --external jsdom >/dev/null)
  for viejo in v*; do [ "$viejo" != "$V" ] && rm -rf "$viejo"; done
fi

if [ ! -x node/bin/node ]; then
  N=$(curl -s https://nodejs.org/dist/index.json | python3 -c 'import json,sys; print(next(r["version"] for r in json.load(sys.stdin) if r["lts"] and r["version"].startswith("v22")))')
  mkdir -p node; curl -s "https://nodejs.org/dist/$N/node-$N-linux-x64.tar.xz" | tar -xJ -C node --strip-components=1
fi
mkdir -p playwright
[ -f playwright/package.json ] || echo '{"name":"pruebas","private":true}' > playwright/package.json
(cd playwright && bun add playwright >/dev/null && ../node/bin/node node_modules/playwright/cli.js install chromium firefox >/dev/null)
echo "Preparado: eXeLearning $V, $(node/bin/node --version), Playwright $(cd playwright && ../node/bin/node node_modules/playwright/cli.js --version). Ocupa $(du -sh "$RAIZ" | cut -f1)."
