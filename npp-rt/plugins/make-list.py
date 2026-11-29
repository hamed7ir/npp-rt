# Notepad++ RT: the ARM32 plugin list for Plugins Admin.
#   python -I npp-rt\plugins\make-list.py <plugins out dir, e.g. F:\npp-rt\out\plugins-arm-thinlto> <base URL>
#          <upstream nppPluginList folder> <fetch-log.json> [--only-ok results.json]
# For every built plugin (<name>\<name>.dll): a zip of its folder (deterministic: sorted names, fixed time) in
# <out>\_list\zips\<name>-<version>-arm32.zip, its SHA-256 as the "id"; the entry's texts come from upstream's
# pl.x64.json / pl.x86.json entry. Writes <out>\_list\pl.arm32.json, then nppPluginList.dll (a resource-only ARM32
# DLL, resource 101 type 256 = the JSON, like upstream's), and prints the SHA-256 Notepad++ RT must accept for it.
INTERNAL = {'_list', '_work', '_cmake', '_rust', '_shim'}   # build folders, not plugins
import argparse, hashlib, json, os, re, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import build as B
sys.path.insert(0, HERE)
import recipes_load
RECIPES = recipes_load.load()

ap = argparse.ArgumentParser()
ap.add_argument('plugins')
ap.add_argument('base_url')
ap.add_argument('upstream')
ap.add_argument('fetchlog')
ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
ap.add_argument('--version', default='8.9.9.1', help='the Notepad++ RT version (list version info)')
ap.add_argument('--from-upstream', action='store_true',
                help='x64: the list is upstream\'s own pl.x64.json (official x64 plugin zips, checked by their SHA-256); no zips made')
a = ap.parse_args()
tag = 'arm32' if a.arch == 'arm' else 'x64'


def npp_compatible(rng, ver):
    # upstream's "[min,max]", either side may be empty (Notepad++'s Version::isCompatibleTo)
    rng = (rng or '').strip()
    if not (rng.startswith('[') and rng.endswith(']') and ',' in rng):
        return True

    def v4(s):
        t = [int(x) for x in s.strip().split('.') if x.strip().isdigit()]
        return tuple(t + [0] * (4 - len(t)))
    lo, hi = rng[1:-1].split(',', 1)
    return (not lo.strip() or v4(ver) >= v4(lo)) and (not hi.strip() or v4(ver) <= v4(hi))
up = {}
for f in ('pl.x86.json', 'pl.x64.json'):
    for p in json.load(open(os.path.join(a.upstream, 'src', f), encoding='utf-8-sig'))['npp-plugins']:
        up.setdefault(p['folder-name'].lower(), p)   # the list says "nppConverter", the installer "NppConverter"
fetched = {}
for r in json.load(open(a.fetchlog)):
    for n in r['plugins']:
        fetched[n] = r
out = os.path.join(a.plugins, '_list')
zips = os.path.join(out, 'zips')
os.makedirs(zips, exist_ok=True)
entries = []
for name in ([] if a.from_upstream else sorted(os.listdir(a.plugins), key=str.lower)):
    d = os.path.join(a.plugins, name)
    if name in INTERNAL or not os.path.isfile(os.path.join(d, name + '.dll')):
        continue
    if RECIPES.get(name, {}).get('list') is False:   # built, but not offered (see the recipe's "why")
        continue
    u = up.get(name.lower())
    if not u:
        print('no upstream entry for', name)
        continue
    rec = RECIPES.get(name, {})
    # Notepad++ 8.x skips a plugin whose DLL has the listed version when it is outside "npp-compatible-versions",
    # and Plugins Admin hides it; a build of that version from source is no different. (A recipe "version" is
    # another release than upstream's entry, so the range does not apply to it.)
    if not rec.get('version') and not npp_compatible(u.get('npp-compatible-versions'), a.version):
        print('not offered: %s (upstream: notepad++ %s, this is %s)' % (name, u['npp-compatible-versions'], a.version))
        continue
    # a recipe built from another version than upstream's list names (PythonScript 3) says which one it is
    ver = rec.get('version') or u['version']
    src_tag = rec.get('src_tag') or fetched.get(name, {}).get('tag') or 'the source'
    src_commit = rec.get('src_commit') or fetched.get(name, {}).get('commit') or '?'
    # GitHub renames release assets with other characters than letters, digits, ".", "-" and "_": a "+" (Linter++,
    # exec++, folderpad++) would break the download link. "+" -> "p", anything else -> "_"; and a name starts with a
    # letter or digit (GitHub strips leading dots; _CustomizeToolbar -> CustomizeToolbar-..., its folder stays)
    zname = '%s-%s-%s.zip' % (re.sub(r'[^A-Za-z0-9._-]', '_', name.replace(' ', '_').replace('+', 'p')).lstrip('._-'), ver, tag)
    zpath = os.path.join(zips, zname)
    files = []
    for r, ds, fs in os.walk(d):
        ds.sort()
        for f in sorted(fs):
            files.append(os.path.join(r, f))
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            zi = zipfile.ZipInfo(os.path.relpath(f, d).replace('\\', '/'), (2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, open(f, 'rb').read())
    sha = hashlib.sha256(open(zpath, 'rb').read()).hexdigest()
    e = {'folder-name': name, 'display-name': u['display-name'], 'version': ver, 'id': sha,
         'repository': a.base_url.rstrip('/') + '/' + zname,
         'description': u['description'] + '\r\n(Notepad++ RT: %s build of %s, commit %s%s)'
                        % (tag.upper(), src_tag, src_commit[:10],
                           ('. ' + rec['list_note']) if rec.get('list_note') else ''),
         'author': u['author'], 'homepage': u['homepage']}
    for k in ('npp-compatible-versions', 'old-versions-compatibility'):
        if k in u:
            e[k] = u[k]
    entries.append(e)
if a.from_upstream:
    entries = json.load(open(os.path.join(a.upstream, 'src', 'pl.%s.json' % tag), encoding='utf-8-sig'))['npp-plugins']
lst = {'name': 'npp-pluginList', 'version': '2.0', 'arch': tag, 'npp-plugins': entries}
jpath = os.path.join(out, 'pl.%s.json' % tag)
with open(jpath, 'w', encoding='utf-8', newline='\r\n') as f:
    json.dump(lst, f, indent='\t', ensure_ascii=False)
    f.write('\n')
v = [int(x) for x in a.version.split('.')] + [0, 0, 0, 0]
rc = os.path.join(out, 'nppPluginList.rc')
open(rc, 'w', encoding='utf-8').write(
    '#include <windows.h>\n101 256 "pl.%s.json"\n'
    'VS_VERSION_INFO VERSIONINFO\nFILEVERSION %d,%d,%d,%d\nPRODUCTVERSION %d,%d,%d,%d\nFILEOS VOS_NT_WINDOWS32\n'
    'FILETYPE VFT_DLL\nBEGIN\n BLOCK "StringFileInfo"\n BEGIN\n  BLOCK "040904b0"\n  BEGIN\n'
    '   VALUE "FileDescription", "Notepad++ RT plugin list (%s)"\n   VALUE "ProductName", "Notepad++ RT"\n'
    '   VALUE "FileVersion", "%s"\n  END\n END\n BLOCK "VarFileInfo"\n BEGIN\n  VALUE "Translation", 0x409, 1200\n END\nEND\n'
    % ((tag,) + tuple(v[:4]) + tuple(v[:4]) + (tag, a.version)))
res = os.path.join(out, 'nppPluginList.res')
env = dict(os.environ)
env['INCLUDE'] = ';'.join([os.path.join(B.SDK, 'Include', B.SDKINC, d) for d in ('um', 'shared', 'ucrt')] +
                          [os.path.join(B.VC, 'include')])
subprocess.run([B.RCEXE, '/nologo', '/fo', res, rc], cwd=out, env=env, check=True)
dll = os.path.join(out, 'nppPluginList.dll')
subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '/nologo', '/DLL', '/NOENTRY', '/NODEFAULTLIB', '/Brepro',
                '/MACHINE:' + B.MACHINE[a.arch], '/SUBSYSTEM:WINDOWS,' + B.SUBSYS[a.arch], '/OUT:' + dll, res], check=True)
print('%d plugins -> %s' % (len(entries), jpath))
print('nppPluginList.dll sha256 %s' % hashlib.sha256(open(dll, 'rb').read()).hexdigest())
