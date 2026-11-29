#!/bin/bash
# Notepad++ RT, 11-29: Plugins Admin downloads. gup with CURLOPT_FAILONERROR (an HTTP 404 is a failed download, not a
# saved error page), the ARM plugin list with GitHub-safe zip names ("+" -> "p"), then both notepad++.exe PGO builds
# again, trusting the new gup and lists (the profiles are the same: only the trust header changes).
#   bash npp-rt/build/chain-download-fix.sh [list base URL]
set -e
BASE=${1:-https://github.com/hamed7ir/npp-rt-plugins/releases/download/8.9.9.1}
SRC=/f/npp-rt/src
OUT='F:\npp-rt\out'
cd "$SRC"
for A in arm x64; do
  echo "== $(date +%T) gup $A thinlto"
  python -I npp-rt/build/gupbuild.py 'F:\npp-rt\upstream\wingup' --arch $A --variant thinlto --jobs 8 | tail -1
done
echo "== $(date +%T) plugin list (pgo plugins, GitHub-safe zip names)"
Z=/f/npp-rt/out/plugins-arm-pgo/_list/zips
[ -e "$Z" ] && mv "$Z" "/f/npp-rt/trash/pgo-zips-$(date +%Y%m%d-%H%M%S)"   # only the new names stay
python -I npp-rt/plugins/make-list.py "$OUT\\plugins-arm-pgo" "$BASE" 'F:\npp-rt\upstream\nppPluginList' 'F:\npp-rt\plugins\fetch-log.json' --arch arm | tail -2
echo "== $(date +%T) notepad++ arm pgo"
python -I npp-rt/build/build.py pgo --arch arm --jobs 8 --profile 'F:\npp-rt\pgo\notepad++.profdata' \
  --trust "$OUT\\gup-arm-thinlto\\bin\\gup.exe" --trust "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll" | tail -2
echo "== $(date +%T) notepad++ x64 pgo"
python -I npp-rt/build/build.py pgo --arch x64 --jobs 8 --profile 'F:\npp-rt\pgo-x64\notepad++.profdata' \
  --trust "$OUT\\gup-x64-thinlto\\bin\\gup.exe" --trust "$OUT\\plugins-x64-plain\\_list\\nppPluginList.dll" | tail -2
echo "== $(date +%T) check"
python -I npp-rt/tools/check-pe.py /f/cr/rt24-cr/bin/llvm-readobj.exe /f/7zip-rt/device-dlls/rt81 \
  "$OUT\\arm-pgo\\bin\\notepad++.exe" "$OUT\\gup-arm-thinlto\\bin\\gup.exe" "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll" | grep -E '^(ok|FAIL)|PROBLEM' || true
echo "== $(date +%T) done"
