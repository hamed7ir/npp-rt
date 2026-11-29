# Notepad++ RT: files an upstream plugin zip has that our ARM32 plugin folder lacks (case-insensitive paths).
#   python -I cmp-upstream.py <upstream zips folder> <our plugins folder> [json out]
import collections, json, os, sys, zipfile

zdir, ours = sys.argv[1], sys.argv[2]
report = {}
for z in sorted(os.listdir(zdir), key=str.lower):
    if not z.endswith('.zip'):
        continue
    name = z.rsplit('.', 2)[0]
    files = [i.filename.replace('\\', '/') for i in zipfile.ZipFile(os.path.join(zdir, z)).infolist() if not i.is_dir()]
    tops = {f.split('/')[0] for f in files}
    # one top folder (the plugin's) -> strip it
    if len(tops) == 1 and all('/' in f for f in files):
        files = [f.split('/', 1)[1] for f in files]
    up = {f.lower(): f for f in files}
    have = set()
    d = os.path.join(ours, name)
    for r, ds, fs in os.walk(d):
        for f in fs:
            have.add(os.path.relpath(os.path.join(r, f), d).replace('\\', '/').lower())
    dll = name.lower() + '.dll'
    missing = sorted(up[k] for k in up if k not in have and k != dll)
    if missing:
        report[name] = missing
by_ext = collections.Counter(os.path.splitext(f)[1].lower() or '(none)' for v in report.values() for f in v)
for name, miss in report.items():
    print('%-26s %3d: %s' % (name, len(miss), ', '.join(miss[:12]) + (' ...' if len(miss) > 12 else '')))
print('\n%d of the plugins miss files; by type: %s' % (len(report), ', '.join('%s %d' % kv for kv in by_ext.most_common())))
if len(sys.argv) > 3:
    json.dump(report, open(sys.argv[3], 'w'), indent=1)
