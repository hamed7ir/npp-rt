# Notepad++ RT (from 7-Zip RT): release checks for the ARM32 binaries (adapted from kodi-rt's scripts/check-imports.py).
#   - machine is ARMNT (0x1C4), every image is Thumb-2 (no ARM-mode code: RT 8.x refuses it)
#   - PE subsystem version 6.02 (runs on Windows RT 8.0/8.1 and Windows 10 ARM32)
#   - static CRT: no vcruntime*/msvcp*/ucrtbase/api-ms-win-crt imports
#   - every imported function is exported by the DEVICE's copy of that DLL (Surface RT, Windows RT 8.1 System32),
#     so nothing needs a Windows 10 API; API-set imports are refused (8.1 resolves them differently)
# Usage: python -I check-pe.py <llvm-readobj.exe> <device dll dir> <image> ...
# Exit 0 = all pass.
import os, re, subprocess, sys

readobj, devdir, images = sys.argv[1], sys.argv[2], sys.argv[3:]
dev = {f.lower(): os.path.join(devdir, f) for f in os.listdir(devdir)}
cache = {}
# in Surface RT 8.1's System32 (the kodi-rt stage0 system32-files.txt list) but no copy in the folder
KNOWN = {'sensapi.dll'}
# API sets Windows 8.1 resolves through its API set schema to these DLLs (MDM RT and Venetium rely on synch and
# shcore-scaling on RT 8.1); their functions are checked against the host DLL's exports
API_SET_HOST = {'api-ms-win-core-synch-l1-2-0.dll': 'kernelbase.dll',
                'api-ms-win-core-path-l1-1-0.dll': 'kernelbase.dll',
                'api-ms-win-shcore-scaling-l1-1-1.dll': 'shcore.dll'}


def exports(dll):
    key = dll.lower()
    if key not in cache:
        p = dev.get(key)
        if p is None:
            cache[key] = None
        else:
            out = subprocess.run([readobj, '--coff-exports', p], capture_output=True, text=True).stdout
            cache[key] = (set(re.findall(r'^\s*Name: (\S+)', out, re.M)) |
                          {'#' + o for o in re.findall(r'^\s*Ordinal: (\d+)', out, re.M)})
    return cache[key]


rc = 0
for img in images:
    hdr = subprocess.run([readobj, '--file-headers', img], capture_output=True, text=True).stdout
    def field(name):
        m = re.search(r'^\s*' + name + r': (.*)$', hdr, re.M)
        return m.group(1).strip() if m else '?'
    machine = field('Machine')
    subsys = field('MajorSubsystemVersion') + '.' + field('MinorSubsystemVersion').zfill(2)
    problems = []
    if 'ARMNT' not in machine:
        problems.append('machine ' + machine)
    if subsys != '6.02':
        problems.append('subsystem version ' + subsys + ' (want 6.02)')
    out = subprocess.run([readobj, '--coff-imports', img], capture_output=True, text=True).stdout
    cur, imports, prev = None, {}, ''
    for line in out.splitlines():
        m = re.match(r'^\s*Name: (\S+)$', line)
        if m and 'Import {' in prev:
            cur = m.group(1)
            imports.setdefault(cur, [])
        m2 = re.match(r'^\s*Symbol: (\S*) \((\d+)\)', line)
        if m2 and cur:
            imports[cur].append(m2.group(1) if m2.group(1) else '#' + m2.group(2))
        prev = line
    lines = []
    for dll, syms in imports.items():
        d = dll.lower()
        if re.match(r'^(vcruntime|msvcp|ucrtbase|api-ms-win-crt|concrt)', d):
            problems.append('dynamic CRT import ' + dll)
            continue
        if d in API_SET_HOST:
            host = API_SET_HOST[d]
            ex = exports(host)
            missing = [s for s in syms if ex is None or s not in ex]
            lines.append('   %-14s %3d functions (API set -> %s)%s' % (dll, len(syms), host,
                         ('; MISSING in RT 8.1 ' + host + ': ' + ', '.join(missing)) if missing else ''))
            if missing:
                problems.append(dll + ' -> ' + host + ': ' + ', '.join(missing))
            continue
        if re.match(r'^(api|ext)-ms-', d):
            problems.append('API-set import ' + dll)
            continue
        ex = exports(dll)
        if ex is None and d in KNOWN:
            lines.append('   %-14s %3d functions (no copy here; on RT 8.1 per its System32 list)' % (dll, len(syms)))
            continue
        if ex is None:
            problems.append(dll + ' is not in the device DLL folder')
            continue
        missing = [s for s in syms if s not in ex]
        lines.append('   %-14s %3d functions%s' % (dll, len(syms), ('; MISSING on RT 8.1: ' + ', '.join(missing)) if missing else ''))
        if missing:
            problems.append(dll + ': ' + ', '.join(missing))
    print('%s %s  [%s, subsystem %s]' % ('FAIL' if problems else 'ok  ', img, machine.split()[0], subsys))
    for l in lines:
        print(l)
    for p in problems:
        print('   PROBLEM: ' + p)
    if problems:
        rc = 1
sys.exit(rc)
