#!/bin/bash
# Notepad++ RT: PGO kit 1 = a portable copy with every plugin the ARM32 list offers, INSTRUMENTED: notepad++.exe
# (build.py instr) and the plugins (plugall.py --variant instr; a plugin that has no instrumented build comes from the
# plain one) write their profiles into <its folder>\pgo when they close; the trainer (npp-trainer.exe + pgo-samples)
# drives Notepad++ and the plugins through as much as it can on its own; dump scripts and the README.
#   bash npp-rt/kit/make-pgo-kit1.sh
set -e
SRC=/f/npp-rt/src
K=/f/npp-rt/deliver/npp-rt-pgo-kit1
[ -e "$K" ] && { echo "$K exists - move it to the trash first"; exit 1; }
cd "$SRC"
OUT='F:\npp-rt\out'
for f in /f/npp-rt/out/arm-instr/bin/notepad++.exe /f/npp-rt/out/trainer-arm/npp-trainer.exe \
         /f/npp-rt/out/pgo-samples/misc/Notepad_plus.cpp /f/npp-rt/out/gup-arm-thinlto/bin/gup.exe \
         /f/npp-rt/out/icons-arm/NppRT-icons.dll /f/npp-rt/out/plugins-arm-instr/results.json; do
  [ -e "$f" ] || { echo "missing $f"; exit 1; }
done
mkdir -p "$K"
# the plugins the arm32 list offers: the instrumented build, else the plain one (built ones with "list": false stay out)
OFFERED=/f/npp-rt/out/plugins-arm-instr-offered
[ -e "$OFFERED" ] && mv "$OFFERED" "/f/npp-rt/trash/plugins-instr-offered-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OFFERED/_list"
python -I -c "
import json, shutil, os, sys
instr, plain, dst = sys.argv[1], sys.argv[2], sys.argv[3]
fallback = []
for p in json.load(open(os.path.join(plain, '_list', 'pl.arm32.json'), encoding='utf-8'))['npp-plugins']:
    n = p['folder-name']
    src = instr
    d = [x for x in os.listdir(instr) if x.lower() == n.lower() and os.path.isfile(os.path.join(instr, x, x + '.dll'))]
    if not d:
        src = plain
        d = [x for x in os.listdir(plain) if x.lower() == n.lower()]
        fallback.append(n)
    shutil.copytree(os.path.join(src, d[0]), os.path.join(dst, d[0]))
shutil.copy(os.path.join(plain, '_list', 'nppPluginList.dll'), os.path.join(dst, '_list'))
print('plain (no instrumented build):', len(fallback), ' '.join(fallback))" "$(cygpath -w /f/npp-rt/out/plugins-arm-instr)" \
  "$(cygpath -w /f/npp-rt/out/plugins-arm-plain)" "$(cygpath -w "$OFFERED")"
NAME='Notepad++ RT PGO'
python -I npp-rt/package/make-package.py arm "$OUT\\arm-instr" 8.9.9.1 "$(cygpath -w "$K")" --portable \
  --name "$NAME" --plugins "$(cygpath -w "$OFFERED")" --updater "$OUT\\gup-arm-thinlto\\bin" \
  --icons "$OUT\\icons-arm\\NppRT-icons.dll" | tail -1
cp /f/npp-rt/out/trainer-arm/npp-trainer.exe "$K/$NAME/"
cp -r /f/npp-rt/out/pgo-samples "$K/$NAME/pgo-samples"
cp npp-rt/kit/dumps-on.cmd npp-rt/kit/dumps-off.cmd "$K/"
python -I -c "
import sys
b = open(sys.argv[1], 'rb').read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
open(sys.argv[2], 'wb').write(b)" npp-rt/kit/README-pgo-kit1.txt "$K/README.txt"
cd /f/npp-rt/deliver
python -I -c "
import zipfile, os
z = zipfile.ZipFile('npp-rt-pgo-kit1.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for r, ds, fs in os.walk('npp-rt-pgo-kit1'):
    for f in fs:
        p = os.path.join(r, f); z.write(p, os.path.relpath(p, 'npp-rt-pgo-kit1'))
z.close()"
ls -la npp-rt-pgo-kit1.zip
sha256sum npp-rt-pgo-kit1.zip
