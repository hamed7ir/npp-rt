#!/bin/bash
# Notepad++ RT: the x64 release files = Setup + portable zip. notepad++.exe PGO + ThinLTO (x64-pgo: the profile of the
# trainer's x64 run on the build server, F:\npp-rt\pgo-x64), gup + NppShellRT ThinLTO, the colour icons, the 3 default
# plugins PGO + ThinLTO (plugins-x64-pgo, their profiles from the same run), upstream's own x64 plugin list
# (plugins-x64-plain\_list, the one notepad++.exe trusts).
#   bash npp-rt/kit/make-x64-release.sh
set -e
SRC=/f/npp-rt/src
K=/f/npp-rt/deliver/release-x64
[ -e "$K" ] && { echo "$K exists - move it to the trash first"; exit 1; }
for f in /f/npp-rt/out/x64-pgo/bin/notepad++.exe /f/npp-rt/out/gup-x64-thinlto/bin/gup.exe \
         /f/npp-rt/out/shell-x64-thinlto/NppShellRT.dll /f/npp-rt/out/icons-x64/NppRT-icons.dll \
         /f/npp-rt/out/plugins-x64-plain/_list/nppPluginList.dll; do
  [ -e "$f" ] || { echo "missing $f"; exit 1; }
done
mkdir -p "$K"
cd "$SRC"
OUT='F:\npp-rt\out'
# the Setup's plugins: upstream's three default ones (their folder names as upstream ships them) + the list
DEF=/f/npp-rt/out/plugins-x64-pgo-default
[ -e "$DEF" ] && mv "$DEF" "/f/npp-rt/trash/plugins-x64-pgo-default-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DEF/_list"
for p in mimeTools:mimeTools nppConverter:NppConverter NppExport:NppExport; do
  from=${p%%:*}; to=${p##*:}
  mkdir -p "$DEF/$to"
  cp -r /f/npp-rt/out/plugins-x64-pgo/$from/. "$DEF/$to/"
  [ "$from" = "$to" ] || mv "$DEF/$to/$from.dll" "$DEF/$to/$to.dll"
done
cp /f/npp-rt/out/plugins-x64-plain/_list/nppPluginList.dll "$DEF/_list/"
PKG='F:\npp-rt\deliver\pkg-x64-pgo'
[ -e /f/npp-rt/deliver/pkg-x64-pgo ] && mv /f/npp-rt/deliver/pkg-x64-pgo "/f/npp-rt/trash/pkg-x64-pgo-$(date +%Y%m%d-%H%M%S)"
python -I npp-rt/package/make-package.py x64 "$OUT\\x64-pgo" 8.9.9.1 "$PKG" --name 'Notepad++-RT-8.9.9.1-x64' \
  --plugins "$(cygpath -w "$DEF")" --updater "$OUT\\gup-x64-thinlto\\bin" --shell "$OUT\\shell-x64-thinlto\\NppShellRT.dll" \
  --icons "$OUT\\icons-x64\\NppRT-icons.dll" | tail -1
WORK=/f/npp-rt/deliver/setup-build-x64-pgo
[ -e "$WORK" ] && mv "$WORK" "/f/npp-rt/trash/setup-build-x64-pgo-$(date +%Y%m%d-%H%M%S)"
powershell -NoProfile -ExecutionPolicy Bypass -File 'F:\npp-rt\src\npp-rt\installer\build-installer.ps1' \
  -Package "$PKG\\Notepad++-RT-8.9.9.1-x64" -Version 8.9.9.1 -Flavor x64 -Out "$(cygpath -w "$K")" -Work "$(cygpath -w "$WORK")" | tail -2
# the portable copy: the same files + doLocalConf.xml
PORT=/f/npp-rt/deliver/portable-x64-pgo
[ -e "$PORT" ] && mv "$PORT" "/f/npp-rt/trash/portable-x64-pgo-$(date +%Y%m%d-%H%M%S)"
python -I npp-rt/package/make-package.py x64 "$OUT\\x64-pgo" 8.9.9.1 "$(cygpath -w "$PORT")" --portable \
  --name 'Notepad++ RT 8.9.9.1 x64' --plugins "$(cygpath -w "$DEF")" --updater "$OUT\\gup-x64-thinlto\\bin" \
  --shell "$OUT\\shell-x64-thinlto\\NppShellRT.dll" --icons "$OUT\\icons-x64\\NppRT-icons.dll" | tail -1
cd /f/npp-rt/deliver/portable-x64-pgo
python -I -c "
import zipfile, os, sys
z = zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for r, ds, fs in os.walk('Notepad++ RT 8.9.9.1 x64'):
    for f in fs:
        p = os.path.join(r, f); z.write(p, p)
z.close()" "$(cygpath -w "$K")\\Notepad++-RT-8.9.9.1-x64-portable.zip"
cd "$K"
sha256sum -b *.exe *.zip > SHA256SUMS-x64.txt
ls -la
cat SHA256SUMS-x64.txt
