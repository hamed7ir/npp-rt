#!/bin/bash
# Notepad++ RT: device test kit 16 = ARM32 Setup (ThinLTO notepad++.exe + gup + NppShellRT + the 3 default plugins +
# the plugin list) + a portable copy with every built ARM32 plugin + dump scripts + README.
#   bash npp-rt/kit/make-kit16.sh [variant thinlto] [plugins variant plain]
set -e
V=${1:-thinlto}
PV=${2:-plain}
SRC=/f/npp-rt/src
K=/f/npp-rt/deliver/npp-rt-kit16
[ -e "$K" ] && { echo "$K exists - move it to the trash first"; exit 1; }
mkdir -p "$K"
cd "$SRC"
OUT='F:\npp-rt\out'
# the Setup's package: only upstream's three default plugins (+ the list for Plugins Admin)
DEF=/f/npp-rt/out/plugins-arm-$PV-default
[ -e "$DEF.tmp" ] && mv "$DEF.tmp" "/f/npp-rt/trash/plugins-default-tmp-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DEF.tmp/_list"
for p in mimeTools NppConverter NppExport; do cp -r "/f/npp-rt/out/plugins-arm-$PV/$p" "$DEF.tmp/"; done
cp "/f/npp-rt/out/plugins-arm-$PV/_list/nppPluginList.dll" "$DEF.tmp/_list/"
[ -e "$DEF" ] && mv "$DEF" "/f/npp-rt/trash/plugins-default-$(date +%Y%m%d-%H%M%S)"
mv "$DEF.tmp" "$DEF"
PKG='F:\npp-rt\deliver\pkg-kit16'
[ -e /f/npp-rt/deliver/pkg-kit16 ] && mv /f/npp-rt/deliver/pkg-kit16 "/f/npp-rt/trash/pkg-kit16-$(date +%Y%m%d-%H%M%S)"
python -I npp-rt/package/make-package.py arm "$OUT\\arm-$V" 8.9.9.1 "$PKG" --name 'Notepad++-RT-8.9.9.1-arm32' \
  --plugins "$(cygpath -w "$DEF")" --updater "$OUT\\gup-arm-$V\\bin" --shell "$OUT\\shell-arm-$V\\NppShellRT.dll" \
  --icons "$OUT\\icons-arm\\NppRT-icons.dll" | tail -1
WORK=/f/npp-rt/deliver/setup-build-arm32
[ -e "$WORK" ] && mv "$WORK" "/f/npp-rt/trash/setup-build-arm32-$(date +%Y%m%d-%H%M%S)"
powershell -NoProfile -ExecutionPolicy Bypass -File 'F:\npp-rt\src\npp-rt\installer\build-installer.ps1' \
  -Package "$PKG\\Notepad++-RT-8.9.9.1-arm32" -Version 8.9.9.1 -Flavor arm32 -Out "$(cygpath -w "$K")" -Work "$(cygpath -w "$WORK")" | tail -2
# the portable copy with every plugin the arm32 list offers (built ones with "list": false stay out)
OFFERED=/f/npp-rt/out/plugins-arm-$PV-offered
[ -e "$OFFERED" ] && mv "$OFFERED" "/f/npp-rt/trash/plugins-offered-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OFFERED/_list"
python -I -c "
import json, shutil, os, sys
src, dst = sys.argv[1], sys.argv[2]
for p in json.load(open(os.path.join(src, '_list', 'pl.arm32.json'), encoding='utf-8'))['npp-plugins']:
    n = p['folder-name']
    d = [x for x in os.listdir(src) if x.lower() == n.lower()][0]
    shutil.copytree(os.path.join(src, d), os.path.join(dst, d))
shutil.copy(os.path.join(src, '_list', 'nppPluginList.dll'), os.path.join(dst, '_list'))" "$(cygpath -w /f/npp-rt/out/plugins-arm-$PV)" "$(cygpath -w "$OFFERED")"
python -I npp-rt/package/make-package.py arm "$OUT\\arm-$V" 8.9.9.1 "$(cygpath -w "$K")" --portable \
  --name 'Notepad++ RT portable with all plugins' --plugins "$(cygpath -w "$OFFERED")" --updater "$OUT\\gup-arm-$V\\bin" \
  --icons "$OUT\\icons-arm\\NppRT-icons.dll" | tail -1
cp npp-rt/kit/dumps-on.cmd npp-rt/kit/dumps-off.cmd "$K/"
python -I -c "
import sys
b = open(sys.argv[1], 'rb').read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
open(sys.argv[2], 'wb').write(b)" npp-rt/kit/README-kit16.txt "$K/README.txt"
cd /f/npp-rt/deliver
python -I -c "
import zipfile, os
z = zipfile.ZipFile('npp-rt-kit16.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for r, ds, fs in os.walk('npp-rt-kit16'):
    for f in fs:
        p = os.path.join(r, f); z.write(p, os.path.relpath(p, 'npp-rt-kit16'))
z.close()"
ls -la npp-rt-kit16.zip
sha256sum npp-rt-kit16.zip
