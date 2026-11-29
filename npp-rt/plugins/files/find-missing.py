# Notepad++ RT: for each file an upstream zip has and our plugin folder lacks, find it in the plugin's own source
# tree (the upstream zips are only for comparison, nothing from them is shipped).
#   python -I find-missing.py <missing-files.json> <out json>
import json, os, sys
sys.path.insert(0, r'F:\npp-rt\src\npp-rt\plugins')
import recipes_load
R = recipes_load.load()
PL, SF = r'F:\npp-rt\plugins', r'F:\npp-rt\plugins-sf'
src = {}
for f in json.load(open(os.path.join(PL, 'fetch-log.json'))):
    for n in f['plugins']:
        src[n] = os.path.join(PL, f['repo'].replace('/', '__'))
for d in os.listdir(SF):
    if os.path.isdir(os.path.join(SF, d)):
        src.setdefault(d, os.path.join(SF, d))
NOT_NEEDED = {'webview2loader.dll', 'nppautoindenta.dll', 'sha256sums.txt'}
missing = json.load(open(sys.argv[1]))
result = {}
for name, files in missing.items():
    if R.get(name, {}).get('list') is False or name in ('pycalc', 'NotepadStarterPlugin'):
        continue
    root = os.path.join(PL, R[name]["src"]) if R.get(name, {}).get("src") else src.get(name)
    if not root:
        print("no source folder known for", name)
        continue
    index = {}
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in ('.git', 'out', 'bin', 'obj', 'x64', 'Win32', 'ARM64', 'Release', 'Debug')]
        for f in fs:
            index.setdefault(f.lower(), []).append(os.path.join(r, f))
    res = []
    for rel in files:
        base = rel.split('/')[-1].lower()
        if base in NOT_NEEDED or base.endswith('.pyd'):
            continue
        cands = index.get(base, [])
        # prefer the candidate whose path ends like the zip path
        tail = rel.replace('/', os.sep).lower()
        best = sorted(cands, key=lambda p: (not p.lower().endswith(tail), len(p)))
        res.append([rel, os.path.relpath(best[0], root) if best else None, len(cands)])
    result[name] = {'root': root, 'files': res}
json.dump(result, open(sys.argv[2], 'w'), indent=1)
found = sum(1 for v in result.values() for f in v['files'] if f[1])
nf = [(n, f[0]) for n, v in result.items() for f in v['files'] if not f[1]]
print('%d files found in the sources, %d not:' % (found, len(nf)))
for n, f in nf:
    print('  %-24s %s' % (n, f))
