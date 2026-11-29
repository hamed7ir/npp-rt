# Notepad++ RT: merges the profiles of a PGO kit (the "pgo" folder he sends) for the PGO builds.
#   python -I npp-rt\pgo\pgo-merge.py <pgo folder> [<pgo folder> ...] [--out F:\npp-rt\pgo] [--min-functions 15]
#          [--min-share 10]
#  notepad++.exe: npp-*.profraw                         -> <out>\notepad++.profdata
#  each plugin:   plugins-*\<plugin>[-<n>].profraw      -> <out>\plugins\<plugin>.profdata
# A plugin whose profile ran fewer than --min-functions functions or less than --min-share % of them (only its
# start: setInfo, getFuncsArray, a few notifications) gets no .profdata: PGO would mark everything else cold, so it
# builds with ThinLTO alone.
# Old outputs go to F:\npp-rt\trash. Prints the functions with counts per file (the coverage).
import argparse, glob, os, re, shutil, subprocess, sys, time

PROFDATA = r'F:\cr\rt24-cr\bin\llvm-profdata.exe'
ap = argparse.ArgumentParser()
ap.add_argument('folders', nargs='+')
ap.add_argument('--out', default=r'F:\npp-rt\pgo')
ap.add_argument('--min-functions', type=int, default=15)
ap.add_argument('--min-share', type=float, default=10.0, help='percent of the functions that must have run')
a = ap.parse_args()


def covered(profdata):
    """(functions that ran, all functions) of an indexed profile"""
    t = subprocess.run([PROFDATA, 'show', profdata], capture_output=True, text=True, errors='replace').stdout
    m = re.search(r'Total functions: (\d+)', t)
    c = subprocess.run([PROFDATA, 'show', '--covered', profdata], capture_output=True, text=True, errors='replace').stdout
    return sum(1 for l in c.splitlines() if l.strip()), int(m.group(1)) if m else 0


def merge(raws, dest):
    tmp = dest + '.tmp'
    p = subprocess.run([PROFDATA, 'merge', '--failure-mode=all', '-o', tmp] + raws, capture_output=True, text=True,
                       errors='replace')
    if p.returncode:
        print('MERGE FAILED %s: %s' % (dest, (p.stdout + p.stderr)[-800:]))
        return False
    if p.stderr.strip():
        print('  (%s: %s)' % (os.path.basename(dest), p.stderr.strip().splitlines()[-1][:200]))
    if os.path.exists(dest):
        trash = os.path.join(r'F:\npp-rt\trash', 'pgo-' + time.strftime('%Y%m%d-%H%M%S'))
        os.makedirs(trash, exist_ok=True)
        shutil.move(dest, os.path.join(trash, os.path.basename(dest)))
    os.replace(tmp, dest)
    return True


os.makedirs(os.path.join(a.out, 'plugins'), exist_ok=True)
exe = [f for d in a.folders for f in glob.glob(os.path.join(d, 'npp-*.profraw'))]
plugins = {}
for d in a.folders:
    for f in glob.glob(os.path.join(d, 'plugins-*', '*.profraw')):
        name = re.sub(r'-\d+$', '', os.path.splitext(os.path.basename(f))[0])
        plugins.setdefault(name, []).append(f)
print('notepad++.exe: %d profiles, %d plugins with profiles' % (len(exe), len(plugins)))
if exe:
    dest = os.path.join(a.out, 'notepad++.profdata')
    if merge(exe, dest):
        c, t = covered(dest)
        print('notepad++.exe: %d of %d functions ran (%.0f%%)' % (c, t, 100.0 * c / max(t, 1)))
kept = dropped = 0
for name in sorted(plugins, key=str.lower):
    dest = os.path.join(a.out, 'plugins', name + '.profdata')
    if not merge(plugins[name], dest):
        continue
    c, t = covered(dest)
    if c < a.min_functions or 100.0 * c / max(t, 1) < a.min_share:
        trash = os.path.join(r'F:\npp-rt\trash', 'pgo-thin-' + time.strftime('%Y%m%d-%H%M%S'))
        os.makedirs(trash, exist_ok=True)
        shutil.move(dest, os.path.join(trash, os.path.basename(dest)))
        dropped += 1
        print('  %-30s %5d of %6d functions: too few, ThinLTO alone' % (name, c, t))
    else:
        kept += 1
        print('  %-30s %5d of %6d functions (%.0f%%)' % (name, c, t, 100.0 * c / max(t, 1)))
print('plugins: %d with a profile, %d ThinLTO alone' % (kept, dropped))
