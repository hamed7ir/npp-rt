# Notepad++ RT: MFC for ARM32 (VS 2022 17.14, toolset 14.44) without the VS installer (the Build Tools on this
# server are not registered with it). Takes the two packages the "MFC for ARM" component installs for release
# Unicode builds - the ARM libraries and the headers - from Microsoft's VS channel catalog, checks each payload's
# SHA-256 from the catalog, and unpacks only their atlmfc\ tree into the destination.
#   python -I get-mfc-arm.py <VisualStudio.vsman> <dest folder>
import hashlib, io, json, os, sys, urllib.request, zipfile

vsman, dest = sys.argv[1], sys.argv[2]
want = ['Microsoft.VC.14.44.17.14.MFC.ARM.base', 'Microsoft.VC.14.44.17.14.MFC.Headers.base']
if os.path.exists(dest):
    sys.exit(dest + ' exists')
m = json.load(open(vsman, encoding='utf-8-sig'))
for p in m['packages']:
    if p['id'] not in want:
        continue
    for pl in p['payloads']:
        print('get', pl['fileName'], pl['size'], flush=True)
        data = urllib.request.urlopen(pl['url']).read()
        h = hashlib.sha256(data).hexdigest()
        if h.lower() != pl['sha256'].lower():
            sys.exit('SHA-256 mismatch for %s: %s, catalog says %s' % (pl['fileName'], h, pl['sha256']))
        open(os.path.join(os.path.dirname(vsman), pl['fileName']), 'wb').write(data)
        z = zipfile.ZipFile(io.BytesIO(data))
        n = 0
        for name in z.namelist():
            parts = name.replace(chr(92), '/').split('/')
            if 'atlmfc' not in parts or name.endswith('/'):
                continue
            rel = os.path.join(*parts[parts.index('atlmfc'):])
            out = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(z.read(name))
            n += 1
        print('  sha256 ok (%s...), %d files' % (h[:12], n), flush=True)
