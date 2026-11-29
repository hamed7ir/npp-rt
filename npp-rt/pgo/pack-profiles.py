# Notepad++ RT: the release's PGO profiles into npp-rt\pgo\profiles, one zip per CPU (deterministic: sorted names,
# fixed time), so the release build can be made again from the repository:
#   notepad++.profdata            -> build.py pgo --profile <unzipped>\notepad++.profdata
#   plugins\<plugin>.profdata     -> plugall.py --variant pgo --profiles <unzipped>\plugins
#   python -I npp-rt\pgo\pack-profiles.py <version> [arm32 profile folder] [x64 profile folder]
import hashlib, os, sys, zipfile

ver = sys.argv[1]
src = {'arm32': sys.argv[2] if len(sys.argv) > 2 else r'F:\npp-rt\pgo',
       'x64': sys.argv[3] if len(sys.argv) > 3 else r'F:\npp-rt\pgo-x64'}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles')
os.makedirs(out, exist_ok=True)
for cpu, d in src.items():
    files = []
    for r, ds, fs in os.walk(d):
        ds.sort()
        for f in sorted(fs):
            if f.endswith('.profdata'):
                files.append(os.path.join(r, f))
    if not any(os.path.basename(f) == 'notepad++.profdata' and os.path.dirname(f) == d for f in files):
        sys.exit('no notepad++.profdata in ' + d)
    z = os.path.join(out, 'notepad++-rt-%s-%s-profiles.zip' % (ver, cpu))
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for f in files:
            zi = zipfile.ZipInfo(os.path.relpath(f, d).replace('\\', '/'), (2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, open(f, 'rb').read())
    print('%s  %s  %d profiles, %d bytes' % (hashlib.sha256(open(z, 'rb').read()).hexdigest(), os.path.basename(z),
                                             len(files), os.path.getsize(z)))
