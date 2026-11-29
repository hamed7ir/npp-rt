# Notepad++ RT: every plugin DLL must export the six functions Notepad++ looks up (PluginsManager.cpp): setInfo,
# getName, getFuncsArray, beNotified, messageProc and isUnicode (without isUnicode Notepad++ refuses it as an ANSI
# plugin). A clean link does not prove that (MSVC-only export tricks vanish under clang).
#   python -I check-exports.py <llvm-readobj.exe> <plugins out dir>      exit 0 = all complete
import os, re, subprocess, sys

readobj, root = sys.argv[1], sys.argv[2]
NEED = {'setInfo', 'getName', 'getFuncsArray', 'beNotified', 'messageProc', 'isUnicode'}
bad = 0
n = 0
for d in sorted(os.listdir(root), key=str.lower):
    dll = os.path.join(root, d, d + '.dll')
    if d.startswith('_') or not os.path.isfile(dll):
        continue
    n += 1
    out = subprocess.run([readobj, '--coff-exports', dll], capture_output=True, text=True).stdout
    have = set(re.findall(r'^\s*Name: (\S+)', out, re.M))
    missing = NEED - have
    if missing:
        bad += 1
        print('MISSING %-28s %s' % (d, ' '.join(sorted(missing))))
print('%d plugin DLLs, %d complete, %d missing exports' % (n, n - bad, bad))
sys.exit(1 if bad else 0)
