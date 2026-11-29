# Notepad++ RT (his OK 11-27): the official plugin zips of upstream's plugin list, only to compare their file lists
# with our ARM32 plugin folders. x64 zip when upstream has one, else x86. Each zip is checked against the SHA-256
# that upstream's list gives as its "id". Nothing in them is run.
#   python -I get-upstream-zips.py <our pl.arm32.json> <upstream nppPluginList\src> <dest folder>
import concurrent.futures, hashlib, json, os, sys, urllib.request

ours, up, dest = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dest, exist_ok=True)
names = [p['folder-name'] for p in json.load(open(ours, encoding='utf-8'))['npp-plugins']]
lists = {}
for arch in ('x64', 'x86'):
    for p in json.load(open(os.path.join(up, 'pl.%s.json' % arch), encoding='utf-8-sig'))['npp-plugins']:
        lists.setdefault(p['folder-name'].lower(), (arch, p))


def get(name):
    if name.lower() not in lists:
        return name, 'no upstream entry'
    arch, p = lists[name.lower()]
    out = os.path.join(dest, '%s.%s.zip' % (name, arch))
    if os.path.exists(out) and hashlib.sha256(open(out, 'rb').read()).hexdigest() == p['id'].lower():
        return name, 'have'
    req = urllib.request.Request(p['repository'], headers={'User-Agent': 'npp-rt-build'})
    try:
        data = urllib.request.urlopen(req, timeout=120).read()
    except Exception as e:
        return name, 'FAIL %s' % e
    h = hashlib.sha256(data).hexdigest()
    if h != p['id'].lower():
        return name, 'SHA-256 MISMATCH %s (list %s) - not kept' % (h[:12], p['id'][:12])
    open(out, 'wb').write(data)
    return name, 'ok %s %d bytes' % (arch, len(data))


with concurrent.futures.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(get, names))
total = 0
for n, r in res:
    print('%-28s %s' % (n, r))
    if r.startswith('ok'):
        total += int(r.split()[2])
print('%d plugins, %d downloaded, %.1f MB' % (len(res), sum(1 for _, r in res if r.startswith('ok')), total / 1e6))
