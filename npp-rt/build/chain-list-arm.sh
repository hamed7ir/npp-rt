#!/bin/bash
# Notepad++ RT: the ARM plugin list again (make-list.py changed the zip names), then notepad++.exe ARM PGO relinked
# to trust it (gup unchanged), check-pe. The x64 build trusts upstream's x64 list: not touched.
#   bash npp-rt/build/chain-list-arm.sh [list base URL]
set -e
BASE=${1:-https://github.com/hamed7ir/npp-rt-plugins/releases/download/8.9.9.1}
SRC=/f/npp-rt/src
OUT='F:\npp-rt\out'
cd "$SRC"
echo "== $(date +%T) plugin list (pgo plugins)"
Z=/f/npp-rt/out/plugins-arm-pgo/_list/zips
mkdir -p /f/npp-rt/trash
[ -e "$Z" ] && mv "$Z" "/f/npp-rt/trash/pgo-zips-$(date +%Y%m%d-%H%M%S)"   # only the new names stay
python -I npp-rt/plugins/make-list.py "$OUT\\plugins-arm-pgo" "$BASE" 'F:\npp-rt\upstream\nppPluginList' 'F:\npp-rt\plugins\fetch-log.json' --arch arm | tail -2
echo "== $(date +%T) notepad++ arm pgo"
python -I npp-rt/build/build.py pgo --arch arm --jobs 8 --profile 'F:\npp-rt\pgo\notepad++.profdata' \
  --trust "$OUT\\gup-arm-thinlto\\bin\\gup.exe" --trust "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll" | tail -2
echo "== $(date +%T) check"
python -I npp-rt/tools/check-pe.py /f/cr/rt24-cr/bin/llvm-readobj.exe /f/7zip-rt/device-dlls/rt81 \
  "$OUT\\arm-pgo\\bin\\notepad++.exe" "$OUT\\gup-arm-thinlto\\bin\\gup.exe" "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll" | grep -E '^(ok|FAIL)|PROBLEM' || true
echo "== $(date +%T) done"
