#!/bin/sh
# Lay out an offline FX sandbox: copies Arcania's BP scripts, exposes the creature skills, installs the recording stand-in server.
# Usage: tools/sim/fx/setup.sh <dir> <arcania BP scripts dir>
#   then in <dir>: node probe.mjs cheongryong.js dragonDive 200      (writes out/dragonDive.json, prints totals)
#                  RP=<arcania RP dir> node evalpts.mjs dragonDive 110  (writes out/dragonDive_110.pts.json)
#                  RP=<arcania RP dir> python3 render.py a.png 900 600 90 0 "cr_big" out/dragonDive_110.pts.json
set -e
D=$1; SRC=$2; HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$D/out" "$D/node_modules/@minecraft"
rm -rf "$D/scripts"; cp -r "$SRC" "$D/scripts"
cp -r "$HERE/fake/server" "$HERE/fake/server-ui" "$D/node_modules/@minecraft/"
cp "$HERE/probe.mjs" "$HERE/evalpts.mjs" "$HERE/render.py" "$D/"
echo '{"type":"module"}' > "$D/package.json"
cd "$D/scripts"
echo 'export { dragon as __dragon, dragonDive as __dragonDive };' >> cheongryong.js
echo 'export { hr_fly as __hr_fly, hr_odm as __hr_odm, hr_domain as __hr_domain };' >> heukryong.js
echo 'export { soar as __soar, rapidFire as __rapidFire, crimsonDance as __crimsonDance };' >> jujak.js
echo 'export { apex as __apex, ambush as __ambush };' >> baekho.js
echo 'export { serpentDen as __serpentDen, descent as __descent };' >> hyeonmu.js
echo 'export { qq_glide as __qq_glide, qq_ult as __qq_ult, tt_ult as __tt_ult };' >> fiends.js
echo 'export { tri3 as __tri3, lv3 as __lv3, ic3 as __ic3, bal3 as __bal3 };' >> rex_skills.js
