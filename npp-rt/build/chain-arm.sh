#!/bin/bash
# Notepad++ RT: the ARM32 build chain in order (each step needs the one before):
#   gup.exe -> NppShellRT.dll -> NppRT-icons.dll -> plugin list (zips + nppPluginList.dll) -> notepad++.exe trusting gup + list
#   bash npp-rt/build/chain-arm.sh <variant plain|thinlto> <plugins variant> <list base URL> [x64]
set -e
V=${1:-thinlto}
PV=${2:-plain}
BASE=${3:-https://github.com/hamed7ir/npp-rt-plugins/releases/download/8.9.9.1}
ARCH=${4:-arm}
SRC=/f/npp-rt/src
OUT='F:\npp-rt\out'
cd "$SRC"
echo "== $(date +%T) gup $ARCH $V"
python -I npp-rt/build/gupbuild.py 'F:\npp-rt\upstream\wingup' --arch $ARCH --variant $V --jobs 8 | tail -1
echo "== $(date +%T) shell"
python -I npp-rt/shell/build-shell.py --arch $ARCH --variant $V
echo "== $(date +%T) icons"
python -I npp-rt/branding/build-icons.py --arch $ARCH | tail -1
echo "== $(date +%T) plugin list ($PV plugins)"
# x64: upstream's own x64 list (official plugin zips); arm32: our builds (zips + list)
FROM=""
[ "$ARCH" = x64 ] && FROM=--from-upstream
python -I npp-rt/plugins/make-list.py "$OUT\\plugins-$ARCH-$PV" "$BASE" 'F:\npp-rt\upstream\nppPluginList' 'F:\npp-rt\plugins\fetch-log.json' --arch $ARCH $FROM | tail -2
echo "== $(date +%T) notepad++ $ARCH $V"
python -I npp-rt/build/build.py $V --arch $ARCH --jobs 8 --trust "$OUT\\gup-$ARCH-$V\\bin\\gup.exe" --trust "$OUT\\plugins-$ARCH-$PV\\_list\\nppPluginList.dll"
echo "== $(date +%T) check"
if [ "$ARCH" = arm ]; then
  python -I npp-rt/tools/check-pe.py /f/cr/rt24-cr/bin/llvm-readobj.exe /f/7zip-rt/device-dlls/rt81 \
    "$OUT\\$ARCH-$V\\bin\\notepad++.exe" "$OUT\\gup-$ARCH-$V\\bin\\gup.exe" "$OUT\\shell-$ARCH-$V\\NppShellRT.dll" \
    "$OUT\\icons-$ARCH\\NppRT-icons.dll" \
    "$OUT\\plugins-$ARCH-$PV\\_list\\nppPluginList.dll" | grep -E '^(ok|FAIL)|PROBLEM' || true
fi
echo "== $(date +%T) done"
