# Notepad++ RT: a copy of winapi 0.2.8 (2016) that knows 32-bit ARM. winapi 0.2 gates its pointer-sized types and
# 32-bit structure layouts on target_arch = "x86" / "x86_64" only; on thumbv7a nothing is defined. 32-bit ARM
# Windows has the x86 pointer sizes and packing, so every "x86" gate also means "arm" here. (The x86 CONTEXT /
# XSAVE layouts then describe ARM wrongly: only debugger APIs use them, and no Notepad++ plugin does.)
#   python -I patch-winapi02-arm.py <winapi-0.2.8 source (cargo registry)> <dest folder>
import os, re, shutil, sys

src, dst = sys.argv[1], sys.argv[2]
if os.path.exists(dst):
    sys.exit(dst + ' exists')
shutil.copytree(src, dst)
pat = re.compile(r'#\[cfg\(target_arch\s*=\s*"x86"\)\]')
n = 0
for f in os.listdir(os.path.join(dst, 'src')):
    if not f.endswith('.rs'):
        continue
    p = os.path.join(dst, 'src', f)
    s = open(p, encoding='utf-8').read()
    s2, c = pat.subn('#[cfg(any(target_arch = "x86", target_arch = "arm"))]', s)
    if c:
        open(p, 'w', encoding='utf-8', newline='\n').write(s2)
        n += c
print('%d cfg blocks now include arm -> %s' % (n, dst))
