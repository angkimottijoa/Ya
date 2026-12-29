#!/bin/sh
# Offline boss engine tests. Usage: tools/sim/boss2_setup.sh <scratch dir> <dir with the original Arcania BP scripts> [boss key …]
# Builds the scratch folder (stand-in server + the add-on's boss2 files) and runs boss2_engine.mjs, then boss2_smoke.mjs.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ADD="$HERE/../../arcania/add/bp/scripts"; D="$1"; ORIG="$2"; shift 2
mkdir -p "$D/node_modules/@minecraft/server" "$D/scripts"
echo '{"type":"module"}' > "$D/package.json"
echo '{"name":"@minecraft/server","type":"module","main":"index.mjs"}' > "$D/node_modules/@minecraft/server/package.json"
cp "$HERE/boss2_fake/server.mjs" "$D/node_modules/@minecraft/server/index.mjs"
rm -f "$D"/scripts/boss2*.js
cp "$HERE/boss2_fake/bosses.mjs" "$D/scripts/bosses.js"
echo 'export const data = () => ({ lv: globalThis.__plv ?? 1 });' > "$D/scripts/player.js"   # (whose level: one no higher than the bosss own, unless a test says)
cp "$ORIG/levels.js" "$D/scripts/"; cp "$ORIG/dboss_table.js" "$D/"
if [ -n "$DEFS" ]; then cp "$ADD/boss2.js" "$ADD/boss2_kit.js" "$ADD/boss2_fx.js" "$ADD/$DEFS" "$D/scripts/"; else cp "$ADD"/boss2*.js "$D/scripts/"; fi   # DEFS=boss2_defs_02.js: only that definition file
cp "$HERE/boss2_engine.mjs" "$HERE/boss2_smoke.mjs" "$D/"
cd "$D"
if [ $# -eq 0 ] && [ -z "$DEFS" ]; then node boss2_engine.mjs | grep -v "^ok" ; fi
node boss2_smoke.mjs "$@"
