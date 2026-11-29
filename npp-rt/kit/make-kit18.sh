#!/bin/bash
# Notepad++ RT: device test kit 18 = kit 17 + the Plugins Admin download fix. ARM32 Setup only (notepad++.exe PGO +
# ThinLTO trusting the new list and gup, gup with CURLOPT_FAILONERROR, the list with GitHub-safe zip names, the 3
# default plugins) + dump scripts + README. Also freezes the list's plugin zips + pl.arm32.json + nppPluginList.dll
# into deliver\publish-plugins-8.9.9.1\files for publish-plugins.ps1, so the kit and the published zips are one build.
#   bash npp-rt/kit/make-kit18.sh
set -e
SRC=/f/npp-rt/src
K=/f/npp-rt/deliver/npp-rt-kit18
PUB=/f/npp-rt/deliver/publish-plugins-8.9.9.1
for d in "$K" "$PUB"; do [ -e "$d" ] && { echo "$d exists - move it to the trash first"; exit 1; }; done
L=/f/npp-rt/out/plugins-arm-pgo/_list
for f in /f/npp-rt/out/arm-pgo/bin/notepad++.exe /f/npp-rt/out/gup-arm-thinlto/bin/gup.exe \
         /f/npp-rt/out/shell-arm-thinlto/NppShellRT.dll /f/npp-rt/out/icons-arm/NppRT-icons.dll \
         $L/nppPluginList.dll $L/pl.arm32.json; do
  [ -e "$f" ] || { echo "missing $f"; exit 1; }
done
mkdir -p "$K"
cd "$SRC"
OUT='F:\npp-rt\out'
PV=pgo
# the Setup's package: only upstream's three default plugins (+ the list for Plugins Admin)
DEF=/f/npp-rt/out/plugins-arm-$PV-default
[ -e "$DEF" ] && mv "$DEF" "/f/npp-rt/trash/plugins-arm-$PV-default-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DEF/_list"
for p in mimeTools NppConverter NppExport; do cp -r "/f/npp-rt/out/plugins-arm-$PV/$p" "$DEF/"; done
cp "$L/nppPluginList.dll" "$DEF/_list/"
PKG='F:\npp-rt\deliver\pkg-kit18'
[ -e /f/npp-rt/deliver/pkg-kit18 ] && mv /f/npp-rt/deliver/pkg-kit18 "/f/npp-rt/trash/pkg-kit18-$(date +%Y%m%d-%H%M%S)"
python -I npp-rt/package/make-package.py arm "$OUT\\arm-pgo" 8.9.9.1 "$PKG" --name 'Notepad++-RT-8.9.9.1-arm32' \
  --plugins "$(cygpath -w "$DEF")" --updater "$OUT\\gup-arm-thinlto\\bin" --shell "$OUT\\shell-arm-thinlto\\NppShellRT.dll" \
  --icons "$OUT\\icons-arm\\NppRT-icons.dll" | tail -1
WORK=/f/npp-rt/deliver/setup-build-arm32
[ -e "$WORK" ] && mv "$WORK" "/f/npp-rt/trash/setup-build-arm32-$(date +%Y%m%d-%H%M%S)"
powershell -NoProfile -ExecutionPolicy Bypass -File 'F:\npp-rt\src\npp-rt\installer\build-installer.ps1' \
  -Package "$PKG\\Notepad++-RT-8.9.9.1-arm32" -Version 8.9.9.1 -Flavor arm32 -Out "$(cygpath -w "$K")" -Work "$(cygpath -w "$WORK")" | tail -2
cp npp-rt/kit/dumps-on.cmd npp-rt/kit/dumps-off.cmd "$K/"
python -I -c "
import sys
b = open(sys.argv[1], 'rb').read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
open(sys.argv[2], 'wb').write(b)" npp-rt/kit/README-kit18.txt "$K/README.txt"
# the plugin zips for the GitHub release, frozen with the list they belong to
mkdir -p "$PUB/files/zips"
cp "$L"/zips/*.zip "$PUB/files/zips/"
cp "$L/pl.arm32.json" "$L/nppPluginList.dll" "$PUB/files/"
cp npp-rt/kit/publish-plugins.ps1 "$PUB/"
python -I -c "
import sys
for s, d in ((sys.argv[1], sys.argv[2]),):
    b = open(s, 'rb').read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    open(d, 'wb').write(b)" npp-rt/kit/publish-plugins.cmd "$PUB/publish-plugins.cmd"
echo "zips: $(ls "$PUB/files/zips" | wc -l)"
cd /f/npp-rt/deliver
python -I -c "
import zipfile, os
z = zipfile.ZipFile('npp-rt-kit18.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for r, ds, fs in os.walk('npp-rt-kit18'):
    for f in fs:
        p = os.path.join(r, f); z.write(p, os.path.relpath(p, 'npp-rt-kit18'))
z.close()"
ls -la npp-rt-kit18.zip
sha256sum npp-rt-kit18.zip
