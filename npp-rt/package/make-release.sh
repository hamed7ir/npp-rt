#!/bin/bash
# Notepad++ RT: the release folder F:\npp-rt\deliver\release-<version>: for arm32 and x64 a Setup and a portable zip
# (notepad++.exe PGO + ThinLTO, gup + NppShellRT ThinLTO, the colour icons, upstream's three default plugins and the
# plugin list: arm32 = our list from plugins-arm-pgo, x64 = upstream's own x64 list), SHA256SUMS.txt and the notes.
# The ARM32 plugin zips are not in it: they are on the release already (deliver\publish-plugins-<version>).
# File names have only letters, digits, ".", "-" and "_": GitHub renames others ("Notepad++" -> ?), so they are
# Npp-RT-Setup-<version>-<cpu>.exe (the update check finds the Setup by "-RT-Setup-<tag>-<cpu>.exe") and
# Npp-RT-<version>-<cpu>-portable.zip; the folder inside the zip is "Notepad++ RT <version> <cpu>".
#   bash npp-rt/package/make-release.sh [version 8.9.9.1]
# Only one CPU again (the other's files exactly as published): ONLY=arm KEEP_FROM=<the published release folder>
# REL=<a new folder> bash npp-rt/package/make-release.sh 8.9.9.1   (11-29: the arm32 list moved to npp-rt-plugins)
set -e
VER=${1:-8.9.9.1}
SRC=/f/npp-rt/src
OUT='F:\npp-rt\out'
REL=${REL:-/f/npp-rt/deliver/release-$VER}
NOTES=$SRC/npp-rt/package/RELEASE-NOTES-$VER.md
[ -e "$REL" ] && { echo "$REL exists - move it to the trash first"; exit 1; }
[ -f "$NOTES" ] || { echo "missing $NOTES"; exit 1; }
for A in arm x64; do
  PL=$([ $A = arm ] && echo /f/npp-rt/out/plugins-arm-pgo/_list || echo /f/npp-rt/out/plugins-x64-plain/_list)
  for f in /f/npp-rt/out/$A-pgo/bin/notepad++.exe /f/npp-rt/out/gup-$A-thinlto/bin/gup.exe \
           /f/npp-rt/out/shell-$A-thinlto/NppShellRT.dll /f/npp-rt/out/icons-$A/NppRT-icons.dll $PL/nppPluginList.dll; do
    [ -e "$f" ] || { echo "missing $f"; exit 1; }
  done
done
mkdir -p "$REL" /f/npp-rt/trash
cd "$SRC"
stamp=$(date +%Y%m%d-%H%M%S)
for A in arm x64; do
  case " ${ONLY:-arm x64} " in *" $A "*) ;; *)
    FL=$([ $A = arm ] && echo arm32 || echo x64)
    [ -n "$KEEP_FROM" ] || { echo "ONLY without KEEP_FROM: where are the $FL files?"; exit 1; }
    echo "== $FL as published: from $KEEP_FROM"
    cp "$KEEP_FROM/Npp-RT-Setup-$VER-$FL.exe" "$KEEP_FROM/Npp-RT-$VER-$FL-portable.zip" "$REL/"
    continue ;;
  esac
  FL=$([ $A = arm ] && echo arm32 || echo x64)
  echo "== $(date +%T) $FL"
  # the plugins: upstream's three default ones (with the folder names upstream's installer uses) + the list
  DEF=/f/npp-rt/out/plugins-$A-pgo-default
  [ -e "$DEF" ] && mv "$DEF" "/f/npp-rt/trash/plugins-$A-pgo-default-$stamp"
  mkdir -p "$DEF/_list"
  for p in mimeTools:mimeTools NppConverter:NppConverter NppExport:NppExport; do
    to=${p##*:}
    from=$(ls /f/npp-rt/out/plugins-$A-pgo | grep -i -x "$to")   # the x64 list folder is "nppConverter"
    mkdir -p "$DEF/$to"
    cp -r "/f/npp-rt/out/plugins-$A-pgo/$from/." "$DEF/$to/"
    [ "$from" = "$to" ] || mv "$DEF/$to/$from.dll" "$DEF/$to/$to.dll"
  done
  if [ $A = arm ]; then cp /f/npp-rt/out/plugins-arm-pgo/_list/nppPluginList.dll "$DEF/_list/"
  else cp /f/npp-rt/out/plugins-x64-plain/_list/nppPluginList.dll "$DEF/_list/"; fi
  PKG=/f/npp-rt/deliver/pkg-release-$FL
  [ -e "$PKG" ] && mv "$PKG" "/f/npp-rt/trash/pkg-release-$FL-$stamp"
  python -I npp-rt/package/make-package.py $A "$OUT\\$A-pgo" $VER "$(cygpath -w "$PKG")" --name "Notepad++-RT-$VER-$FL" \
    --plugins "$(cygpath -w "$DEF")" --updater "$OUT\\gup-$A-thinlto\\bin" --shell "$OUT\\shell-$A-thinlto\\NppShellRT.dll" \
    --icons "$OUT\\icons-$A\\NppRT-icons.dll" | tail -1
  WORK=/f/npp-rt/deliver/setup-build-$FL
  [ -e "$WORK" ] && mv "$WORK" "/f/npp-rt/trash/setup-build-$FL-$stamp"
  powershell -NoProfile -ExecutionPolicy Bypass -File 'F:\npp-rt\src\npp-rt\installer\build-installer.ps1' \
    -Package "$(cygpath -w "$PKG")\\Notepad++-RT-$VER-$FL" -Version $VER -Flavor $FL -Out "$(cygpath -w "$WORK")\\out" \
    -Work "$(cygpath -w "$WORK")" | tail -1
  mv "$WORK/out/Notepad++-RT-Setup-$VER-$FL.exe" "$REL/Npp-RT-Setup-$VER-$FL.exe"
  # the portable copy: the same files + doLocalConf.xml, zipped with its folder
  PORT=/f/npp-rt/deliver/portable-release-$FL
  [ -e "$PORT" ] && mv "$PORT" "/f/npp-rt/trash/portable-release-$FL-$stamp"
  python -I npp-rt/package/make-package.py $A "$OUT\\$A-pgo" $VER "$(cygpath -w "$PORT")" --portable \
    --name "Notepad++ RT $VER $FL" --plugins "$(cygpath -w "$DEF")" --updater "$OUT\\gup-$A-thinlto\\bin" \
    --shell "$OUT\\shell-$A-thinlto\\NppShellRT.dll" --icons "$OUT\\icons-$A\\NppRT-icons.dll" | tail -1
  (cd "$PORT" && python -I -c "
import zipfile, os, sys
z = zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for r, ds, fs in os.walk(sys.argv[2]):
    ds.sort()
    for f in sorted(fs):
        p = os.path.join(r, f); z.write(p, p)
z.close()" "$(cygpath -w "$REL")\\Npp-RT-$VER-$FL-portable.zip" "Notepad++ RT $VER $FL")
done
cp "$NOTES" "$REL/RELEASE-NOTES.md"
cd "$REL"
sha256sum -b Npp-RT-Setup-$VER-arm32.exe Npp-RT-$VER-arm32-portable.zip Npp-RT-Setup-$VER-x64.exe Npp-RT-$VER-x64-portable.zip \
  | sed 's/ \*/  /' > SHA256SUMS.txt
ls -la
cat SHA256SUMS.txt
