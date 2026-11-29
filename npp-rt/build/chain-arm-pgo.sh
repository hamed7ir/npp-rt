#!/bin/bash
# Notepad++ RT: the ARM32 PGO release chain, after pgo-merge.py made F:\npp-rt\pgo\notepad++.profdata and
# F:\npp-rt\pgo\plugins\<name>.profdata from his PGO kit's pgo folder:
#   gup.exe + NppShellRT.dll (ThinLTO: no profiles) -> NppRT-icons.dll -> every plugin (pgo: ThinLTO with its profile
#   where it has one, else ThinLTO alone) -> plugin list (zips + nppPluginList.dll) from those -> notepad++.exe (pgo:
#   ThinLTO + its profile) trusting gup + list -> checks
#   bash npp-rt/build/chain-arm-pgo.sh [list base URL]
set -e
BASE=${1:-https://github.com/hamed7ir/npp-rt-plugins/releases/download/8.9.9.1}
SRC=/f/npp-rt/src
OUT='F:\npp-rt\out'
PROF='F:\npp-rt\pgo\notepad++.profdata'
[ -e /f/npp-rt/pgo/notepad++.profdata ] || { echo "no $PROF: run npp-rt/pgo/pgo-merge.py first"; exit 1; }
cd "$SRC"
echo "== $(date +%T) gup arm thinlto"
python -I npp-rt/build/gupbuild.py 'F:\npp-rt\upstream\wingup' --arch arm --variant thinlto --jobs 8 | tail -1
echo "== $(date +%T) shell"
python -I npp-rt/shell/build-shell.py --arch arm --variant thinlto
echo "== $(date +%T) icons"
python -I npp-rt/branding/build-icons.py --arch arm | tail -1
echo "== $(date +%T) plugins (pgo)"
python -I npp-rt/plugins/plugall.py --arch arm --variant pgo --profiles 'F:\npp-rt\pgo\plugins' --par 2 --jobs 4 | tail -3
python -I npp-rt/plugins/check-exports.py /f/cr/rt24-cr/bin/llvm-readobj.exe "$OUT\\plugins-arm-pgo" | tail -1
echo "== $(date +%T) plugin list (pgo plugins)"
python -I npp-rt/plugins/make-list.py "$OUT\\plugins-arm-pgo" "$BASE" 'F:\npp-rt\upstream\nppPluginList' 'F:\npp-rt\plugins\fetch-log.json' --arch arm | tail -2
echo "== $(date +%T) notepad++ arm pgo"
python -I npp-rt/build/build.py pgo --arch arm --jobs 8 --profile "$PROF" --trust "$OUT\\gup-arm-thinlto\\bin\\gup.exe" --trust "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll"
echo "== $(date +%T) check"
python -I npp-rt/tools/check-pe.py /f/cr/rt24-cr/bin/llvm-readobj.exe /f/7zip-rt/device-dlls/rt81 \
  "$OUT\\arm-pgo\\bin\\notepad++.exe" "$OUT\\gup-arm-thinlto\\bin\\gup.exe" "$OUT\\shell-arm-thinlto\\NppShellRT.dll" \
  "$OUT\\icons-arm\\NppRT-icons.dll" "$OUT\\plugins-arm-pgo\\_list\\nppPluginList.dll" | grep -E '^(ok|FAIL)|PROBLEM' || true
echo "== $(date +%T) done"
