#!/bin/bash
# Notepad++ RT: after chain-arm-pgo.sh, 11-28: the CMake plugins again from a fresh configure (their variant flags now
# come through clang-cl's _CL_: NppFTP and HTMLTag replaced CMAKE_CXX_FLAGS and never got the loop-idiom workaround
# or ThinLTO) and CollectionInterface with its new patch; then the plugin list from the pgo plugins and notepad++.exe
# trusting it, and the checks.
#   bash npp-rt/build/chain-arm-pgo-fixes.sh [list base URL]
set -e
BASE=${1:-https://github.com/hamed7ir/npp-rt-plugins/releases/download/8.9.9.1}
SRC=/f/npp-rt/src
OUT='F:\npp-rt\out'
R=/f/npp-rt/out/plugins-arm-pgo
cd "$SRC"
# the plugins the plain build built with CMake (recipe CMake plugins and plugall's no-project fallback)
NAMES=$(python -I -c "
import json
plain = json.load(open(r'F:\\npp-rt\\out\\plugins-arm-plain\\results.json'))
print(','.join(sorted(n for n, v in plain.items() if v.get('rc') == 0 and '(cmake' in v.get('line', ''))))")
echo "== $(date +%T) fresh CMake configure: $NAMES"
for n in ${NAMES//,/ }; do
  [ -e "$R/_cmake/$n" ] && mv "$R/_cmake/$n" "/f/npp-rt/trash/pgo-cmake-$n-$(date +%H%M%S)"
done
python -I npp-rt/plugins/plugall.py --arch arm --variant pgo --profiles 'F:\npp-rt\pgo\plugins' --only "$NAMES,CollectionInterface" \
  --par 2 --jobs 4 | tail -25
python -I npp-rt/plugins/check-exports.py /f/cr/rt24-cr/bin/llvm-readobj.exe "$OUT\\plugins-arm-pgo" | tail -1
echo "== $(date +%T) plugin list (pgo plugins)"
python -I npp-rt/plugins/make-list.py "$OUT\\plugins-arm-pgo" "$BASE" 'F:\npp-rt\upstream\nppPluginList' 'F:\npp-rt\plugins\fetch-log.json' --arch arm | tail -2
echo "== $(date +%T) notepad++ arm pgo"
python -I npp-rt/build/build.py pgo --arch arm --jobs 8 --profile 'F:\npp-rt\pgo\notepad++.profdata' \
  --trust "$OUT\\gup-arm-thinlto\\bin\\gup.exe" --trust "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll"
echo "== $(date +%T) check"
python -I npp-rt/tools/check-pe.py /f/cr/rt24-cr/bin/llvm-readobj.exe /f/7zip-rt/device-dlls/rt81 \
  "$OUT\\arm-pgo\\bin\\notepad++.exe" "$OUT\\gup-arm-thinlto\\bin\\gup.exe" "$OUT\\shell-arm-thinlto\\NppShellRT.dll" \
  "$OUT\\icons-arm\\NppRT-icons.dll" "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll" | grep -E '^(ok|FAIL)|PROBLEM' || true
echo "== $(date +%T) done"
